# W5_refine_candidate — Workflow Description

Source: `WORKFLOW_SKETCH_v2.md` (W5, T5.1–T5.4); `SPECIFICATION.md` §8, §9.1.

## Purpose

Act on W4's recommendations. Each recommendation is triaged against the scientific evidence. The justified
ones are implemented in a separate refined candidate, `version<N>b`, and every disposition is recorded. W5 is
the only stage permitted to make substantial structural changes (§8.1). It must not implement recommendations
uncritically.

Called by W0 (T0.7) whenever W4's recommendations are non-empty.

## Inputs

- `summary/research_summary_version<N>.md` (the base for refinement).
- `summary/evaluation_version<N>.md`: the recommendations and the verdict.
- Primary sources (`papers/`) and, in incremental mode, the previous approved summary, for triage against
  evidence.

## Outputs

- `summary/research_summary_version<N>b.md`, only if at least one recommendation is implemented.
- A disposition for every recommendation (`implement | reject | defer | infeasible`), with its rationale and its
  implications for approval, appended to `evaluation_version<N>.md`.
- `state.versions[N]` updated to refined when a `b` file is produced.

## Preconditions

- The evaluation report for N exists with at least one recommendation.
- `version<N>` is complete and unchanged since evaluation.

## Steps

1. **T5.1 triage_against_evidence** (for each recommendation) → `implement | reject | defer | infeasible`, with
   a rationale.
2. If any recommendation is to be implemented:
   - **T5.2 apply_recommendations_to_candidate** — Start from `version<N>`. Substantial restructuring is allowed
     when the evaluation justifies it.
   - **T5.3 write_refined_candidate** → `research_summary_version<N>b.md`. `version<N>` is kept unchanged.
3. **T5.4 record_recommendation_dispositions** — Always, including when nothing is implemented.

## Completion conditions

- **Successful:** Every recommendation has a recorded disposition. `version<N>b` exists if and only if at least
  one recommendation was implemented.
- **Unnecessary:** No recommendations, so W5 is not called. If all recommendations are rejected, deferred or
  infeasible, no `b` file is created, and this is a valid outcome.
- **Unsuccessful:** The refinement cannot be completed. No partial `b` file may be taken as the refined
  candidate, `version<N>` stays intact, and the cycle ends `incomplete`.

## Constraints

- Recommendations that conflict with the evidence are not implemented. A rejected or deferred recommendation
  carries its rationale and its implications for approval (§8.1).
- Refinement must not introduce new inaccuracies, unsupported claims or loss of established knowledge. W6
  checks this (§9.1).
- The same scientific integrity rules as W3 apply: citation traceability, epistemic precision, no fabrication (§2.2).
- `version<N>` and earlier history are preserved. Only one `b` file per N (§3.2, §8.2).

## Ambiguities and inconsistencies (flagged, not resolved)

- **Running after `reject`.** W0 calls W5 even when the verdict is `reject`, but then skips W6. A `b` file
  produced in that case is never validated. Whether W5 should run, or should only record dispositions, is
  unclear.
- **Changes not recommended.** §8.1 lists "improvements to clarity, terminology, and coherence". Whether W5 may
  make changes that W4 did not recommend is not stated. Such changes would carry no recorded rationale.
- **Tracking deferred recommendations.** `state` has no place for deferred recommendations. How a deferral is
  carried into a future cycle is unspecified.
- **Single refinement pass** (sketch Q1): there is no `b2` or `c`. If refinement partly fails, the only paths
  are approval or non-approval of N.
