# W0_run_synthesis_cycle — Architecture

Implementation: `workflow_w0.py`. Entry point: `python -m workflows.W0_run_synthesis_cycle.workflow_w0 --repo . [--backend claude-code|api]
[--model ID] [--per-query N]`. The default backend is Claude Code (see `../common/ARCHITECTURE.md`, decision 3);
`--per-query` shrinks discovery for small trial runs.
Shared decisions: `../common/ARCHITECTURE.md`.

## Interface

`run(repo, llm, sources, w1_config=None, fetch_pdf=None) -> run record`. All collaborators are injected, so the
same orchestrator runs against Claude (through Claude Code or the API) and live sources, or against `ScriptedLLM` and fakes.

## Tasks

| Task | Approach | Notes |
|---|---|---|
| T0.1 | `State.open_run()` appends a run record and saves it before anything else. | The run record exists even if the process dies. |
| T0.2 | Any version in `draft`, `evaluated` or `refined` owned by another run becomes `incomplete`. | Files are kept. Inputs stay pending because only W6 marks papers integrated. N is never reused (W2). |
| T0.3 | W1 inside its own `try`. Failure is recorded as operation + limitation. | Non-fatal, per sketch. |
| T0.4 | W2 returns a `Baseline` (mode, baseline, input_set, N). | |
| T0.5–T0.9 | Straight-line code mirroring the sketch's conditions exactly: W5 iff recommendations exist (any verdict); W6 iff verdict ≠ reject; otherwise `record_rejection`. | I1 is kept as specified, not "fixed". |
| T0.10 | `close()` is the single exit. An outer `except` records any unhandled failure, marks the current version `incomplete`, and closes with `outcome=incomplete`. | State is saved after every step. |

Outcome values: `noop`, `approved:<file>`, `not_approved:v<N>`, `rejected_at_evaluation:v<N>`, `incomplete`.

## Decisions

- **No retry or resume logic.** Interrupted candidates are abandoned (sketch Q2). That is the simplest behaviour
  consistent with X1.
- **No retry policy after a rejection** (sketch Q5). The next run re-synthesizes the same inputs under a new N.
  This is visible in tests and flagged as unresolved.
- **No concurrency control.** Two simultaneous runs on one repository are unsupported. The spec is silent on
  this.
