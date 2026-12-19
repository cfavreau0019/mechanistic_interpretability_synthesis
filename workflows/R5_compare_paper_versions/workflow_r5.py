"""R5_compare_paper_versions: provenance of the earlier version + substantive-change decision."""
from __future__ import annotations

import json
from pathlib import Path

from workflows.common.llm import (BOOL, LLM, SCIENTIFIC_STANDARDS, STR, arr, obj, pdf_block, source,
                                  text_block)
from workflows.common.repo import Repo
from workflows.common.state import State

SCHEMA = obj({
    "substantive": BOOL,
    "changes": arr(obj({"change": STR, "kind": STR, "affected_claim": STR,
                        "old_location": STR, "new_location": STR})),
    "basis": STR,
})

SYSTEM = (
    "You compare two versions of the same research paper for a mechanistic interpretability synthesis. "
    "A revision is SUBSTANTIVE if it changes results, numbers, claims, evidence, methods, conclusions, "
    "limitations or negative results, adds or removes experiments, or withdraws a claim. Typo fixes, "
    "formatting, camera-ready layout, reworded prose with the same meaning and bibliography updates are "
    "NOT substantive. Report only changes you can see in the material; never infer changes. "
    "For each substantive change give its kind (result|claim|method|experiment|limitation|withdrawal|other), "
    "the affected claim, and its location in each version ('' if absent). " + SCIENTIFIC_STANDARDS
)


def run(repo: Repo, state: State, llm: LLM, paper_id: str, old_version: str,
        new_record: dict, new_version: str, new_full_text: Path | None) -> dict:
    # T.R5.1 preserve prior version provenance: the old version directory and metadata entry are
    # never removed (R4 only adds); here we record the link from new to old.
    meta_path = repo.paper_dir(paper_id) / "metadata.json"
    old_meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    old_pdf = repo.paper_pdf(paper_id, old_version)
    result = {"paper_id": paper_id, "previous_version": old_version, "new_version": new_version}
    state.event("revision_linked", paper=paper_id, old=old_version, new=new_version)

    # T.R5.2 identify substantive changes and affected claims
    if new_full_text is None or old_pdf is None:
        which = "later" if new_full_text is None else "earlier"
        result.update(substantive=True, comparable=False, changes=[],
                      basis=f"The {which} version's full text is inaccessible, so no comparison was possible "
                            "and no changes are asserted. Treated as substantive by provisional project "
                            "decision (forums/implementation_shared_interfaces.md).")
        return result
    blocks = [text_block(f"EARLIER VERSION {old_version} of '{old_meta.get('title')}':"),
              pdf_block(old_pdf, f"{paper_id} {old_version}"),
              text_block(f"LATER VERSION {new_version}:"), pdf_block(new_full_text, f"{paper_id} {new_version}"),
              text_block(source("later-version-author-comment", new_record.get("comment") or ""))]
    out = llm.json("r5_compare_versions", SYSTEM, blocks, SCHEMA, effort="medium")
    result.update(out, comparable=True)
    return result
