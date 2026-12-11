"""W3_synthesize_candidate: candidate summary research_summary_version<N>.md + synthesis notes."""
from __future__ import annotations

import json
from dataclasses import dataclass

from workflows.common.llm import (LLM, LLMError, SCIENTIFIC_STANDARDS, STR, arr, enum, obj, source)
from workflows.common.repo import Repo
from workflows.common.state import State, now
from workflows.common.text import Section, join_sections, parse_citations, split_sections
from workflows.R1_extract_paper_knowledge import workflow_r1 as R1
from workflows.R2_verify_claims_and_citations import workflow_r2 as R2
from workflows.W2_establish_synthesis_baseline.workflow_w2 import Baseline

TITLE = "Mechanistic Interpretability: Research Summary"
CITATION_RULE = (
    "Cite with [@paper_id] or [@paper_id, locator] using ONLY the paper_ids provided; several as "
    "[@id1; @id2]. Every substantive empirical claim needs a citation, with a locator (section, figure, "
    "table, experiment) for consequential claims where the extraction gives one. Never cite anything else."
)


@dataclass
class Config:
    self_check: bool = False          # T3.8 is optional; W4 verifies independently


# ---- schemas -----------------------------------------------------------------
OUTLINE_SCHEMA = obj({
    "sections": arr(obj({"title": STR, "scope": STR, "paper_ids": arr(STR),
                         "subsections": arr(obj({"title": STR, "scope": STR}))})),
    "rationale": STR,
})
SECTION_SCHEMA = obj({"markdown": STR, "omitted": arr(obj({"paper_id": STR, "reason": STR}))})
RELATE_SCHEMA = obj({"contributions": arr(obj({
    "finding_ids": arr(STR),
    "relation": enum("new", "extends", "corroborates", "refines", "strengthens", "weakens", "clarifies",
                     "challenges", "supersedes", "reveals_limitation", "connects_domains"),
    "weight": enum("major", "minor", "negligible"),
    "target_section": STR,
    "structural_fit": enum("fits", "closest_fit_logged", "needs_new_section"),
    "new_section_title": STR,
    "challenged_claim": STR,
    "disagreement": obj({"nature": enum("none", "genuine_contradiction", "different_methods",
                                        "different_models", "different_conditions", "unclear"),
                         "explanation": STR}),
    "rationale": STR,
}))})
INTEGRATE_SCHEMA = obj({"markdown": STR, "changes": arr(obj({
    "change": STR, "justification": STR,
    "prior_knowledge_effect": enum("none", "qualified", "strengthened", "weakened", "corrected", "removed")}))})

ORGANIZE_SYSTEM = (
    "You design the conceptual organisation of a living scientific synthesis of mechanistic interpretability "
    "from structured extractions of its research corpus. Organise around concepts, phenomena, mechanisms, "
    "methods, theory, evidence and open questions as they emerge from THIS literature, not around papers and "
    "not around a predetermined taxonomy. Minimise conceptual redundancy, make relationships between domains "
    "clear, and keep the structure extensible. Assign every paper to the sections where its contributions "
    "belong (a paper may appear in several). Include a section for open questions and disagreements if the "
    "literature supports one."
)
COMPOSE_SYSTEM = (
    "You write one section of a living scientific synthesis of mechanistic interpretability for newcomers and "
    "experts. Integrate findings across papers around concepts (corroboration, tension, shared mechanisms); "
    "never write paper-by-paper summaries. Give attention in proportion to significance and strength of "
    "evidence, not novelty. Make evidence strength explicit (e.g. 'probing shows the information is decodable; "
    "causal use has not been tested'). Report disagreements without resolving them prematurely. Write the "
    "section body as Markdown; use '###' for the given subsections. Do not write the section's own heading. "
    + CITATION_RULE + " " + SCIENTIFIC_STANDARDS
)
RELATE_SYSTEM = (
    "You decide how one newly accepted paper's contributions relate to an existing approved research summary. "
    "Group the paper's findings into contributions. For each: relation type; weight in proportion to "
    "significance, evidential strength and relevance (negligible = not worth representing; say why); the "
    "existing section path where it belongs (exact path from the list); structural_fit: 'fits', "
    "'closest_fit_logged' (no ideal place, the closest section is acceptable but the limitation should be "
    "logged), or 'needs_new_section' ONLY if placing it in any existing section would misrepresent it "
    "(then give new_section_title; otherwise ''). If it challenges an existing claim, quote that claim and "
    "characterise the disagreement (genuine contradiction vs different methods, models or conditions); "
    "otherwise challenged_claim='' and nature='none'. Do not privilege existing interpretations merely because "
    "they are present, and do not privilege the new paper merely because it is newer."
)
INTEGRATE_SYSTEM = (
    "You integrate new contributions into ONE section of an approved research summary. Be conservative: "
    "extend, refine or consolidate the existing text; keep every existing claim, qualification and citation "
    "unless the new evidence justifies changing it, and then say so in 'changes'. Newer is not automatically "
    "better. When evidence conflicts, keep both positions with citations and state the nature of the "
    "disagreement. Return the full new section body (no heading; keep existing '###' subsections). "
    + CITATION_RULE + " " + SCIENTIFIC_STANDARDS
)


