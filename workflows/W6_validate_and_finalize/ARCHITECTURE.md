# W6_validate_and_finalize — Architecture

Implementation: `workflow_w6.py`. Calls R2 and R3. LLM task: `w6_validate`.

| Task | Approach |
|---|---|
| T6.1 | `version<N>b.md` if it exists, else `version<N>.md`. |
| Re-verification (refined target) | R3 (`version<N>` → `version<N>b`), R3 (previous approved → `version<N>b`), and R2 on `version<N>b`. R2 checks every citation deterministically and checks with the LLM only claims that are new or changed relative to `version<N>`. |
| Unrefined target | R2 citation resolution only. Claim checks rely on W4, which already verified this exact text (sketch Q3). |
| T6.2 | **Hard gates** (deterministic, cannot be overridden): dangling citations; unsupported or uncited changed claims; input papers never cited; recommendations without dispositions. **Judgment**: one call assessing each of the seven §9.1 criteria separately against the target, the full evaluation report and all check results. A criterion passes only if the judgment says yes and no gate fails. |
| T6.3 | "Final validation (W6)" section appended to the evaluation report: comparisons, verification, per-criterion table, outcome. |
| T6.4–T6.6 | Write `research_summary.md` (atomic), then mark inputs `integrated@vN` and the version `approved` with `approved_file`, then save state. |
| T6.7 | Version → `rejected` with `stage: "validation"` (forum I4). Canonical and integration untouched. |

## Decisions

- **Order of promotion.** The canonical file is written before state. A crash between the two leaves a canonical
  file that does not match the latest approved version, and W2 (T2.2/T2.3) restores it on the next run. The
  reverse order could leave state claiming an approval whose file was never promoted.
- **No fallback to `version<N>` when `version<N>b` fails** (sketch gap). The whole version is not approved.
- **`refine` verdict with nothing implemented**: the unrefined target is judged on criterion 7 by the
  validator, with no special-casing (flagged ambiguity).
