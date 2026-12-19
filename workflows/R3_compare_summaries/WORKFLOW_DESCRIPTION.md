# R3_compare_summaries — Workflow Description

Source: `WORKFLOW_SKETCH_v2.md` (R3, T.R3.1–T.R3.3); `SPECIFICATION.md` §7.1, §7.2-C, §9.1.

## Purpose

Describe how one summary version differs from another, both textually and in scientific meaning. R3 supplies
the diff that §7.1 requires and the change classification that dimension C (§7.2-C) and final validation
(§9.1) depend on. It distinguishes moved content from removed content, and rewording from a change in meaning.

Called by:
- W4: (previous approved, candidate N), incremental mode;
- W6: (`version<N>`, `version<N>b`) and (previous approved, `version<N>b`).

## Inputs

- Summary `a` (the earlier or reference version) and summary `b` (the later version).
- Read access to the surrounding sections of both, for context.

## Outputs

- A textual diff: additions, deletions, modifications (T.R3.1).
- A mapping of textual changes to the scientific claims they affect, showing what was moved, removed or reworded
  (T.R3.2).
- A semantic class for each changed claim (T.R3.3): `addition | corroboration | refinement | qualification |
  contradiction | correction | supersession | unsupported | loss`.

## Preconditions

- Both `a` and `b` are complete documents.

## Steps

1. **T.R3.1 compute_textual_diff**.
2. **T.R3.2 map_changes_to_scientific_claims** — Read the surrounding and related sections to tell relocation
   from deletion and to catch changes in meaning that span passages.
3. **T.R3.3 classify_change_semantics**.

## Completion conditions

- **Successful:** Every textual change is accounted for and every affected claim is classified.
- **Unnecessary:** Not applicable within its callers. For identical inputs, an empty result is valid.
- **Unsuccessful:** The comparison cannot be completed. The caller must not treat a partial comparison as
  complete.

## Constraints

- Changes in meaning that a line-level diff does not show must be identified (§7.1).
- R3 is read-only.

## Ambiguities and inconsistencies (flagged, not resolved)

- **`unsupported` and `loss` need evidence.** Classifying a change as `unsupported`, `correction` or
  `supersession`, or a removal as an unjustified `loss` rather than a justified one, requires the literature. The
  literature is not among R3's inputs (`a`, `b` only). Either R3 needs access to the sources, or these classes
  are provisional labels that W4 (T4.5) and W6 (T6.2) must confirm. The sketch does not say which.
- **Overlapping classes.** The classification mixes the relation of a change to the evidence (`corroboration`,
  `contradiction`) with judgments of its legitimacy (`unsupported`, `loss`). A change may need one label of each
  kind.
