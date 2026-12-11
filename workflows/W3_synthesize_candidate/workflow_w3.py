"""W3_synthesize_candidate: build the numbered candidate summary (spec §6.3, §6.4)."""
from __future__ import annotations

from collections import defaultdict

from ..common import fsutil, markdown
from ..common.context import Ctx, WorkflowError
from ..common.markdown import Section
from ..common.reasoner import ReasonerError, S, arr, as_json, document, enum, nullable, obj, text
from ..R1_extract_paper_knowledge.workflow_r1 import extract_paper_knowledge
from ..R2_verify_claims_and_citations.workflow_r2 import verify_claims_and_citations
from ..W2_establish_synthesis_baseline.workflow_w2 import Baseline

CITATION_RULES = (
    "Cite with the exact syntax [@paper_id] or [@paper_id, locator] (e.g. [@arxiv_2209.10652, §4, Fig. 3]); "
    "use only paper_ids supplied to you. Every substantive empirical claim needs a citation. Distinguish "
    "demonstrated findings from interpretations and speculation; never present decodability or correlation as "
    "causal reliance, or an intervention effect as a complete mechanism; state the model/task/scale conditions "
    "and do not generalise beyond them; give attention in proportion to significance and evidential strength, "
    "not novelty. Organise around concepts and questions, never as a sequence of paper reviews."
)

ORG_SCHEMA = obj(sections=arr(obj(heading=S, scope=S, paper_ids=arr(S))), rationale=S)
COMPOSE_SCHEMA = obj(markdown=S, not_represented=arr(obj(paper_id=S, reason=S)))
RELATIONS = ("new", "extends", "corroborates", "refines", "strengthens", "weakens", "clarifies", "challenges",
             "supersedes", "reveals_limitation", "connects_domains")
PLAN_SCHEMA = obj(contributions=arr(obj(
    finding_ids=arr(S), summary=S, relation=enum(*RELATIONS), weight=enum("major", "moderate", "minor"),
    target_section=S, challenged_claim=S, challenged_keys=arr(S), placement_note=S)))
DISAGREE_SCHEMA = obj(nature=enum("genuine_contradiction", "methodological_difference", "different_model_system",
                                  "different_conditions", "unclear"), explanation=S, suggested_framing=S)
EDIT_SCHEMA = obj(markdown=S, changes=arr(obj(
    kind=enum("added", "extended", "corroborated", "qualified", "corrected", "removed_or_weakened", "consolidated"),
    description=S, justification=S, keys=arr(S))))
PLACE_SCHEMA = obj(placements=arr(obj(index=S, target_section=S, new_section=nullable(obj(heading=S, justification=S)),
                                      limitation=S)))


def digest(ex: dict) -> dict:
    """Compact view of an R1 extraction used inside synthesis prompts."""
    return {"paper_id": ex["paper_id"], "version": ex["version"], "basis": ex["basis"],
            "provisional": ex["provisional"], "contribution": ex["contribution_summary"],
            "findings": [{k: f[k] for k in ("id", "statement", "conditions", "locator", "evidence_types",
                                            "evidence_strength", "status", "quantitative")} for f in ex["findings"]],
            "limitations": ex["limitations"] + ex["confounds_and_alternatives"],
            "generalization_bounds": ex["generalization_bounds"], "negative_results": ex["negative_results"]}


def _header(n: int, mode: str, k: int) -> str:
    return (f"# Mechanistic Interpretability: Research Summary\n\n"
            f"_Candidate version {n} ({mode} synthesis, {k} input papers). Not canonical until approved._\n")


# ---- initial mode -------------------------------------------------------------------------------------------
def derive_conceptual_organization(ctx: Ctx, digests: list[dict]) -> dict:  # T3.1
    system = ("Propose the section structure for a synthesis of the supplied mechanistic interpretability "
              "literature. The organisation must emerge from the concepts, phenomena, methods and scientific "
              "relationships in this literature (no predetermined taxonomy, not one section per paper), minimise "
              "redundancy, make relationships between domains explicit, and leave room for future findings. "
              "Include sections for well-established findings, limitations and open questions where the literature "
              "supports them. Assign every paper_id to the sections where its contributions belong.")
    return ctx.reasoner.json("T3.1.organize", system, [as_json("paper digests", digests)], ORG_SCHEMA,
                             ctx.effort("synthesize"))