def run(repo: Repo, state: State, llm: LLM, b: Baseline, cfg: Config | None = None) -> dict:
    cfg = cfg or Config()
    n = b.n
    notes = {"version": n, "mode": b.mode, "baseline": b.baseline, "input_papers": b.input_set,
             "not_represented": [], "structural_limitations": [], "structural_changes": [],
             "integration_log": [], "created_at": now()}
    state.set_version_status(n, "draft", mode=b.mode, baseline=b.baseline, input_papers=b.input_set,
                             files={"candidate": _rel(repo, repo.candidate_file(n))},
                             run_id=state.run and state.run["run_id"])
    state.save()                         # an interrupted synthesis is visible to T0.2 of the next run

    extractions: dict[str, dict] = {}
    for pid in b.input_set:                                                     # R1 per input paper
        try:
            extractions[pid] = R1.run(repo, state, llm, pid)
        except LLMError as e:
            notes["not_represented"].append({"paper_id": pid, "reason": f"extraction failed: {e}"})

    if b.mode == "initial":
        text = initial_synthesis(llm, extractions, notes)                      # T3.1, T3.2
    else:
        text = repo.read(repo.root / b.baseline["file"])                       # T3.3
        text = integrate(llm, text, extractions, notes)                        # T3.4-T3.7

    cited = {c.paper_id for c in parse_citations(text)}
    for pid in extractions:
        if pid not in cited and not any(x["paper_id"] == pid for x in notes["not_represented"]):
            notes["not_represented"].append({"paper_id": pid, "reason": "not cited in the candidate (no stated reason)"})
    if cfg.self_check:                                                          # T3.8 optional
        notes["self_check"] = R2.run(repo, state, llm, text)

    repo.write(repo.candidate_file(n), text)                                    # T3.9
    repo.write(repo.notes_file(n), json.dumps(notes, indent=2, ensure_ascii=False))
    state.set_version_status(n, "draft", files={"candidate": _rel(repo, repo.candidate_file(n)),
                                                "notes": _rel(repo, repo.notes_file(n))}, synthesized=True)
    return notes


# ---- initial mode --------------------------------------------------------------
def _digest(pid: str, ext: dict) -> str:
    fs = "; ".join(f"{f['statement']} [{'/'.join(f['evidence_types'])}]" for f in ext["findings"][:12])
    return f"{pid} ({ext['_meta']['basis']}): {fs}"


