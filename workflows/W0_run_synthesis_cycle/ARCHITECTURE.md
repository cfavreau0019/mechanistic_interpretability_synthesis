# W0_run_synthesis_cycle — Architecture

Contract: `WORKFLOW_DESCRIPTION.md`. Shared interfaces: `../common/ARCHITECTURE.md`.
Implementation: `workflow_w0.py`, entry point `run_synthesis_cycle(ctx, workflows=None) -> run record`.
CLI: `python -m workflows.W0_run_synthesis_cycle.workflow_w0 --repo <path>` (exit code 1 when the run is `incomplete`).

## Control flow

The sketch's pseudocode is implemented line for line:

```
with RunLock(state/.lock):                       # refuses concurrent runs
  T0.1  run = state.open_run(); save
  try:
    T0.2  versions in {draft, evaluated, refined} → incomplete (files kept; inputs remain pending)
    T0.3  try W1 except → log failed + limitation           # non-fatal
    T0.4  base = W2 → run.mode, run.version
    if base.mode != noop:
      T0.5 W3 · T0.6 W4 → verdict, recommendations
      T0.7 if recommendations: W5                            # any verdict, as the sketch states
      T0.8 if verdict != reject: W6 → approved | not_approved
      T0.9 else: record rejection (report + state)
  except Exception → outcome incomplete (traceback summary in the run record)
  finally T0.10 close run (single exit), save
```

## Decisions

| Decision | Rationale against criteria |
|---|---|
| **W0 contains no domain logic.** It branches only on `mode`, `verdict` and whether recommendations exist. Subordinate workflows are injected through `Workflows`. | Thin orchestration (W0-Q). The branching table (W0-AC1) is testable without any model or network. |
| State saved after every step. | Interruption at any point leaves state consistent with the files on disk. T0.2 of the next run reconciles (W0-AC3, AC4). |
| Run outcomes: `noop`, `approved`, `not_approved`, `rejected`, `incomplete`. | Distinguishes a successful *execution* from the *scientific* outcome (WORKFLOW_DESCRIPTION completion conditions). This settles the run-outcome vocabulary flagged as undefined. |
| Lock file. | Concurrency is not addressed in the sketch. Refusing a second run is the minimal safe behaviour. A stale lock left by a crash must be removed by hand; the error message says so. |
| **Rejected candidates with recommendations still go through W5** (sketch T0.7, forum I1). The rejection record notes any unvalidated `b`. | The sketch is not modified silently. The anomaly is made visible in the artifact instead. |
| No automatic block on retrying rejected cycles (Q5). | Inputs stay pending, so the next run retries with a new N. Each attempt is fully recorded. Blocking would need a policy that is not specified. |

## Interfaces used

`W1(ctx) -> {counts}`, `W2(ctx) -> Baseline`, `W3(ctx, base)`, `W4(ctx, base) -> {verdict, recommendations, verdict_rationale}`,
`W5(ctx, base) -> {refined_file}`, `W6(ctx, base) -> {passed, target}`.

## Verification

| Criterion | Verified by |
|---|---|
| W0-AC1 … AC8 | `tests/test_w0_cycle.py` (all five branch scenarios; W1 failure non-fatal; injected failure in W3/W4/W6 → incomplete with canonical and statuses unchanged; reconciliation; idempotent noop; rejection record; run-record contents) and `tests/test_end_to_end.py` (a full initial cycle, then a noop cycle, through the real workflows with fakes) |
