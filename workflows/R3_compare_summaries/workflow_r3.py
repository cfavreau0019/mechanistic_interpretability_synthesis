"""R3_compare_summaries: textual diff plus the scientific meaning of each change (spec §7.1, §9.1)."""
from __future__ import annotations

import difflib

from ..common import markdown
from ..common.context import Ctx
from ..common.reasoner import S, B, arr, as_json, document, enum, obj

CLASSES = ("addition", "corroboration", "refinement", "qualification", "contradiction", "correction",
           "supersession", "unsupported", "loss", "moved", "reworded_same_meaning")
NEEDS_EVIDENCE = {"unsupported", "loss", "correction", "supersession"}
MOVE_THRESHOLD = 0.85

SCHEMA = obj(claim_changes=arr(obj(before=S, after=S, section_before=S, section_after=S,
                                   change_class=enum(*CLASSES), consequential=B, note=S)))

SYSTEM = (
    "Two versions of a research summary are given with the paragraphs that changed and the full sections they "
    "belong to. Describe each change in terms of the scientific claims affected: quote the claim before and after "
    "(empty string if none), and classify it. Detect changes of meaning that the paragraph diff alone hides: "
    "removed hedges or qualifiers, widened scope, causal versus correlational wording, and deletions that alter "
    "the meaning of the remaining text. Use 'moved' or 'reworded_same_meaning' when the claim is unchanged. Mark "
    "a change consequential if it alters what a reader would believe about the evidence."
)


def _paragraphs(md: str) -> list[tuple[str, str]]:
    _, sections = markdown.split_sections(md)
    out = []
    for s in sections:
        for para in s.body.split("\n\n"):
            if para.strip():
                out.append((s.heading, " ".join(para.split())))
    return out


def compare_summaries(ctx: Ctx, a_md: str, b_md: str, a_label: str, b_label: str) -> dict:
    # T.R3.1 compute_textual_diff
    pa, pb = _paragraphs(a_md), _paragraphs(b_md)
    sm = difflib.SequenceMatcher(a=pa, b=pb, autojunk=False)  # align on (section, text)
    added, removed, modified = [], [], []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag in ("delete", "replace"):
            removed += [{"section": s, "text": t} for s, t in pa[i1:i2]]
        if tag in ("insert", "replace"):
            added += [{"section": s, "text": t} for s, t in pb[j1:j2]]

    # T.R3.2 map_changes_to_scientific_claims: first pair near-identical paragraphs (moved / lightly edited)
    moved = []
    for r in list(removed):
        best = max(added, key=lambda a: difflib.SequenceMatcher(a=r["text"], b=a["text"]).ratio(), default=None)
        if best is None:
            continue
        ratio = difflib.SequenceMatcher(a=r["text"], b=best["text"]).ratio()
        if ratio >= MOVE_THRESHOLD:
            removed.remove(r)
            added.remove(best)
            pair = {"before": r, "after": best, "similarity": round(ratio, 3)}
            if r["section"] != best["section"]:
                moved.append(pair)
            elif r["text"] != best["text"]:
                modified.append(pair)
            # identical text in the same section = reordering only, not a change
    unified = "".join(difflib.unified_diff(a_md.splitlines(True), b_md.splitlines(True), a_label, b_label))
    textual = {"added": added, "removed": removed, "modified": modified, "moved": moved}
    result = {"a": a_label, "b": b_label, "textual": textual, "unified_diff": unified, "claim_changes": []}
    if not (added or removed or modified or moved):
        return result

    touched = {x["section"] for x in added + removed} | {p[k]["section"] for p in modified + moved
                                                         for k in ("before", "after")}
    _, sa = markdown.split_sections(a_md)
    _, sb = markdown.split_sections(b_md)
    context = [document(f"{a_label} :: {s.heading}", s.body) for s in sa if s.heading in touched] + \
              [document(f"{b_label} :: {s.heading}", s.body) for s in sb if s.heading in touched]
    out = ctx.reasoner.json("R3.classify_changes", SYSTEM, [as_json("paragraph changes", textual)] + context,
                            SCHEMA, ctx.effort("diff"))

    # T.R3.3 classify_change_semantics (classes needing evidence are provisional: confirmed by W4/W6)
    for c in out["claim_changes"]:
        c["provisional"] = c["change_class"] in NEEDS_EVIDENCE
    result["claim_changes"] = out["claim_changes"]
    return result


def render(diff: dict) -> str:
    t = diff["textual"]
    lines = [f"Comparison `{diff['a']}` → `{diff['b']}`: {len(t['added'])} added, {len(t['removed'])} removed, "
             f"{len(t['modified'])} modified, {len(t['moved'])} moved paragraphs.", ""]
    for c in diff["claim_changes"]:
        if c["change_class"] in ("moved", "reworded_same_meaning") and not c["consequential"]:
            continue
        flag = " (provisional: needs evidence)" if c["provisional"] else ""
        lines.append(f"- **{c['change_class']}**{flag} [{c['section_before'] or '—'} → {c['section_after'] or '—'}]: "
                     f"before: \"{c['before']}\" · after: \"{c['after']}\" — {c['note']}")
    return "\n".join(lines) + "\n"