def compose_initial_synthesis(ctx: Ctx, org: dict, by_id: dict) -> tuple[list[Section], list[dict]]:  # T3.2
    sections, not_rep = [], []
    plan = [{"heading": s["heading"], "scope": s["scope"]} for s in org["sections"]]
    for s in org["sections"]:
        papers = [by_id[p] for p in s["paper_ids"] if p in by_id]
        system = ("Write one section of a scientific synthesis. " + CITATION_RULES +
                  " Return only the section body (no '## ' heading); '### ' sub-headings are allowed. Cross-reference "
                  "other sections by name where relevant.")
        out = ctx.reasoner.json("T3.2.compose", system,
                                [as_json("full outline", plan), text(f"Write the section: {s['heading']}\nScope: {s['scope']}"),
                                 as_json("papers for this section", papers)], COMPOSE_SCHEMA, ctx.effort("synthesize"))
        sections.append(Section(s["heading"], out["markdown"].strip() + "\n"))
        not_rep += out["not_represented"]
    return sections, not_rep


# ---- incremental mode ---------------------------------------------------------------------------------------------
def relate_and_weigh(ctx: Ctx, baseline_md: str, d: dict) -> list[dict]:  # T3.4
    system = ("Relate the contributions of one new paper to an existing research summary. For each contribution "
              "(group related findings), give its relation to existing knowledge, a weight proportional to "
              "significance, evidential strength and relevance (not novelty), and the existing '## ' section heading "
              "where it belongs (copy the heading exactly; empty string if no existing section fits). If it challenges "
              "an existing claim, quote that claim and list the paper_ids cited for it.")
    return ctx.reasoner.json("T3.4.relate", system, [document("current summary", baseline_md),
                                                     as_json("new paper", d)], PLAN_SCHEMA,
                             ctx.effort("synthesize"))["contributions"]


def characterize_disagreement(ctx: Ctx, contribution: dict, d: dict, others: list[dict]) -> dict:  # T3.5
    system = ("A new finding appears to challenge an existing claim. Decide whether this is a genuine contradiction "
              "or reflects different methodologies, model systems or experimental conditions. Do not resolve the "
              "disagreement prematurely; propose framing that preserves both positions with their qualifications.")
    return ctx.reasoner.json("T3.5.disagreement", system,
                             [as_json("contribution", contribution), as_json("new paper", d),
                              as_json("papers behind the existing claim", others)], DISAGREE_SCHEMA,
                             ctx.effort("synthesize"))


def integrate_section(ctx: Ctx, section: Section, items: list[dict]) -> dict:  # T3.6
    system = ("Integrate new contributions into one section of an existing research summary. Make conservative "
              "edits: extend, refine, qualify or consolidate existing passages. Preserve every existing claim, "
              "qualification and citation unless the new evidence justifies changing it; never privilege a finding "
              "just because it is newer; where evidence conflicts, keep both positions with their conditions. "
              + CITATION_RULES + " Return the full revised section body (without its '## ' heading) and list every "
              "change, with a justification for any removal or weakening of existing content.")
    return ctx.reasoner.json("T3.6.integrate", system,
                             [text(f"Section heading: {section.heading}"), document("current section", section.body),
                              as_json("contributions to integrate", items)], EDIT_SCHEMA, ctx.effort("synthesize"))


def place_unplaced(ctx: Ctx, outline: list[dict], unplaced: list[dict]) -> list[dict]:  # T3.7 support
    system = ("Some contributions have no obvious place in the summary's structure. For each, choose the most "
              "appropriate existing section heading if it can be represented there without misrepresentation; "
              "otherwise propose a new '## ' section ONLY if forcing it into an existing section would misrepresent "
              "the science, with an explicit justification. Always describe the structural limitation observed.")
    items = [{"index": str(i), **u} for i, u in enumerate(unplaced)]
    return ctx.reasoner.json("T3.7.place", system, [as_json("outline", outline), as_json("contributions", items)],
                             PLACE_SCHEMA, ctx.effort("synthesize"))["placements"]


