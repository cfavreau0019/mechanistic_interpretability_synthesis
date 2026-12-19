# W6_validate_and_finalize — Implementation Evaluation

| Criterion | Status | Evidence |
|---|---|---|
| W6-AC1 Target selection | Verified | `test_incremental_refine...` approves `version2b`. The initial cycle without recommendations approves `version1`. |
| W6-AC2 Refined target re-verified | Verified | The report shows both R3 comparisons and the R2 result (`test_incremental_refine...`). |
| W6-AC3 Seven criteria explicit | Verified (structure) | A per-criterion table. A criterion the validator omits counts as failed. |
| W6-AC4 Seeded regressions fail | Partly verified | Deterministic gates block dangling citations, uncited input papers and undisposed recommendations. This was exercised for real when the preamble bug made validation fail. Regressions detectable only by judgment need a live test. |
| W6-AC5 Exact promotion | Verified | The canonical file is byte-identical to the target. History files are unchanged apart from appended report sections. |
| W6-AC6 Integration marks exact | Verified | Exactly the input set becomes `integrated@vN`. Nothing changes on failure (`test_validation_failure_is_not_approved`). |
| W6-AC7 Failure is safe | Verified | `test_validation_failure_is_not_approved`, `test_initial_reject_leaves_no_canonical`. A crash between the canonical write and the state save is repaired by W2's T2.3 (by design; not fault-injected at that exact point). |
| W6-AC8 Outcome recorded in both places | Verified | Report section plus `state.versions[N]` (`approved_file` or `stage: validation`). |
| W6-AC9 Unresolved recommendations weighed | Structural | The gate requires dispositions. Whether one "precludes approval" is the validator's judgment, informed by the dispositions' implications. |

## Limitations

- An unrefined target gets no fresh claim check (it relies on W4, sketch Q3).
- No fallback to `version<N>` when `version<N>b` fails.
