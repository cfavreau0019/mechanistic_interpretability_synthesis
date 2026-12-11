# R3_compare_summaries — Evaluation Criteria

Assess R3 on pairs of summaries built from a base document with known, planted edits.

## Mandatory acceptance criteria

**R3-AC1 Complete textual diff.** Every planted addition, deletion and modification appears in the diff.
Nothing unchanged is reported as changed.

**R3-AC2 Relocation is not reported as loss.** A paragraph moved to another section, possibly lightly reworded,
is reported as moved, not as one deletion and one addition.

**R3-AC3 Changes in meaning are detected.** Each of the following is reported as a change to the affected claim,
even though the edit is small:
- a hedge removed ("suggests" → "shows");
- a scope widened ("in GPT-2 small" removed);
- a causal verb replaced by a correlational one, or the reverse;
- a qualifier removed from another sentence;
- a sentence deleted whose loss changes the meaning of the passage that remains.

**R3-AC4 Each changed claim is classified.** Each changed claim gets a class from the defined set, and the class
is defensible for the planted edit (for example, an added caveat is `qualification`, and a removed result with
no replacement is `loss`).

**R3-AC5 The results work for every caller.** The same output serves W4 dimension C and W6's two comparisons. For
each consequential change, a caller can read the original and the revised claim directly from the output.

**R3-AC6 Read-only.** Both inputs are unchanged.

## Qualitative dimensions

- **Signal-to-noise:** cosmetic edits (formatting, renumbering) are grouped or suppressed, so that scientific
  changes stand out.
- **Granularity:** changes are reported at the level of claims, not lines or whole sections.
- **Transparency about uncertainty:** classes that need evidence the inputs do not contain are marked
  provisional rather than asserted.
