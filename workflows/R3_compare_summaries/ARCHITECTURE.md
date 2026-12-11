# R3_compare_summaries — Architecture

Implementation: `workflow_r3.py`. LLM task: `r3_classify_changes` (optional). Read-only.

| Task | Approach |
|---|---|
| T.R3.1 | `difflib` line diff: counts of insertions, deletions and replacements, plus unified diff text. |
| T.R3.2 | Deterministic claim mapping. Identical normalised sentences are unchanged, or `moved` if their section changed. Remaining old sentences are paired with the most similar unmatched new sentence (similarity ratio > 0.6) as `modified` or `moved_modified`. Unpaired old sentences are `removed`, unpaired new ones `added`. |
| T.R3.3 | Batched LLM classification of non-moved changes, with section context: semantic class, whether the meaning changed, cosmetic, consequential, explanation. Without an LLM, deterministic defaults apply (added → addition, removed → loss, moved → no change). |
| Provisional classes | `unsupported`, `loss`, `correction` and `supersession` need evidence R3 does not have, so they are flagged `provisional` for W4 (T4.5) and W6 (T6.2) to confirm (forum I3). |

## Decisions

- **Sentence-level claims** are the unit, because the criteria ask for claim-level reporting and detection of
  small changes in meaning. Paragraph-level matching would hide a dropped qualifier inside a long paragraph.
- **The class list adds `no_change_in_meaning`** so that reworded but equivalent sentences can be labelled
  without forcing a semantic class onto them.
- **Known limit:** the 0.6 threshold can pair a heavily rewritten sentence with an unrelated one in a dense
  section. Not observed in tests; to be evaluated on real summaries.
