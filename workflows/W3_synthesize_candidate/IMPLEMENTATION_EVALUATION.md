# W3_synthesize_candidate — Implementation Evaluation

| Criterion | Status | Evidence |
|---|---|---|
| W3-AC1 Artifacts and boundaries | Verified | Cycle tests: only `version<N>.md` and its notes are written. Baseline and canonical are unchanged until W6. |
| W3-AC2 Coverage | Structural | Every uncited input paper is listed in the notes with a reason (deterministic post-check). Whether *substantive* contributions are represented needs a live evaluation. |
| W3-AC3 Citation integrity | Structural | Prompts restrict citations to supplied paper ids. W4/W6's R2 catches violations. A real defect of this kind was found and fixed during evaluation: the preamble contained literal citation syntax, which R2 reported as dangling and which blocked approval. |
| W3-AC4 Epistemic precision | Not verified | Needs live runs. Method: seed inputs whose papers show only decodability, then check that the synthesis does not state causal use (judged with R2 plus manual review of about 20 sampled claims). |
| W3-AC5 Preservation | Verified (mechanism) | Section-confined edits. `test_incremental_refine...` asserts every line of the baseline survives in candidate 2. Whether a live model keeps qualifications *within* the edited section is not verified. |
| W3-AC6 Disagreements characterised | Not verified | The schema forces a disagreement-nature judgment when a claim is challenged. Live test: a seeded contradicting paper. |
| W3-AC7 Structure fits mode | Structural | Initial: outline from literature, composed per section. Incremental: only `needs_new_section` creates sections, with justification logged. |
| W3-AC8 Synthesis notes complete | Verified | Notes hold inputs, not-represented papers, structural limitations and changes, and the integration log. |

## Qualitative dimensions

Integration depth, proportionality, informativeness and usefulness for §12 questions are **not yet assessed**.
Method: after the first live cycle, have an MI researcher rate 5 sections against these dimensions, and compare
against a single-call whole-document baseline only if the ratings are poor.

## Limitations

- In incremental mode only the target section is edited, so knock-on inconsistencies in other sections are left
  to W4 dimension B/E and W5.
- Initial synthesis at large scale (hundreds of papers) is untested for context and cost.
