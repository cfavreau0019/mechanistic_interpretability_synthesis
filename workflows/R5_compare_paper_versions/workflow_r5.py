"""R5_compare_paper_versions: preserve provenance and decide whether a revision is substantive (spec §5.3)."""
from __future__ import annotations

from ..common import corpus
from ..common.context import Ctx
from ..common.reasoner import S, B, arr, document, enum, obj, pdf, text
from ..common.sources import Work

CHANGE_KINDS = ("result_changed", "claim_strengthened", "claim_weakened", "claim_withdrawn", "method_corrected",
                "experiment_added", "experiment_removed", "negative_result_added", "editorial")

SCHEMA = obj(
    changes=arr(obj(kind=enum(*CHANGE_KINDS), description=S, old_locator=S, new_locator=S, affected_claim=S)),
    substantive=B,
    summary=S,
)

SYSTEM = (
    "Compare two versions of the same research paper. List every change to results, claims, evidence, methods, "
    "experiments or conclusions, citing the location in each version. Classify purely presentational changes "
    "(typos, formatting, layout, bibliography) as 'editorial'. A revision is substantive if any non-editorial "
    "change exists. Report only changes you can see in the material provided."
)


def compare_paper_versions(ctx: Ctx, paper_id: str, old_version: str, new_work: Work,
                           new_pdf: bytes | None) -> dict:
    new_version = new_work.version_label
    record = {"old_version": old_version, "new_version": new_version}  # T.R5.1 (R4 persists the link)

    # T.R5.2 identify_substantive_changes_and_affected_claims
    old_pdf = corpus.full_text(ctx, paper_id, old_version)
    old_work = corpus.work(ctx, paper_id, old_version)
    if old_pdf and new_pdf:
        basis = "full_text"
        content = [text("OLD VERSION:"), pdf(old_pdf, f"{paper_id} {old_version}"),
                   text("NEW VERSION:"), pdf(new_pdf, f"{paper_id} {new_version}")]
    elif old_work and (old_work.abstract or new_work.abstract or new_work.comments):
        basis = "metadata"
        content = [document(f"old version {old_version}", f"Abstract: {old_work.abstract}\nComments: {old_work.comments}"),
                   document(f"new version {new_version}", f"Abstract: {new_work.abstract}\nComments: {new_work.comments}"),
                   text("Full texts were unavailable; judge only from these records and say so in the summary.")]
    else:
        return {**record, "basis": "none", "substantive": True, "changes": [],
                "summary": "Versions could not be compared (no content available). Treated as substantive by "
                           "default so that a possible correction is not missed."}

    result = ctx.reasoner.json("R5.compare_versions", SYSTEM, content, SCHEMA, ctx.effort("compare_versions"))
    substantive = any(c["kind"] != "editorial" for c in result["changes"]) or result["substantive"]
    return {**record, "basis": basis, "substantive": substantive, "changes": result["changes"],
            "summary": result["summary"]}
