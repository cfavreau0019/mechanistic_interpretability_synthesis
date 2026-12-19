"""R1_extract_paper_knowledge: one critical, structured extraction per paper version, retained for reuse."""
from __future__ import annotations

import json

from workflows.common.llm import (LLM, LLMError, SCIENTIFIC_STANDARDS, STR, arr, enum, obj, pdf_block,
                                  source, text_block)
from workflows.common.repo import Repo
from workflows.common.state import State, atomic_write_text, now

EVIDENCE = ("observational", "decodable", "intervention", "necessity", "sufficiency", "circuit_level",
            "replicated", "theoretical", "methodological")

SCHEMA = obj({
    "context": obj({"research_questions": arr(STR), "assumptions": arr(STR), "models_checkpoints": arr(STR),
                    "datasets_tasks": arr(STR), "methods": arr(STR)}),
    "findings": arr(obj({
        "id": STR,
        "statement": STR,
        "kind": enum("empirical", "methodological", "theoretical"),
        "conditions": STR,
        "quantitative": STR,
        "locator": STR,
        "evidence_types": arr(enum(*EVIDENCE)),
        "strength": enum("weak", "moderate", "strong"),
        "status": enum("demonstrated", "interpreted"),
        "critique": STR,
    })),
    "limitations": arr(STR),
    "negative_results": arr(STR),
    "alternative_explanations": arr(STR),
    "generalization_bounds": arr(STR),
    "relations": arr(obj({"work": STR, "relation": enum("corroborates", "extends", "refines", "contradicts",
                                                         "uses", "other"), "note": STR})),
})

SYSTEM = (
    "You extract the scientific content of one mechanistic interpretability paper for a living research "
    "synthesis. Be faithful and critical.\n"
    "- Each finding: the claim, the exact conditions (models/checkpoints, data/tasks, method), any numbers "
    "verbatim with units ('' if none), and a locator (section, figure, table or experiment) wherever the "
    "paper allows ('' only if truly impossible).\n"
    "- evidence_types: ALL that apply, judged by what the experiment establishes, not by the authors' framing. "
    "'decodable' = information recoverable (e.g. probes); 'intervention' = behaviour changes under "
    "ablation/patching/steering; 'necessity'/'sufficiency' only when tested as such; 'circuit_level' only for "
    "an explicit component-level mechanism; 'replicated' only if replicated across models, seeds or studies.\n"
    "- status 'interpreted' for any claim that goes beyond what the experiments show.\n"
    "- critique: weaknesses, confounds or alternative readings a careful reviewer would raise ('' if none).\n"
    "- Include the authors' limitations and negative results and any evident confounds.\n"
    "- relations: links to specific prior works the paper discusses, by title or author-year.\n"
    + SCIENTIFIC_STANDARDS
)


def key(paper_id: str, version: str) -> str:
    return f"{paper_id}@{version or 'v0'}"


def run(repo: Repo, state: State, llm: LLM, paper_id: str) -> dict:
    """Returns the extraction for the paper's current version, reusing a retained one if present."""
    paper = state.papers[paper_id]
    version = paper.get("current_version") or "v0"
    k = key(paper_id, version)
    if k in state.extractions:                                                    # reuse (unchanged version)
        path = repo.root / state.extractions[k]
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))

    meta = json.loads((repo.paper_dir(paper_id) / "metadata.json").read_text(encoding="utf-8"))
    pdf = repo.paper_pdf(paper_id, version)
    header = text_block(f"Paper: {meta.get('title')} ({paper_id}, {version}).")
    if pdf is not None:
        blocks, partial = [header, pdf_block(pdf, meta.get("title"))], False
    else:
        abstract = meta.get("abstract")
        if not abstract:
            raise LLMError(f"R1: no full text or abstract available for {paper_id}; extraction not attempted")
        blocks = [header, text_block(source("abstract-only", abstract)),
                  text_block("Only the abstract is available. Extract only what it states; mark every finding "
                             "'interpreted' unless the abstract reports the experiment establishing it.")]
        partial = True

    # T.R1.1-T.R1.6 in one structured call (they read the same text and must stay mutually consistent)
    ext = llm.json("r1_extract", SYSTEM, blocks, SCHEMA, effort="high")
    ext["_meta"] = {"paper_id": paper_id, "version": version, "partial": partial,
                    "basis": "abstract only" if partial else "full text", "extracted_at": now()}
    # T.R1.7 retain for reuse
    rel = f"state/extractions/{paper_id}__{version}.json"
    atomic_write_text(repo.root / rel, json.dumps(ext, indent=2, ensure_ascii=False))
    state.extractions[k] = rel
    state.event("extraction_retained", paper=paper_id, version=version, partial=partial)
    return ext

