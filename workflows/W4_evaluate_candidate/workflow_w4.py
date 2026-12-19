"""W4_evaluate_candidate: independent evaluation of candidate N -> evaluation_version<N>.md, verdict, recs."""
from __future__ import annotations

import json

from workflows.common.llm import (BOOL, LLM, SCIENTIFIC_STANDARDS, STR, arr, enum, obj, source)
from workflows.common.repo import Repo
from workflows.common.state import State, now
from workflows.common.text import claims
from workflows.R2_verify_claims_and_citations import workflow_r2 as R2
from workflows.R3_compare_summaries import workflow_r3 as R3

FINDING = obj({"affected_content": STR, "problem": STR, "rationale": STR, "intended_fix": STR,
               "severity": enum("consequential", "minor")})
DIMENSION_SCHEMA = obj({"assessment": STR, "findings": arr(FINDING)})
PRESERVATION_SCHEMA = obj({"assessment": STR, "changes": arr(obj({
    "original_claim": STR, "revised_claim": STR, "evidence": STR,
    "judgment": enum("justified", "unjustified", "uncertain")})), "findings": arr(FINDING)})
COVERAGE_SCHEMA = obj({"papers": arr(obj({"paper_id": STR, "represented": enum("adequately", "partially", "no"),
                                          "missing": STR}))})
CONSOLIDATE_SCHEMA = obj({"recommendations": arr(obj({
    "source_ids": arr(STR), "affected_content": STR, "problem": STR, "rationale": STR, "intended_fix": STR,
    "severity": enum("consequential", "minor")}))})
VERDICT_SCHEMA = obj({"verdict": enum("approve", "refine", "reject"), "justification": STR,
                      "refinement_can_resolve": BOOL})

BASE = ("You are the independent evaluator of a candidate version of a living mechanistic interpretability "
        "research summary. You did not write it; do not rationalise its choices. Ground every judgment in the "
        "primary material provided (paper abstracts and verification results from the full texts) and in the "
        "previous approved summary, never in the synthesizer's notes. " + SCIENTIFIC_STANDARDS)
DIMENSIONS = {
    "A": ("Scientific contribution of the new literature",
          "Assess what the newly integrated literature contributes: important discoveries, methods or frameworks, "
          "incremental vs substantive advances, relation to existing research, strength and limits of the "
          "evidence, implications for understanding neural computation, and whether it supports new conclusions "
          "or mainly motivates further investigation. Findings: anything the summary misrepresents about this."),
    "B": ("Appropriateness of knowledge placement",
          "Assess whether new information sits in the most appropriate parts of the summary: conceptual fit, "
          "classification, terminology, relation to surrounding content, redundancy, fragmentation. Name specific "
          "passages to relocate, consolidate, clarify or connect."),
    "D": ("Appropriateness of the summary structure",
          "Assess whether the conceptual organisation remains appropriate: unrepresented domains, new classes of "
          "mechanism or methodological paradigms, links between separate domains, limits of the classification. "
          "Never propose a new section for an isolated term or finding. For each proposed structural change give "
          "scientific justification, relation to existing content and anticipated benefit (in rationale)."),
    "E": ("Overall quality assessment",
          "Assess overall quality: scientific accuracy, evidence grounding, citation integrity, synthesis quality "
          "(integration rather than juxtaposition), coherence, preservation of knowledge, coverage of substantive "
          "new contributions. Findings: issues not already covered by other dimensions."),
}
C_SYSTEM = (BASE + " Dimension C, preservation and revision of existing knowledge: for every consequential change "
            "to the previous approved summary, state the original claim, the revised or removed claim, the relevant "
            "evidence, and whether the change is scientifically justified. Distinguish legitimate additions, "
            "corroborations, refinements, qualifications, contradictions, corrections and supersessions from "
            "unsupported modifications or unjustified loss. Check that uncertainty and qualifications survive and "
            "that changes introduce no inconsistency elsewhere.")
