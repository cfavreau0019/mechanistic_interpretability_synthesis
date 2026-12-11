# W0_run_synthesis_cycle — Implementation Evaluation

Evaluated 2026-12-11 with `python -m unittest discover -s tests -t .` (34 tests, all passing). Tests use
`ScriptedLLM` and in-memory sources, so they verify control flow and repository effects, not the quality of
scientific judgments.

Legend: **Verified** = deterministic test passes. **Structural** = the mechanism is tested, but the quality of
the judgment depends on live LLM output. **Not verified** = needs a live evaluation.

| Criterion | Status | Evidence |
|---|---|---|
| W0-AC1 Branching | Verified | `test_initial_cycle_approves_and_integrates` (approve, no recommendations), `test_incremental_refine_produces_b_and_approves_it` (refine with recommendations), `test_reject_keeps_previous_canonical_and_pending` (reject with recommendations → W5 runs, W6 skipped), `test_rerun_without_new_literature_is_noop` (noop). Reject without recommendations is not separately tested; it takes the same code path minus W5. |
| W0-AC2 W1 failure non-fatal | Verified | `test_w1_failure_is_non_fatal` |
| W0-AC3 Single closed exit | Verified | `test_injected_failure_is_contained_and_reconciled`: a failure injected into W4 closes the run as `incomplete`, the canonical file is unchanged, and the papers stay pending. |
| W0-AC4 Reconciliation | Verified | `test_interrupted_run_is_reconciled`; N is not reused (`test_injected_failure_...` → v3). |
| W0-AC5 Idempotence | Verified | `test_rerun_without_new_literature_is_noop`: identical repository files, one more run record. |
| W0-AC6 Canonical protected | Verified | `test_reject_...`, `test_initial_reject_leaves_no_canonical`, `test_validation_failure_is_not_approved` |
| W0-AC7 Rejection recorded | Verified | `test_reject_...` (state `rejected`/`evaluation`, report "Outcome" section, inputs pending). |
| W0-AC8 Run record sufficient | Verified | `test_run_record_is_sufficient` |

## Qualitative dimensions

- **Thin orchestration:** W0 contains only the sketch's conditions plus failure handling (about 70 lines of
  logic). No scientific decisions.
- **Graceful degradation:** W1 saves after every candidate, so partial discovery survives a crash. A mid-cycle
  failure loses only the current candidate version, which is kept as history.
- **Restart cost:** an interrupted cycle is re-synthesized in full under a new N. R1 extractions are reused,
  so the repeated cost is synthesis and evaluation only.

## Limitations and unresolved issues

- **Not run end-to-end against the live API.** No credentials were available, and a full cycle costs money,
  so it needs the user's approval. The first live run should use a small `W1.Config` (e.g. `per_query=3`).
- **Rejected cycles retry under a new N with unchanged inputs** (sketch Q5). The test documents this
  behaviour. It can consume budget repeatedly until a policy is decided.
- **W5 runs after a reject verdict but its output is never validated** (forum I1). Kept as specified.
- **Concurrent runs** are not guarded.
