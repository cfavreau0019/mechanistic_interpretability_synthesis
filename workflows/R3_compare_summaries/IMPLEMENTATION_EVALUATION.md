# R3_compare_summaries — Implementation Evaluation

| Criterion | Status | Evidence |
|---|---|---|
| R3-AC1 Complete diff | Verified | `test_small_meaning_changes_detected`, `test_deletion_is_loss_and_provisional`, `test_identical_inputs_empty` (nothing spurious). |
| R3-AC2 Relocation not reported as loss | Verified | `test_relocation_not_reported_as_loss` (moved and lightly reworded sentence → `moved_modified`). |
| R3-AC3 Meaning changes detected | Verified (detection) / Not verified (classification) | "suggests→shows" and a dropped scope phrase are both detected as `modified` claims. Whether the live classifier labels them consequential is not verified. |
| R3-AC4 Each claim classified | Verified | Every change gets a class (LLM or deterministic default). Evidence-dependent classes are flagged provisional. |
| R3-AC5 Usable by every caller | Verified | W4 and W6 both render R3 output in reports (cycle tests). |
| R3-AC6 Read-only | Verified | Pure function of two strings. |

## Limitations

- The similarity threshold (0.6) is untuned on real summaries.
- A removed sentence whose loss changes the meaning of its neighbours is detected as `removed`, but the effect on
  the neighbours depends on the live classifier.
