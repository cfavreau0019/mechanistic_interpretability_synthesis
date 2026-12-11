"""R1_extract_paper_knowledge: critical, reusable extraction of one paper version (spec §6.2)."""
from __future__ import annotations

from ..common import corpus, fsutil
from ..common.context import Ctx, WorkflowError
from ..common.reasoner import S, arr, enum, obj, text
from ..common.state import now

EVIDENCE = ("observational", "decodable", "intervention", "necessity", "sufficiency", "circuit_level",
            "replicated", "theoretical", "none")

SCHEMA = obj(
    research_context=obj(questions=arr(S), assumptions=arr(S), models=arr(S), datasets_tasks=arr(S), methods=arr(S)),
    findings=arr(obj(
        id=S, statement=S, kind=enum("empirical", "methodological", "theoretical"),
        quantitative=S, conditions=S, locator=S,
        evidence_types=arr(enum(*EVIDENCE)), evidence_strength=enum("strong", "moderate", "weak"),
        status=enum("demonstrated", "author_interpretation", "speculation"), critical_note=S)),
    limitations=arr(S), negative_results=arr(S), confounds_and_alternatives=arr(S), generalization_bounds=arr(S),
    relations=arr(obj(work=S, relation=enum("extends", "corroborates", "contradicts", "refines", "uses_method",
                                            "other"), note=S)),
    contribution_summary=S,
)

SYSTEM = (
    "Extract the substantive scientific content of one mechanistic interpretability paper for later synthesis "
    "and verification. Be faithful: copy numbers exactly with units, and state the model, data, task and method "
    "under which each result was obtained in 'conditions'. Give a section/figure/table locator for every finding "
    "where the paper allows (empty string otherwise). Classify evidence by what the experiment establishes, not "
    "by the authors' framing: decodability or correlation is not causal use; an intervention effect is not a "
    "complete mechanism. Mark claims that go beyond the experiments as author_interpretation or speculation. "
    "Record limitations the authors state AND confounds or alternative explanations a careful reviewer would "
    "raise. Never generalise beyond the tested conditions."
)


def extract_paper_knowledge(ctx: Ctx, paper_id: str, version: str | None = None) -> dict:
    version = version or corpus.current_version(ctx, paper_id)
    key = f"{paper_id}@{version}"
    path = ctx.repo.extraction(paper_id, version)
    if key in ctx.state.extractions and path.exists():
        return fsutil.read_json(path)  # reuse: same paper version (T.R1.7)

    blocks, basis = corpus.source_blocks(ctx, paper_id, version)
    w = corpus.work(ctx, paper_id, version)
    if basis != "full_text" and not (w and w.abstract):
        raise WorkflowError(f"R1: no accessible content for {key}")
    note = [] if basis == "full_text" else [text(
        "Only the abstract is available. Extract only what it states and mark evidence_strength 'weak' unless the "
        "abstract itself reports the evidence.")]

    # T.R1.1 - T.R1.6 in one structured reading
    result = ctx.reasoner.json("R1.extract", SYSTEM, blocks + note, SCHEMA, ctx.effort("extract"))

    # T.R1.7 retain_extraction_for_reuse
    result.update(paper_id=paper_id, version=version, basis=basis, provisional=basis != "full_text",
                  extracted_at=now())
    fsutil.write_json(path, result)
    ctx.state.extractions[key] = str(path.relative_to(ctx.repo.root)).replace("\\", "/")
    return result
