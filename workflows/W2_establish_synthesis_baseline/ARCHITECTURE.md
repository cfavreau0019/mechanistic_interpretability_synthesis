# W2_establish_synthesis_baseline — Architecture

Implementation: `workflow_w2.py`. Fully deterministic (no LLM): every decision follows from recorded state.

| Task | Approach |
|---|---|
| T2.1 | Highest-numbered version with status `approved`. Its `approved_file` (either `version<N>.md` or `version<N>b.md`) is the baseline. Raises `BaselineError` if that file is unreadable. |
| T2.2 | Byte comparison of `research_summary.md` with the baseline file. |
| T2.3 | On mismatch or absence, the baseline content is written to `research_summary.md` and a `canonical_restored` event is logged. No re-synthesis. |
| Mode | No approved version → `initial` with every accepted (incl. provisional) paper. Otherwise `incremental` with every accepted paper whose `integration_status ≠ integrated` (T2.4). An empty set → `noop`. |
| T2.5 | `N = max(numbers in state ∪ numbers in summary/ file names) + 1`, so rejected, incomplete and orphaned numbers are never reused. |

## Decisions

- **State is authoritative for approval** (sketch Q10). A canonical file with no approved version in state is
  reported and left untouched, never adopted as a baseline.
- **T2.4 needs no separate "failed cycle inputs" query.** Papers become `integrated` only in W6, so the inputs
  of rejected or incomplete cycles are still pending by construction.
- **Provisional papers are included in the input set** (sketch Q4 unresolved). This is the literal reading of
  "all accepted papers".
