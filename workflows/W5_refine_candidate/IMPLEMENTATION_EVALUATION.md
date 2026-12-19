# W5_refine_candidate — Implementation Evaluation

| Criterion | Status | Evidence |
|---|---|---|
| W5-AC1 Every recommendation dispositioned | Verified | Missing triage answers default to `defer` with a stated reason. The disposition table appears in the report (`test_incremental_refine...`). |
| W5-AC2 Implemented = verifiably implemented | Verified (mechanism) | An `implement` not reported as applied becomes `infeasible`. Whether the reported change actually fixes the problem needs live review. |
| W5-AC3 Changes attributable | Structural | The prompt forbids unrecommended edits, and W6's R3 `v<N>`→`v<N>b` comparison exposes them. Not automatically enforced. |
| W5-AC4 Critical triage | Not verified | Live test: a recommendation contradicting the cited evidence should be rejected. |
| W5-AC5 History preserved | Verified | `version<N>` is unchanged and `b` exists only when something was implemented (cycle tests). |
| W5-AC6 No new defects | Structural | Checked by W6's re-verification, not by W5 itself. |
| W5-AC7 Dispositions in the report | Verified | A separate "Refinement dispositions (W5)" section. |

## Limitations

- A whole-document rewrite risks collateral edits. W6 reports them, but nothing reverts them automatically.
- After a `reject` verdict, W5 still writes a `b` that is never validated (forum I1, kept per sketch). The report
  says so explicitly.
