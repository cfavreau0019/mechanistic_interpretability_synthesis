# W2_establish_synthesis_baseline — Implementation Evaluation

W2 is deterministic, so every mandatory criterion is testable without an LLM.

| Criterion | Status | Evidence |
|---|---|---|
| W2-AC1 Mode table | Verified | `W2Tests.test_table` (noop on empty; initial; noop when all integrated; incremental with exactly the unintegrated accepted papers, excluding rejected ones). The row "initial again after a rejected initial" is covered by `test_initial_reject_leaves_no_canonical` plus the table logic. |
| W2-AC2 Latest approved | Verified | `test_b_file_is_baseline_when_approved` (a `b` file is the baseline, and a higher-numbered draft is ignored). |
| W2-AC3 Restore without re-synthesis | Verified | `test_canonical_restored_when_deleted` (byte-identical restore, outcome noop, no new file). |
| W2-AC4 Exact input set | Verified | `test_table`, `test_reject_keeps_previous_canonical_and_pending` (rejected-cycle inputs re-collected). |
| W2-AC5 N never reused | Verified | `test_table` (N=6 after versions 1, 2, 5), `test_injected_failure_...` (N=3 after incomplete v2). |
| W2-AC6 No unintended writes | Verified | `test_rerun_without_new_literature_is_noop` (file set unchanged). |

## Qualitative dimensions

- **Diagnosability:** restorations and an untracked canonical file are reported in `Baseline.notes`, which W0
  writes into the run record.
- **Robustness to partial state:** an approved version whose file is missing raises `BaselineError`. W0 then
  closes the run `incomplete` rather than guessing.

## Limitations

- A repository whose `state/state.json` is lost cannot recover approval history. Numbered files alone are not
  trusted (sketch Q10 is decided in favour of state).