COVERAGE_SYSTEM = ("For each paper, judge from its abstract whether its substantive contributions are represented "
                   "by the summary sentences that cite it: adequately, partially or no. missing: what is absent ('' "
                   "if adequately).")
CONSOLIDATE_SYSTEM = ("Merge duplicate findings from an evaluation into a single prioritised list of recommendations. "
                      "Keep every distinct problem; keep each finding's severity unless merging shows it is more "
                      "serious. List the merged finding ids in source_ids. Each recommendation must name the affected "
                      "content, the problem, the scientific or organisational rationale, and the intended correction.")
VERDICT_SYSTEM = (BASE + " Conclude: approve (suitable as is or only minor issues), refine (issues a revision of this "
                  "candidate can fix), or reject (unresolved scientific or evidentiary issues that refinement of this "
                  "candidate cannot resolve). Unresolved consequential errors never permit 'approve'.")


def run(repo: Repo, state: State, llm: LLM, n: int) -> dict:
    v = state.version(n)
    mode, baseline = v["mode"], v.get("baseline")
    candidate = repo.read(repo.candidate_file(n))
    previous = repo.read(repo.root / baseline["file"]) if baseline else None
    inputs = v["input_papers"]
    # T4.1 primary sources: abstracts + metadata for the reviewed literature; full texts are read by R2.
    meta = {pid: _meta(repo, pid) for pid in inputs}
    literature = "\n\n".join(source(pid, f"{m.get('title')} ({m.get('year')})\n{m.get('abstract') or '(no abstract)'}")
                             for pid, m in meta.items())
    notes = json.loads(repo.read(repo.notes_file(n))) if repo.notes_file(n).exists() else {}

    comparison = R3.run(previous, candidate, llm, f"approved v{baseline['number']}", f"candidate v{n}") \
        if mode == "incremental" else None
    coverage = assess_coverage(llm, candidate, meta)                            # T4.2
    verification = R2.run(repo, state, llm, candidate)                          # R2
    context = (f"MODE: {mode}\n\nREVIEWED LITERATURE:\n{literature}\n\nCANDIDATE SUMMARY:\n{source('candidate', candidate)}\n\n"
               + (f"PREVIOUS APPROVED SUMMARY:\n{source('previous', previous)}\n\n" if previous else "")
               + (f"CHANGES (R3):\n{source('changes', R3.render(comparison))}\n\n" if comparison else "")
               + f"COVERAGE:\n{source('coverage', json.dumps(coverage, ensure_ascii=False))}\n\n"
               + f"CLAIM AND CITATION VERIFICATION AGAINST FULL TEXTS:\n{source('verification', R2.render(verification))}")

    dims: dict[str, dict] = {}
    for key in ("A", "B"):                                                      # T4.3, T4.4
        dims[key] = llm.json(f"w4_dim_{key}", BASE + " " + DIMENSIONS[key][1], context, DIMENSION_SCHEMA)
    if comparison:                                                              # T4.5
        dims["C"] = llm.json("w4_dim_C", C_SYSTEM, context, PRESERVATION_SCHEMA)
    else:
        dims["C"] = {"assessment": "Initial synthesis: no previous approved summary exists, so no knowledge could "
                                   "be preserved or revised. The candidate was assessed against the whole corpus.",
                     "changes": [], "findings": []}
    limits = json.dumps({"structural_limitations": notes.get("structural_limitations", []),
                         "structural_changes": notes.get("structural_changes", [])}, ensure_ascii=False)
    dims["D"] = llm.json("w4_dim_D", BASE + " " + DIMENSIONS["D"][1],          # T4.6 uses the limitation log
                         context + "\n\nSTRUCTURAL LIMITATIONS LOGGED DURING SYNTHESIS (navigation only):\n"
                         + source("structural-log", limits), DIMENSION_SCHEMA)
    dims["E"] = llm.json("w4_dim_E", BASE + " " + DIMENSIONS["E"][1], context, DIMENSION_SCHEMA)   # T4.7

    recs = consolidate(llm, dims, verification, coverage, comparison, n)        # T4.8
    verdict = conclude(llm, context, recs)                                      # T4.9
    report = render(n, mode, baseline, inputs, meta, comparison, coverage, verification, dims, recs, verdict)
    repo.write(repo.evaluation_file(n), report)                                 # T4.10
    state.set_version_status(n, "evaluated", verdict=verdict["verdict"],
                             files={**v.get("files", {}), "evaluation": f"summary/{repo.evaluation_file(n).name}"},
                             recommendations=recs)
    return {"verdict": verdict["verdict"], "recommendations": recs, "verdict_detail": verdict}