def initial_synthesis(llm: LLM, extractions: dict[str, dict], notes: dict) -> str:
    digest = "\n".join(_digest(pid, e) for pid, e in extractions.items())
    outline = llm.json("w3_organize", ORGANIZE_SYSTEM, source("corpus-digest", digest), OUTLINE_SCHEMA,
                       effort="high")
    notes["organization_rationale"] = outline["rationale"]
    sections = [Section(TITLE, 1, TITLE, _preamble())]
    for sec in outline["sections"]:
        ids = [p for p in sec["paper_ids"] if p in extractions]
        material = "\n\n".join(source(pid, json.dumps({k: v for k, v in extractions[pid].items() if k != "_meta"},
                                                      ensure_ascii=False)) for pid in ids)
        brief = (f"Section: {sec['title']}\nScope: {sec['scope']}\nSubsections: "
                 + "; ".join(f"{s['title']} ({s['scope']})" for s in sec["subsections"])
                 + f"\nWhole outline: {[s['title'] for s in outline['sections']]}\n\n{material}")
        out = llm.json("w3_compose_section", COMPOSE_SYSTEM, brief, SECTION_SCHEMA, effort="high", max_tokens=64000)
        sections.append(Section(sec["title"], 2, f"{TITLE} > {sec['title']}", out["markdown"]))
        notes["integration_log"].append({"section": sec["title"], "papers": ids, "omitted": out["omitted"]})
    return join_sections(sections)


def _preamble() -> str:
    # No literal citation syntax here: it would be parsed as a (dangling) citation.
    return ("A living, evidence-grounded synthesis of mechanistic interpretability research. Each citation key "
            "names a corpus entry: the key after the @ sign is the directory name under `papers/`.")


# ---- incremental mode ----------------------------------------------------------
def integrate(llm: LLM, text: str, extractions: dict[str, dict], notes: dict) -> str:
    sections = split_sections(text)
    plans: dict[str, list[dict]] = {}
    for pid, ext in extractions.items():
        listing = "\n".join(f"- {s.path}: {s.body[:400]}" for s in sections if s.level)
        brief = (source("summary-sections", listing) + "\n\n"
                 + source(pid, json.dumps({k: v for k, v in ext.items() if k != '_meta'}, ensure_ascii=False)))
        rel = llm.json("w3_relate", RELATE_SYSTEM, brief, RELATE_SCHEMA, effort="high")      # T3.4 (+T3.5)
        for c in rel["contributions"]:
            c["paper_id"] = pid
            notes["integration_log"].append({k: c[k] for k in ("paper_id", "finding_ids", "relation", "weight",
                                                                "target_section", "disagreement", "rationale")})
            if c["weight"] == "negligible":
                continue
            target = c["target_section"]
            if c["structural_fit"] == "needs_new_section" and c["new_section_title"]:
                parent = target if any(s.path == target for s in sections) else sections[0].path
                path = f"{parent} > {c['new_section_title']}"
                if not any(s.path == path for s in sections):
                    level = next((s.level for s in sections if s.path == parent), 1) + 1
                    idx = max(i for i, s in enumerate(sections) if s.path == parent or s.path.startswith(parent + " > "))
                    sections.insert(idx + 1, Section(c["new_section_title"], level, path, ""))
                    notes["structural_changes"].append({"new_section": path, "paper_id": pid,
                                                        "justification": c["rationale"]})
                target = path
            elif c["structural_fit"] == "closest_fit_logged" or not any(s.path == target for s in sections):
                notes["structural_limitations"].append({"paper_id": pid, "finding_ids": c["finding_ids"],
                                                        "placed_in": target, "note": c["rationale"]})
                if not any(s.path == target for s in sections):
                    target = sections[-1].path
            plans.setdefault(target, []).append(c)

    for path, contribs in plans.items():                                        # T3.6
        sec = next(s for s in sections if s.path == path)
        material = "\n\n".join(
            source(c["paper_id"], json.dumps({"contribution": c,
                                              "findings": [f for f in extractions[c["paper_id"]]["findings"]
                                                           if f["id"] in c["finding_ids"]] or
                                              extractions[c["paper_id"]]["findings"],
                                              "limitations": extractions[c["paper_id"]]["limitations"]},
                                             ensure_ascii=False)) for c in contribs)
        out = llm.json("w3_integrate_section", INTEGRATE_SYSTEM,
                       f"Section path: {path}\n\nCURRENT SECTION BODY:\n{source('section', sec.body)}\n\n"
                       f"CONTRIBUTIONS TO INTEGRATE:\n{material}", INTEGRATE_SCHEMA, effort="high", max_tokens=64000)
        sec.body = out["markdown"]
        notes["integration_log"].append({"section": path, "changes": out["changes"]})
    return join_sections(sections)


def _rel(repo: Repo, p) -> str:
    return p.relative_to(repo.root).as_posix()
