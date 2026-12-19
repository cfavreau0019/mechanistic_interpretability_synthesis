"""R3_compare_summaries: textual diff + claim-level mapping + semantic classification.

T.R3.1 and T.R3.2 are deterministic; T.R3.3 uses the LLM when one is given.
"""
from __future__ import annotations

import difflib

from workflows.common.llm import BOOL, LLM, SCIENTIFIC_STANDARDS, STR, arr, enum, obj, source
from workflows.common.text import claims, normalize

CLASSES = ("addition", "corroboration", "refinement", "qualification", "contradiction", "correction",
           "supersession", "unsupported", "loss", "no_change_in_meaning")
EVIDENCE_DEPENDENT = {"unsupported", "loss", "correction", "supersession"}   # forum decision I3
MATCH_RATIO = 0.6
BATCH = 40

SCHEMA = obj({"changes": arr(obj({
    "id": STR, "semantic_class": enum(*CLASSES), "meaning_changed": BOOL, "cosmetic": BOOL,
    "consequential": BOOL, "explanation": STR}))})

SYSTEM = (
    "You classify changes between two versions of a mechanistic interpretability research summary. Each "
    "change pairs an OLD claim with a NEW claim (either may be empty). Judge the change in scientific "
    "meaning, including small edits: removed hedges ('suggests' -> 'shows'), widened or narrowed scope, "
    "causal vs correlational wording, dropped qualifiers, removed results. Use the section context to judge "
    "whether a removal changes what the remaining text means. semantic_class: addition (new content), "
    "corroboration, refinement, qualification (adds/keeps a caveat), contradiction, correction, supersession, "
    "unsupported (new wording claims more than the old evidence wording), loss (knowledge removed without "
    "replacement), no_change_in_meaning. You do not see the literature: classes that depend on evidence are "
    "provisional. cosmetic=true only for formatting or wording with identical meaning. consequential=true if "
    "a reader's understanding of a scientific claim changes. " + SCIENTIFIC_STANDARDS
)


def textual_diff(a: str, b: str) -> dict:                                       # T.R3.1
    ops = difflib.SequenceMatcher(None, a.splitlines(), b.splitlines(), autojunk=False).get_opcodes()
    counts = {"insert": 0, "delete": 0, "replace": 0}
    for tag, i1, i2, j1, j2 in ops:
        if tag in counts:
            counts[tag] += 1
    diff = "\n".join(difflib.unified_diff(a.splitlines(), b.splitlines(), "a", "b", lineterm="", n=1))
    return {"additions": counts["insert"], "deletions": counts["delete"], "modifications": counts["replace"],
            "unified": diff}


def map_claims(a: str, b: str) -> list[dict]:                                   # T.R3.2
    ca, cb = claims(a), claims(b)
    nb = [normalize(c.text) for c in cb]
    used_b: set[int] = set()
    changes, unmatched_a = [], []
    by_text: dict[str, list[int]] = {}
    for j, t in enumerate(nb):
        by_text.setdefault(t, []).append(j)
    for c in ca:                                       # identical sentences: unchanged or moved
        t = normalize(c.text)
        js = [j for j in by_text.get(t, []) if j not in used_b]
        if js:
            j = next((j for j in js if cb[j].section == c.section), js[0])
            used_b.add(j)
            if cb[j].section != c.section:
                changes.append(_change("moved", c, cb[j]))
        else:
            unmatched_a.append(c)
    for c in unmatched_a:                              # reworded (possibly moved) or removed
        t = normalize(c.text)
        best, best_r = None, MATCH_RATIO
        for j, tb in enumerate(nb):
            if j in used_b:
                continue
            r = difflib.SequenceMatcher(None, t, tb, autojunk=False).ratio()
            if r > best_r:
                best, best_r = j, r
        if best is None:
            changes.append(_change("removed", c, None))
        else:
            used_b.add(best)
            kind = "modified" if cb[best].section == c.section else "moved_modified"
            changes.append(_change(kind, c, cb[best], ratio=round(best_r, 3)))
    for j, c in enumerate(cb):
        if j not in used_b:
            changes.append(_change("added", None, c))
    for i, ch in enumerate(changes):
        ch["id"] = f"c{i + 1}"
    return changes


def _change(kind, old, new, ratio=None) -> dict:
    return {"kind": kind, "old": old.text if old else "", "new": new.text if new else "",
            "old_section": old.section if old else "", "new_section": new.section if new else "",
            "old_citations": old.cited_ids if old else [], "new_citations": new.cited_ids if new else [],
            "similarity": ratio}


def _default_class(ch: dict) -> dict:
    cls = {"added": "addition", "removed": "loss", "moved": "no_change_in_meaning"}.get(ch["kind"])
    return {"semantic_class": cls, "meaning_changed": ch["kind"] != "moved", "cosmetic": False,
            "consequential": ch["kind"] != "moved", "explanation": "deterministic default (no LLM)"}


def run(a: str, b: str, llm: LLM | None = None, label_a: str = "a", label_b: str = "b") -> dict:
    diff = textual_diff(a, b)
    changes = map_claims(a, b)
    if llm is not None:                                                         # T.R3.3
        for start in range(0, len(changes), BATCH):
            batch = [c for c in changes[start:start + BATCH] if c["kind"] != "moved"]
            if not batch:
                continue
            listing = "\n\n".join(
                f"id={c['id']} kind={c['kind']}\nOLD [{c['old_section']}]: {c['old']}\n"
                f"NEW [{c['new_section']}]: {c['new']}" for c in batch)
            out = llm.json("r3_classify_changes", SYSTEM, source("changes", listing), SCHEMA, effort="medium")
            got = {r["id"]: r for r in out["changes"]}
            for c in batch:
                c.update({k: v for k, v in got.get(c["id"], _default_class(c)).items() if k != "id"})
    for c in changes:
        if "semantic_class" not in c:
            c.update(_default_class(c))
        c["provisional"] = c["semantic_class"] in EVIDENCE_DEPENDENT
    return {"a": label_a, "b": label_b, "diff": diff, "changes": changes,
            "counts": {k: sum(1 for c in changes if c["kind"] == k)
                       for k in ("added", "removed", "modified", "moved", "moved_modified")}}


def render(result: dict, include_cosmetic: bool = False) -> str:
    lines = [f"Comparison `{result['a']}` → `{result['b']}`: "
             + ", ".join(f"{v} {k.replace('_', ' ')}" for k, v in result["counts"].items()),
             "",
             f"Line-level diff: {result['diff']['additions']} additions, {result['diff']['deletions']} deletions, "
             f"{result['diff']['modifications']} modifications.", ""]
    shown = [c for c in result["changes"] if include_cosmetic or not c.get("cosmetic")]
    if shown:
        lines += ["| id | change | class | consequential | old | new | note |", "|---|---|---|---|---|---|---|"]
        for c in shown:
            cls = c["semantic_class"] + (" (provisional)" if c.get("provisional") else "")
            lines.append(f"| {c['id']} | {c['kind']} | {cls} | {'yes' if c.get('consequential') else 'no'} | "
                         f"{_cell(c['old'])} | {_cell(c['new'])} | {_cell(c.get('explanation', ''))} |")
    hidden = len(result["changes"]) - len(shown)
    if hidden:
        lines.append(f"\n{hidden} cosmetic change(s) not shown.")
    return "\n".join(lines)


def _cell(s: str) -> str:
    return (s or "").replace("|", "\\|").replace("\n", " ")