def _meta(repo: Repo, pid: str) -> dict:
    p = repo.paper_dir(pid) / "metadata.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"title": pid}


def assess_coverage(llm: LLM, candidate: str, meta: dict) -> list[dict]:
    cited: dict[str, list[str]] = {}
    for c in claims(candidate):
        for pid in c.cited_ids:
            cited.setdefault(pid, []).append(c.text)
    out = [{"paper_id": pid, "represented": "no", "missing": "the candidate never cites this paper"}
           for pid in meta if pid not in cited]
    present = [pid for pid in meta if pid in cited]
    for i in range(0, len(present), 15):
        batch = present[i:i + 15]
        listing = "\n\n".join(source(pid, f"ABSTRACT: {meta[pid].get('abstract') or '(none)'}\nCITING SENTENCES:\n"
                                     + "\n".join(f"- {s}" for s in cited[pid][:40])) for pid in batch)
        out += llm.json("w4_coverage", COVERAGE_SYSTEM, listing, COVERAGE_SCHEMA, effort="medium")["papers"]
    return out


def consolidate(llm: LLM, dims: dict, verification: dict, coverage: list, comparison: dict | None, n: int) -> list[dict]:
    raw: list[dict] = []
    for key, d in dims.items():
        for i, f in enumerate(d["findings"]):
            raw.append({"id": f"{key}{i + 1}", "dimension": key, **f})
    # Deterministic findings are always carried into the recommendations (W4-AC4).
    for i, f in enumerate(verification["dangling"]):
        raw.append({"id": f"V-cit{i + 1}", "dimension": "E", "affected_content": f"[{f['section']}] {f['claim']}",
                    "problem": f"citation [@{f['paper_id']}] does not resolve to an accepted corpus paper",
                    "rationale": "Citations must be traceable to the corpus (§2.2).",
                    "intended_fix": "Cite the correct corpus paper or remove the claim.", "severity": "consequential"})
    for i, f in enumerate(verification["claim_findings"]):
        raw.append({"id": f"V-claim{i + 1}", "dimension": "E", "affected_content": f"[{f['section']}] {f['claim']}",
                    "problem": f"{f['verdict']} relative to [@{f['paper_id']}]: {f['problem']}",
                    "rationale": "Claims must match their source's evidence and scope (§2.2, §6.2).",
                    "intended_fix": "Revise the claim to what the source supports.", "severity": "consequential"})
    for i, f in enumerate(verification["uncited"]):
        raw.append({"id": f"V-uncited{i + 1}", "dimension": "E", "affected_content": f"[{f['section']}] {f['claim']}",
                    "problem": "substantive empirical claim without citation", "rationale": f["reason"],
                    "intended_fix": "Add a citation to the supporting corpus paper or remove the claim.",
                    "severity": "consequential"})
    for i, f in enumerate(c for c in coverage if c["represented"] != "adequately"):
        raw.append({"id": f"V-cov{i + 1}", "dimension": "A", "affected_content": f"paper {f['paper_id']}",
                    "problem": f"contributions {f['represented']} represented: {f['missing']}",
                    "rationale": "Substantive new contributions must be represented (§9.1).",
                    "intended_fix": "Integrate the missing contributions or justify their omission.",
                    "severity": "consequential" if f["represented"] == "no" else "minor"})
    if not raw:
        return []
    merged = llm.json("w4_consolidate", CONSOLIDATE_SYSTEM, source("findings", json.dumps(raw, ensure_ascii=False)),
                      CONSOLIDATE_SCHEMA, effort="medium")["recommendations"]
    covered = {sid for r in merged for sid in r["source_ids"]}
    for f in raw:                     # nothing may be dropped by consolidation
        if f["id"] not in covered:
            merged.append({"source_ids": [f["id"]], **{k: f[k] for k in ("affected_content", "problem", "rationale",
                                                                         "intended_fix", "severity")}})
    merged.sort(key=lambda r: r["severity"] != "consequential")
    for i, r in enumerate(merged):
        r["id"] = f"REC-{n}-{i + 1}"
    return merged


