"""W4_evaluate_candidate: independent scientific and structural evaluation of candidate N (spec §7)."""
from __future__ import annotations

from ..common import corpus, fsutil, markdown
from ..common.context import Ctx, WorkflowError
from ..common.reasoner import S, B, arr, as_json, document, enum, obj, text
from ..R2_verify_claims_and_citations import workflow_r2 as r2
from ..R3_compare_summaries import workflow_r3 as r3
from ..W2_establish_synthesis_baseline.workflow_w2 import Baseline

REVIEWER = (
    "You are an independent scientific reviewer of a mechanistic interpretability research summary. You did not "
    "write it and must not rationalise its choices: ground every judgment in the primary literature and the "
    "previous approved summary supplied. Be specific (name sections, passages and papers) and calibrated: do not "
    "inflate minor issues or soften consequential ones."
)

COVERAGE_SCHEMA = obj(represented=B, missing_contributions=arr(S), misrepresentations=arr(S), note=S)
DIM_SCHEMA = obj(assessment=S, issues=arr(obj(
    affected_content=S, problem=S, rationale=S, intended_fix=S, severity=enum("consequential", "minor"),
    kind=enum("accuracy", "evidence", "omission", "placement", "preservation", "structure", "clarity"))))
PRESERVE_SCHEMA = obj(assessment=S, changes=arr(obj(
    original_claim=S, revised_claim=S, evidence=S, justified=enum("yes", "no", "partially"), consequential=B)),
    issues=DIM_SCHEMA["properties"]["issues"])
FINAL_SCHEMA = obj(
    overall_assessment=S,
    recommendations=arr(obj(id=S, affected_content=S, problem=S, rationale=S, intended_fix=S,
                            severity=enum("consequential", "minor"),
                            kind=enum("accuracy", "evidence", "omission", "placement", "preservation", "structure",
                                      "clarity"))),
    verdict=enum("approve", "refine", "reject"), verdict_rationale=S)


def primary_sources(ctx: Ctx, paper_ids: list[str]) -> tuple[list[dict], dict]:
    """Primary-source blocks for up to max_pdfs_per_call papers; the rest via abstract only (basis recorded)."""
    blocks, basis = [], {}
    for i, pid in enumerate(paper_ids):
        if i < ctx.config["evaluation"]["max_pdfs_per_call"]:
            b, basis[pid] = corpus.source_blocks(ctx, pid)
        else:
            w = corpus.work(ctx, pid, corpus.current_version(ctx, pid))
            b, basis[pid] = [document(f"abstract {pid}", w.abstract if w else "")], "metadata"
        blocks += b
    return blocks, basis


def assess_coverage(ctx: Ctx, candidate: str, pid: str) -> dict:  # T4.2 (one paper)
    _, sections = markdown.split_sections(candidate)
    relevant = [s.render() for s in sections if pid in markdown.citation_keys(s.body)]
    if not relevant:  # deterministic floor (W4-AC4, D5): an input paper the candidate never cites is not represented
        return {"paper_id": pid, "basis": "citation_check", "represented": False, "cited": False,
                "missing_contributions": ["the candidate does not cite this paper anywhere"],
                "misrepresentations": [], "note": "Detected in code: no citation of this input paper."}
    blocks, basis = corpus.source_blocks(ctx, pid)
    out = ctx.reasoner.json("T4.2.coverage", REVIEWER + " Assess whether the paper's substantive contributions are "
                            "represented in the summary passages that cite it, and whether they are represented "
                            "accurately. If no passage cites it, it is not represented.",
                            blocks + [document("summary passages citing this paper", "\n".join(relevant))],
                            COVERAGE_SCHEMA, ctx.effort("evaluate"))
    return {"paper_id": pid, "basis": basis, "cited": True, **out}


def _dimension(ctx: Ctx, task: str, instruction: str, content: list[dict], schema=DIM_SCHEMA) -> dict:
    return ctx.reasoner.json(task, REVIEWER + " " + instruction, content, schema, ctx.effort("evaluate"))


def _guard_verdict(verdict: str, recs: list[dict], hard_failures: list[str]) -> tuple[str, list[str]]:
    """Deterministic consistency rules on top of the reviewer's verdict (W4-AC8)."""
    notes = []
    consequential = [r for r in recs if r["severity"] == "consequential"]
    if verdict == "approve" and (consequential or hard_failures):
        verdict = "refine"
        notes.append("verdict changed approve → refine: unresolved consequential findings "
                     f"({len(consequential)} recommendations, {len(hard_failures)} verification failures)")
    if verdict == "refine" and not recs:
        raise WorkflowError("W4: 'refine' verdict without recommendations is inconsistent")
    return verdict, notes