def _incremental(ctx: Ctx, baseline_md: str, digests: list[dict], notes: dict) -> tuple[str, list[Section]]:
    preamble, sections = markdown.split_sections(baseline_md)                      # T3.3
    by_slug = {s.id: s for s in sections}
    queue: dict[str, list[dict]] = defaultdict(list)
    unplaced = []
    extraction_by_key = {d["paper_id"]: d for d in digests}
    for d in digests:
        for c in relate_and_weigh(ctx, baseline_md, d):                             # T3.4
            item = {"paper_id": d["paper_id"], **c,
                    "findings": [f for f in d["findings"] if f["id"] in c["finding_ids"]] or d["findings"]}
            if c["challenged_claim"]:                                               # T3.5
                others = [extraction_by_key[k] for k in c["challenged_keys"] if k in extraction_by_key]
                others += [_digest_if_available(ctx, k) for k in c["challenged_keys"] if k not in extraction_by_key]
                item["disagreement"] = characterize_disagreement(ctx, c, d, [o for o in others if o])
            target = markdown.slug(c["target_section"])
            (queue[target].append(item) if target in by_slug else unplaced.append(item))
    if unplaced:                                                                    # T3.7
        for p in place_unplaced(ctx, markdown.outline(baseline_md), unplaced):
            item = unplaced[int(p["index"])] if p["index"].isdigit() and int(p["index"]) < len(unplaced) else None
            if item is None:
                continue
            notes["structural_limitations"].append({"paper_id": item["paper_id"], "contribution": item["summary"],
                                                    "limitation": p["limitation"]})
            if p["new_section"]:
                sec = Section(p["new_section"]["heading"], "")
                sections.append(sec)
                by_slug[sec.id] = sec
                notes["structural_changes"].append({"change": f"new section '{sec.heading}'",
                                                    "justification": p["new_section"]["justification"]})
                queue[sec.id].append(item)
            elif markdown.slug(p["target_section"]) in by_slug:
                queue[markdown.slug(p["target_section"])].append(item)
            else:
                notes["not_represented"].append({"paper_id": item["paper_id"],
                                                 "reason": f"no placement found: {p['limitation']}"})
    for sid, items in queue.items():                                                # T3.6
        sec = by_slug[sid]
        before = markdown.citation_keys(sec.body)
        out = integrate_section(ctx, sec, items)
        sec.body = out["markdown"].strip() + "\n"
        notes["section_changes"].append({"section": sec.heading, "changes": out["changes"]})
        justified = {k for ch in out["changes"] if ch["kind"] in ("removed_or_weakened", "corrected", "consolidated")
                     for k in ch["keys"]}
        lost = before - markdown.citation_keys(sec.body) - justified
        if lost:
            notes["guard_flags"].append({"section": sec.heading, "issue": "citations removed without justification",
                                         "keys": sorted(lost)})
    return preamble, sections


def _digest_if_available(ctx: Ctx, key: str) -> dict | None:
    p = ctx.state.papers.get(key)
    if not p:
        return None
    path = ctx.repo.extraction(key, p["current_version"])
    ex = fsutil.read_json(path)
    return digest(ex) if ex else None


# ---- workflow ---------------------------------------------------------------------------------------------------
def synthesize_candidate(ctx: Ctx, base: Baseline) -> dict:
    st, repo, n = ctx.state, ctx.repo, base.n
    st.set_version_status(n, "draft", mode=base.mode, baseline=base.baseline, input_papers=base.input_set,
                          files={}, run_id=st.current_run_id())
    st.save()
    notes = {"version": n, "mode": base.mode, "baseline": base.baseline, "input_papers": base.input_set,
             "extraction_basis": {}, "not_represented": [], "structural_limitations": [], "structural_changes": [],
             "section_changes": [], "guard_flags": [], "organization_rationale": None, "self_check": None}

    digests = []
    for item in base.input_set:                                                     # R1 per paper
        try:
            ex = extract_paper_knowledge(ctx, item["paper_id"], item["version"])
        except (WorkflowError, ReasonerError) as exc:
            notes["not_represented"].append({"paper_id": item["paper_id"], "reason": f"extraction failed: {exc}"})
            continue
        notes["extraction_basis"][item["paper_id"]] = ex["basis"]
        digests.append(digest(ex))
    st.save()
    if not digests:
        raise WorkflowError("W3: no input paper could be extracted")

    if base.mode == "initial":
        org = derive_conceptual_organization(ctx, digests)                         # T3.1
        notes["organization_rationale"] = org["rationale"]
        sections, not_rep = compose_initial_synthesis(ctx, org, {d["paper_id"]: d for d in digests})  # T3.2
        notes["not_represented"] += not_rep
        preamble = ""
    else:
        baseline_md = (repo.summary / base.baseline["file"]).read_text(encoding="utf-8")
        preamble, sections = _incremental(ctx, baseline_md, digests, notes)        # T3.3 - T3.7
        preamble = ""  # header is regenerated for the new candidate

    md = _header(n, base.mode, len(base.input_set)) + "\n" + markdown.join_sections(preamble, sections)
    cited = markdown.citation_keys(md)
    for item in base.input_set:
        if item["paper_id"] not in cited and not any(x["paper_id"] == item["paper_id"] for x in notes["not_represented"]):
            notes["not_represented"].append({"paper_id": item["paper_id"],
                                             "reason": "not cited in the candidate (judged below the threshold of "
                                                       "space by proportional weighting, or omitted)"})

    check = verify_claims_and_citations(ctx, md, f"version{n} (self-check)", check_support=False)  # T3.8
    notes["self_check"] = {"unresolved_citations": check["unresolved_citations"]}

    fsutil.write_text(repo.candidate(n), md)                                        # T3.9
    fsutil.write_json(repo.synthesis_notes(n), notes)
    st.version(n)["files"] = {"candidate": repo.candidate(n).name,
                              "synthesis_notes": str(repo.synthesis_notes(n).relative_to(repo.root)).replace("\\", "/")}
    st.save()
    return notes