def conclude(llm: LLM, context: str, recs: list[dict]) -> dict:
    out = llm.json("w4_verdict", VERDICT_SYSTEM,
                   context + "\n\nRECOMMENDATIONS:\n" + source("recommendations", json.dumps(recs, ensure_ascii=False)),
                   VERDICT_SCHEMA, effort="high")
    # Deterministic consistency guard (W4-AC8; forum decision I7).
    consequential = any(r["severity"] == "consequential" for r in recs)
    if out["verdict"] == "approve" and consequential:
        out = {**out, "verdict": "refine", "guard": "approve with consequential recommendations changed to refine"}
    elif out["verdict"] == "refine" and not recs:
        out = {**out, "verdict": "approve", "guard": "refine without recommendations changed to approve"}
    return out


def render(n, mode, baseline, inputs, meta, comparison, coverage, verification, dims, recs, verdict) -> str:
    L = [f"# Evaluation of research summary version {n}", "",
         f"- Candidate: `summary/research_summary_version{n}.md`",
         f"- Mode: {mode}",
         f"- Previous approved summary: {f'`{baseline['file']}` (version {baseline['number']})' if baseline else 'none (initial synthesis; assessed against the whole accepted corpus)'}",
         f"- Evaluated: {now()}", "", "## Literature reviewed", ""]
    L += [f"- `{pid}`: {meta[pid].get('title')} ({meta[pid].get('year')})" for pid in inputs]
    if comparison:
        L += ["", "## Comparison with the previous approved summary", "", R3.render(comparison)]
    L += ["", "## Coverage of the input literature", ""]
    L += [f"- `{c['paper_id']}`: {c['represented']}" + (f" — {c['missing']}" if c["missing"] else "") for c in coverage]
    L += ["", "## Claim and citation verification", "", R2.render(verification)]
    names = {"A": "A. Scientific contribution of the new literature", "B": "B. Appropriateness of knowledge placement",
             "C": "C. Preservation and revision of existing knowledge", "D": "D. Appropriateness of the summary structure",
             "E": "E. Overall quality assessment and final recommendations"}
    for key in "ABCDE":
        L += ["", f"## {names[key]}", "", dims[key]["assessment"]]
        if key == "C" and dims["C"]["changes"]:
            L += ["", "| Original claim | Revised or removed claim | Evidence | Justified? |", "|---|---|---|---|"]
            L += [f"| {_c(c['original_claim'])} | {_c(c['revised_claim'])} | {_c(c['evidence'])} | {c['judgment']} |"
                  for c in dims["C"]["changes"]]
    L += ["", "### Recommendations (prioritised)", ""]
    if recs:
        L += ["| ID | Severity | Affected content | Problem | Rationale | Intended correction |", "|---|---|---|---|---|---|"]
        L += [f"| {r['id']} | {r['severity']} | {_c(r['affected_content'])} | {_c(r['problem'])} | {_c(r['rationale'])} | "
              f"{_c(r['intended_fix'])} |" for r in recs]
    else:
        L.append("None.")
    L += ["", "## Verdict", "", f"**{verdict['verdict']}** — {verdict['justification']}"]
    if verdict.get("guard"):
        L.append(f"\n_Consistency guard applied: {verdict['guard']}._")
    return "\n".join(L) + "\n"


def _c(s: str) -> str:
    return (s or "").replace("|", "\\|").replace("\n", " ")