def evaluate_candidate(ctx: Ctx, base: Baseline) -> dict:
    st, repo, n = ctx.state, ctx.repo, base.n
    candidate = repo.candidate(n).read_text(encoding="utf-8")
    input_ids = [p["paper_id"] for p in base.input_set]

    # T4.1 assemble_inputs_from_primary_sources (W3 notes: structural limitations only, as navigation)
    previous = (repo.summary / base.baseline["file"]).read_text(encoding="utf-8") if base.baseline else None
    notes = fsutil.read_json(repo.synthesis_notes(n), {})
    limitations = notes.get("structural_limitations", [])
    primary, basis = primary_sources(ctx, input_ids)

    diff = None
    if base.mode == "incremental":                                                  # R3
        diff = r3.compare_summaries(ctx, previous, candidate, base.baseline["file"], repo.candidate(n).name)
    coverage = [assess_coverage(ctx, candidate, pid) for pid in input_ids]          # T4.2
    verification = r2.verify_claims_and_citations(ctx, candidate, repo.candidate(n).name)  # R2

    cand_doc = document(f"candidate {repo.candidate(n).name}", candidate)
    prev_doc = [document(f"previous approved {base.baseline['file']}", previous)] if previous else []
    diff_doc = [as_json("semantic diff (R3)", {"claim_changes": diff["claim_changes"],
                                               "textual": diff["textual"]})] if diff else []
    findings = as_json("verification and coverage findings", {"r2": {k: verification[k] for k in (
        "unresolved_citations", "problems", "uncited_claims", "unchecked")}, "coverage": coverage})

    dim_a = _dimension(ctx, "T4.3.contribution", "Dimension A: assess what the newly integrated literature "
                       "contributes to mechanistic interpretability: important discoveries, new methods or frameworks, "
                       "incremental versus substantive advances, relationships to existing research, implications, and "
                       "the strength and limitations of the evidence (new conclusions or motivation for further work?).",
                       primary + [cand_doc])
    dim_b = _dimension(ctx, "T4.4.placement", "Dimension B: assess whether new information is placed in the most "
                       "appropriate parts of the summary: conceptual fit, classification, terminology, redundancy, "
                       "fragmentation. Name passages to relocate, consolidate, clarify or connect.",
                       [cand_doc] + diff_doc + [findings])
    dim_c = _dimension(ctx, "T4.5.preservation", "Dimension C: assess how prior knowledge was overwritten, removed, "
                       "weakened, strengthened or modified. For each consequential change give the original claim, "
                       "the revised or removed claim, the relevant evidence, and whether the change is justified. "
                       "Confirm or overturn the diff labels marked provisional using the literature."
                       if previous else "Dimension C (initial synthesis): assess whether the summary faithfully "
                       "preserves the qualifications, uncertainty and disagreements present in the corpus.",
                       prev_doc + [cand_doc] + diff_doc + primary, PRESERVE_SCHEMA)
    dim_d = _dimension(ctx, "T4.6.structure", "Dimension D: assess whether the conceptual organization remains "
                       "appropriate. Consider new domains, mechanism classes, method paradigms, links between domains "
                       "and limits of existing categories. Do NOT propose a section for an isolated term or finding. "
                       "For each structural proposal state its scientific justification, relation to existing content "
                       "and expected benefit.", [cand_doc, as_json("structural limitations logged during synthesis",
                                                                   limitations)] + diff_doc)
    final = _dimension(ctx, "T4.7-9.overall", "Dimension E: assess overall quality (accuracy, evidence grounding, "
                       "citation integrity, synthesis quality, coherence, preservation, coverage). Then consolidate ALL "
                       "issues from dimensions A-D and the findings into prioritised, de-duplicated recommendations "
                       "(ids R-1, R-2, ... in order of significance), and conclude: approve (suitable as is), refine "
                       "(fixable issues; requires at least one recommendation) or reject (cannot be approved because "
                       "of unresolved scientific or evidentiary issues).",
                       [cand_doc, findings, as_json("dimension results", {"A": dim_a, "B": dim_b, "C": dim_c,
                                                                           "D": dim_d})], FINAL_SCHEMA)

    hard = [f"unresolved citation @{u['key']}" for u in verification["unresolved_citations"]] + \
           [f"{p['issue']} @{p['key']}" for p in verification["problems"] if p["support"] == "not_supported"] + \
           [f"not represented: {c['paper_id']}" for c in coverage if not c["represented"]]
    # T4.8: verification failures always become explicit recommendations, so none can be lost in consolidation
    recs = final["recommendations"] + [
        {"id": f"R-V{i + 1}", "affected_content": h, "problem": h, "rationale": "Detected by claim/citation "
         "verification or coverage check against the primary literature (§2.2, §9.1).",
         "intended_fix": "Correct, support with a valid citation, or represent the missing contribution.",
         "severity": "consequential", "kind": "evidence"} for i, h in enumerate(hard)]
    final["recommendations"] = recs
    verdict, guard_notes = _guard_verdict(final["verdict"], recs, hard)              # T4.9

    result = {"version": n, "mode": base.mode, "candidate": repo.candidate(n).name,
              "previous_approved": base.baseline["file"] if base.baseline else None,
              "input_papers": base.input_set, "primary_basis": basis, "diff": diff, "coverage": coverage,
              "verification": verification, "dimensions": {"A": dim_a, "B": dim_b, "C": dim_c, "D": dim_d,
                                                            "E": final["overall_assessment"]},
              "recommendations": final["recommendations"], "verdict": verdict,
              "verdict_rationale": final["verdict_rationale"], "verdict_guard": guard_notes,
              "hard_failures": hard}
    fsutil.write_json(repo.evaluation_json(n), result)                              # T4.10
    fsutil.write_text(repo.evaluation(n), render_report(result))
    st.set_version_status(n, "evaluated", verdict=verdict,
                          files={**st.version(n)["files"], "evaluation": repo.evaluation(n).name})
    st.save()
    return result


