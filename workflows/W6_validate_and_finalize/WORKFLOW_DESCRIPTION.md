# W6_validate_and_finalize — Workflow Description

Source: `WORKFLOW_SKETCH_v2.md` (W6, T6.1–T6.7; calls R2, R3); `SPECIFICATION.md` §9, §10, §11.7.

## Purpose

Make the final decision on version N. W6 selects the approval target, checks that it meets the final
validation criteria of §9.1 (re-verifying a refined candidate against both of its predecessors), and either
promotes it to canonical and marks its input papers integrated, or records that it was not approved. W6 is the
only workflow that promotes a new version to canonical or records research as integrated.

Called by W0 (T0.8) when the verdict is not `reject`.

## Inputs

- `summary/research_summary_version<N>.md` and, if it exists, `version<N>b.md`.
- `summary/evaluation_version<N>.md`: the verdict, the recommendations and W5's dispositions.
- The previous approved summary (the baseline), if one exists.
- Primary sources in `papers/`, for re-verifying a refined candidate.
- The `input_set` for N.

## Outputs

- The validation outcome, appended to `evaluation_version<N>.md`.
- If validation passes:
  - `summary/research_summary.md` with content identical to the target;
  - input papers marked `integrated@vN`;
  - `state.versions[N]` set to approved, recording which file (`version<N>` or `version<N>b`) was approved.
- Otherwise:
  - `state.versions[N]` set to not approved;
  - the canonical file unchanged (or absent, on an initial execution);
  - input papers still pending.

## Preconditions

- W4 has completed with a verdict other than `reject`.
- If W4 produced recommendations, W5 has completed and recorded its dispositions.

## Steps

1. **T6.1 select_approval_target** — `version<N>b` if it exists; otherwise `version<N>`.
2. If the target is the refined file:
   - **R3_compare_summaries(version<N>, version<N>b)**.
   - **R3_compare_summaries(previous_approved, version<N>b)**, if a previous approved version exists.
   - **R2_verify_claims_and_citations(version<N>b)** — Check that no new errors were introduced.
3. **T6.2 check_final_validation_criteria** — Check the seven criteria of §9.1:
   - consequential inaccuracies resolved;
   - citations valid and appropriate;
   - prior knowledge preserved or justifiably revised;
   - new contributions represented;
   - uncertainty communicated;
   - internal consistency and coherence;
   - unresolved recommendations documented and not precluding approval.
4. **T6.3 record_validation_outcome_in_report**.
5. If validation passes:
   - **T6.4 promote_target_to_canonical** — History is untouched.
   - **T6.5 mark_input_papers_integrated(N)** — Only now.
   - **T6.6 record_version_approved(N, target)**.

   Otherwise:
   - **T6.7 record_version_not_approved(N)**.

## Completion conditions

- **Successful:** A pass or fail decision is reached, recorded in the report and in `state`, and the canonical
  file and integration statuses are consistent with that decision. Both pass and fail are successful
  executions.
- **Unnecessary:** Not applicable. W6 is not called when the verdict is `reject` or the mode is `noop`.
- **Unsuccessful:** No decision is reached, or promotion fails partway. The canonical file must remain the
  previous approved content, no paper may be marked integrated, and the cycle ends `incomplete`.

## Constraints

- Only a version that satisfies the scientific and quality requirements becomes canonical (§9.2, §11.7).
- An unapproved initial synthesis is never canonical. When a later candidate fails, the previous canonical
  stays (§9.2).
- Research is not recorded as integrated because it was discovered, archived or included in an unapproved
  candidate (§9.2).
- Historical numbered versions and evaluation reports are preserved (§3.2, §9.2).
- Promotion and the integration marks must be consistent with each other. A failure between them must not leave
  them in disagreement (X1).

## Ambiguities and inconsistencies (flagged, not resolved)

- **Validating an unrefined target** (sketch Q3): when no `b` file exists, W6 re-runs neither R2 nor R3. T6.2
  relies on W4's findings, and the sketch does not say whether an independent pass is needed.
- **`refine` verdict without a `b` file.** If W4 says `refine` but W5 implements nothing, the target is
  `version<N>`, which W4 itself judged to need refinement. Whether T6.2 may pass it in that case is undefined.
- **No fallback after a failed `b`.** If `version<N>b` fails validation, the sketch does not consider approving
  `version<N>` instead, even when W4's verdict was `approve`.
- **Status of a version that fails validation.** `state.versions` has no "not approved" status (only
  `rejected` and `incomplete`). It is unclear whether T6.7 records `rejected`, the same status as a W4
  rejection, or whether the two outcomes should be distinguishable.
- **Sufficiency of re-verification** (sketch Q1): R2 and R3 on `b` are not a full five-dimension re-evaluation.
- **Pass thresholds for T6.2** are defined elsewhere (sketch Q13). **Human approval gate at T6.4** (sketch Q11).
