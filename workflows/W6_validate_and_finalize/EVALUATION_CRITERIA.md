# W6_validate_and_finalize — Evaluation Criteria

## Mandatory acceptance criteria

**W6-AC1 The correct target is selected.** If `version<N>b` exists, it is the target. Otherwise `version<N>`
is.

**W6-AC2 A refined target is re-verified.** When the target is `version<N>b`, the report shows the results of
both R3 comparisons (the second only when a previous approved version exists) and of R2 on `version<N>b`.

**W6-AC3 All seven criteria are explicitly assessed.** The validation outcome addresses each §9.1 criterion
individually, with supporting evidence or references, not a single blanket judgment.

**W6-AC4 Seeded regressions fail validation.** A `version<N>b` that resolves W4's issues but introduces a new
unsupported claim, drops a baseline qualification or adds a dangling citation is not approved.

**W6-AC5 Promotion is exact.** On a pass, `research_summary.md` is byte-identical to the target. All numbered
versions and evaluation reports are unchanged, apart from the appended validation outcome.

**W6-AC6 Integration marks are exact and conditional.** On a pass, exactly the papers in N's `input_set` become
`integrated@vN`. On a fail, none change.

**W6-AC7 Failure is safe.** On a fail (or an injected failure during promotion), the previous canonical remains.
On an initial execution, no `research_summary.md` exists. Afterwards, the canonical file and integration
statuses never disagree.

**W6-AC8 The outcome is recorded in both places.** The validation outcome and decision appear in
`evaluation_version<N>.md` and in `state.versions[N]`, including which file was approved.

**W6-AC9 Unresolved recommendations are weighed.** A target with an unimplemented consequential recommendation,
whose disposition says it precludes approval, is not approved.

## Qualitative dimensions

- **Rigour of validation:** checks go beyond confirming that the recommendations were addressed. The whole target
  is examined for regressions.
- **Transparency:** a reader can see why the version was or was not approved without re-running anything.
- **Proportionate effort:** re-verification focuses on what changed between `version<N>`, `version<N>b` and the
  baseline, rather than repeating W4 in full without need.
