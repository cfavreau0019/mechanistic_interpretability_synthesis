# R3_compare_summaries — Architecture

Contract: `WORKFLOW_DESCRIPTION.md`. Shared interfaces: `../common/ARCHITECTURE.md`.
Implementation: `workflow_r3.py`, entry point `compare_summaries(ctx, a_md, b_md, a_label, b_label)`.

## Approach

A deterministic layer finds *what* changed. A model layer says *what it means*.

```
compare_summaries(a, b):
  T.R3.1 paragraphs of a and b, each tagged with its section; difflib alignment over paragraph texts
         → added / removed / modified (replaced pairs); plus a unified line diff for the report
  T.R3.2 move detection (code): a removed and an added paragraph with similarity ≥ 0.85 → moved (not lost)
         if nothing changed: return an empty result, with no model call
         LLM call: the hunks plus the full text of every affected section in a and b
           → claim_changes[{before, after, section_before, section_after, change_class, note}]
  T.R3.3 change_class ∈ {addition, corroboration, refinement, qualification, contradiction, correction,
         supersession, unsupported, loss, moved, reworded_same_meaning}
         provisional = class ∈ {unsupported, loss, correction, supersession}   # these need evidence R3 does not have
```

## Decisions

| Decision | Rationale |
|---|---|
| Paragraph-level alignment rather than line-level. | Summaries are prose. A paragraph is the smallest unit that still carries a claim. Line diffs break meaning across wrapped lines. |
| Moves are detected in code. | Similarity is a measurable property (R3-AC2). Doing it in code also lets the model concentrate on meaning. |
| The model sees whole affected sections, not just hunks. | §7.1 requires that changes in meaning beyond the line diff be caught, such as a qualifier removed elsewhere in the passage (R3-AC3). |
| **Classes that need evidence are marked `provisional`** (forum I3). | R3 has no access to the literature. W4 (T4.5) and W6 (T6.2) confirm or overturn these labels against the sources. Two extra labels (`moved`, `reworded_same_meaning`) let cosmetic changes be filtered out (signal-to-noise). |
| Both inputs are only read. | R3-AC6. |

## Dependencies

`difflib` (standard library), `common.markdown`, `Reasoner` (effort `diff`).

## Verification

| Criterion | Verified by |
|---|---|
| R3-AC1, AC2, AC6 | `tests/test_r_routines.py` (planted add/remove/modify, a moved paragraph, no-change short circuit) |
| R3-AC4, AC5 | Schema and the provisional flag are tested; classification accuracy is **not yet verified**. |
| R3-AC3 | Depends on the model; seeded meaning-change pairs exist in the tests only as plumbing. **Not yet verified live.** |
