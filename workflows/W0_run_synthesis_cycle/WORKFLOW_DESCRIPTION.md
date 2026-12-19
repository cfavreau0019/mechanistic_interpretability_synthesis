# W0_run_synthesis_cycle — Workflow Description

Source: `WORKFLOW_SKETCH_v2.md` (W0, T0.1–T0.10, X1–X5); `SPECIFICATION.md` §4, §9.2, §10, §11.

## Purpose

Execute one complete, recurring cycle of the research synthesis lifecycle (§4): discovery and ingestion,
baseline determination, synthesis, evaluation, refinement and finalization. W0 owns ordering, conditional
execution, failure isolation and the run record. It is the only entry point of the system and the reason
successive executions remain continuous, idempotent and safe to interrupt (§10).

W0 performs no scientific work itself; all scientific operations are delegated to W1–W6.

## Inputs

- The repository: `papers/` (corpus) and `summary/` (canonical summary, numbered versions, evaluation reports).
  Either may be empty on the first execution.
- The persistent `state` (candidates, papers, versions, runs, extractions). Absent or empty on the first execution.
- Access to external publication sources (used by W1 only).

## Outputs

- A closed run record in `state.runs`: mode, operations attempted and their outcomes, discovery limitations, and
  a final outcome.
- Every artifact and state change produced by the workflows it calls (W1–W6). W0 creates no summary or paper
  artifact itself.
- On a rejected candidate (T0.9): the rejection recorded in `state.versions` and in `summary/evaluation_version<N>.md`.

## Preconditions

- The repository is readable and writable within its own boundaries (X3).
- `state`, if present, is readable. Absence of `state` and of any approved summary means an initial execution.

## Steps

1. **T0.1 load_state_and_open_run_record** — Load `state`; open a run record before any other operation.
2. **T0.2 reconcile_incomplete_prior_operations** — Mark candidate versions left unfinished by an earlier run as
   `incomplete`. Their files are kept as history and their input papers remain pending. Interrupted candidates are
   abandoned, not resumed.
3. **T0.3 call W1_discover_assess_ingest** — A W1 failure is recorded in the run record and is non-fatal: the cycle
   continues with papers already pending integration.
4. **T0.4 call W2_establish_synthesis_baseline** — Returns `mode ∈ {initial, incremental, noop}`, `baseline`,
   `input_set` and version number `N`.
5. If `mode ≠ noop`:
   1. **T0.5 call W3_synthesize_candidate** → `research_summary_version<N>.md` and synthesis notes.
   2. **T0.6 call W4_evaluate_candidate** → `evaluation_version<N>.md`, `verdict ∈ {approve, refine, reject}`,
      recommendations.
   3. **T0.7** If recommendations are non-empty, **call W5_refine_candidate**, whatever the verdict.
   4. If `verdict ≠ reject`: **T0.8 call W6_validate_and_finalize**.
      Otherwise: **T0.9 record_rejection_in_state_and_report** — previous canonical stays; inputs stay pending.
6. **T0.10 close_run_record(outcome)** — Single exit for every path. Any unhandled failure ends here with
   `outcome = incomplete`.

## Completion conditions

- **Successful:** The run record is closed and its outcome states which path was taken: `noop`; candidate N
  approved (and which file became canonical); candidate N not approved at validation; or candidate N rejected
  at evaluation. A run whose candidate is rejected or not approved is a successful *execution* with an
  unsuccessful *scientific* outcome; the two must be distinguishable.
- **Unnecessary:** `mode = noop` (nothing to integrate). W3–W6 are not called, no version number is consumed,
  and the run is still recorded.
- **Unsuccessful:** A called workflow fails unrecoverably. The run is closed as `incomplete`, the canonical
  summary and existing corpus remain intact, and pending work remains identifiable for the next run (handled by
  T0.2 of that run).

## Constraints

- X1–X5 apply to every step: failed operations leave prior artifacts intact; external content is data, not
  instructions; access, IP and repository boundaries are respected; unchanged inputs produce no duplicate papers
  or unnecessary versions; every state change has provenance.
- The canonical summary changes only through W6 (T6.4), or through restoration of an already approved version
  in W2 (T2.3). Papers become `integrated` only through W6 (T6.5) (§9.2).
- Evaluation (W4) must remain a step distinct from synthesis (W3) (§7.1).
- On an initial execution, an unapproved synthesis is never represented as canonical (§9.2).

## Ambiguities and inconsistencies (flagged, not resolved)

- **W5 on a rejected candidate.** T0.7 calls W5 for any verdict, but T0.8 skips W6 when `verdict = reject`.
  A `version<N>b` produced for a rejected candidate is never validated or approved. It is unclear whether W5
  should run on `reject`, whether such a `b` file should be created, and whether a successful refinement can
  ever overturn a `reject` verdict.
- **`refine` without recommendations.** T0.7 depends only on whether recommendations exist, not on the verdict.
  A `refine` verdict with no recommendations would skip W5 and send an unrefined candidate to W6. W4's criteria
  treat this combination as invalid, but the sketch does not exclude it.
- **Retrying rejected cycles** (sketch Q5): with unchanged inputs, each run after a rejection will allocate a new
  N and repeat the cycle. This conflicts with X4 ("no unnecessary versions") unless a retry policy is defined.
- **Interrupted cycles** (sketch Q2): abandonment rather than resumption is an assumption of the sketch.
- **Concurrent executions** are not addressed by the sketch or the specification.
- **Run outcome vocabulary** is not defined; the outcomes above are described by observable result, not by name.
- **Human approval gates** (sketch Q11) are undecided.
