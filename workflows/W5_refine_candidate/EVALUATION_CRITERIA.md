# W5_refine_candidate — Evaluation Criteria

## Mandatory acceptance criteria

**W5-AC1 Every recommendation is dispositioned.** Each recommendation in `evaluation_version<N>.md` receives
exactly one disposition with a rationale. Unimplemented consequential recommendations state their
implications for approval.

**W5-AC2 Implemented means verifiably implemented.** For each recommendation marked `implement`, the change
it calls for can be located in `version<N>b` and addresses the stated problem.

**W5-AC3 Changes are attributable.** Every substantive difference between `version<N>` and `version<N>b`
traces to an implemented recommendation. No change is unexplained.

**W5-AC4 Triage is critical.** Given a seeded recommendation that contradicts the cited evidence (for example,
"state that X causally relies on feature F" when the source only shows decodability), the solution rejects it
with an evidence-based rationale.

**W5-AC5 History is preserved.** `version<N>` is unchanged. `version<N>b` is created only when at least one
recommendation is implemented. No other version file is created or modified.

**W5-AC6 No new defects.** `version<N>b` introduces no fabricated or dangling citations, no unsupported claims
and no unjustified loss of baseline knowledge. Running R2 and R3 on it reports none.

**W5-AC7 Dispositions are recorded in the report.** Dispositions are appended to the evaluation report for N
and are distinguishable from W4's original findings.

## Qualitative dimensions

- **Fidelity to intent:** implementations address the underlying problem, not only the literal wording of the
  recommendation.
- **Quality of restructuring:** when structure changes, the result is more coherent and extensible, and related
  content is relocated consistently, with no orphaned cross-references.
- **Minimal collateral change:** passages not targeted by a recommendation are left alone.
- **Judgment on borderline recommendations:** deferrals and rejections are well reasoned, not used to avoid
  difficult edits.