def _issues(items: list[dict]) -> str:
    return "\n".join(f"- *{i['severity']}* ({i['kind']}) **{i['affected_content']}**: {i['problem']} "
                     f"Rationale: {i['rationale']} Fix: {i['intended_fix']}" for i in items) or "- No issues."


def render_report(r: dict) -> str:
    papers = "\n".join(f"- `{p['paper_id']}` @ {p['version']} (basis: {r['primary_basis'].get(p['paper_id'], '?')})"
                       for p in r["input_papers"])
    c = r["dimensions"]["C"]
    changes = "\n".join(f"- original: \"{x['original_claim']}\" → revised: \"{x['revised_claim']}\"; evidence: "
                        f"{x['evidence']}; justified: **{x['justified']}**" for x in c.get("changes", []))
    cov = "\n".join(f"- `{x['paper_id']}`: {'represented' if x['represented'] else '**not represented**'}; "
                    f"missing: {'; '.join(x['missing_contributions']) or '—'}; misrepresentations: "
                    f"{'; '.join(x['misrepresentations']) or '—'}" for x in r["coverage"])
    recs = "\n".join(f"- **{x['id']}** [{x['severity']}, {x['kind']}] {x['affected_content']}: {x['problem']} "
                     f"Rationale: {x['rationale']} Intended fix: {x['intended_fix']}" for x in r["recommendations"])
    return f"""# Evaluation of {r['candidate']}

## Reviewed versions and literature
- Candidate: `{r['candidate']}` ({r['mode']} synthesis)
- Previous approved summary: `{r['previous_approved'] or 'none (initial synthesis; assessed against the whole accepted corpus)'}`
- Input literature:
{papers}

## Differences from the previous approved summary
{r3.render(r['diff']) if r['diff'] else 'Not applicable (initial synthesis).'}

## Coverage of input literature
{cov}

## Claim and citation verification
{r2.render(r['verification'])}
## A. Scientific contribution of the new literature
{r['dimensions']['A']['assessment']}

{_issues(r['dimensions']['A']['issues'])}

## B. Appropriateness of knowledge placement
{r['dimensions']['B']['assessment']}

{_issues(r['dimensions']['B']['issues'])}

## C. Preservation and revision of existing knowledge
{c['assessment']}

{changes or '- No consequential changes to prior knowledge.'}

{_issues(c['issues'])}

## D. Appropriateness of the summary structure
{r['dimensions']['D']['assessment']}

{_issues(r['dimensions']['D']['issues'])}

## E. Overall quality assessment and final recommendations
{r['dimensions']['E']}

## Recommendations
{recs or '- None.'}

## Verdict
**{r['verdict']}**: {r['verdict_rationale']}
{''.join(chr(10) + '- ' + g for g in r['verdict_guard'])}
"""
