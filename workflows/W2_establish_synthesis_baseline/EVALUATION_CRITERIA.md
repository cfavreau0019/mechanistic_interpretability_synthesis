# W2_establish_synthesis_baseline — Evaluation Criteria

## Mandatory acceptance criteria

**W2-AC1 The mode decision is correct for each scenario.**

| State before W2 | Expected result |
|---|---|
| No approved version; accepted papers exist | `initial`; `input_set` = all accepted papers; no baseline |
| No approved version; no accepted papers | `noop` |
| Approved version; pending papers exist | `incremental`; `input_set` = exactly the unintegrated papers |
| Approved version; nothing pending | `noop` |
| Previous initial candidate rejected | `initial` again, with all accepted papers |

**W2-AC2 The latest approved version is identified correctly.** It is the highest-numbered version whose status
is approved, resolved to `version<N>b` when the refinement was approved. Draft, evaluated, rejected and
incomplete versions are never chosen, even if they have higher numbers.

**W2-AC3 The canonical file is restored without re-synthesis.** When `research_summary.md` is deleted or
altered, W2 restores content identical to the latest approved version's file. If nothing is pending, the result
is `noop`. No numbered file is created.

**W2-AC4 `input_set` is exact.** It includes pending papers, papers with substantive revisions, and inputs of
earlier rejected or incomplete cycles. It excludes integrated papers without substantive revisions and all
non-accepted candidates.

**W2-AC5 Version numbers are never reused.** `N` is strictly greater than every number in `state.versions` and
every number found in `summary/`, including rejected and incomplete ones. `noop` allocates no number.

**W2-AC6 No unintended writes.** Apart from a canonical restoration, W2 changes no file in `summary/` or
`papers/`.

## Qualitative dimensions

- **Diagnosability:** how clearly W2 reports inconsistencies between `state` and the repository, and what it
  chose to do about them.
- **Robustness to partial state:** whether it behaves sensibly (and conservatively) when `state` is incomplete,
  even though the expected behaviour is not specified.
- **Simplicity:** W2's decisions follow from recorded state and need no scientific judgment. Solutions whose
  outcome for the same state could vary between runs are weaker.
