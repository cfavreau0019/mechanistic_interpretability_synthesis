# W0_run_synthesis_cycle — Evaluation Criteria

Criteria assess a proposed solution's behaviour, observed through the repository, `state` and the run record.
They do not assess the scientific quality of artifacts produced by W1–W6; those have their own criteria.

## Mandatory acceptance criteria

**W0-AC1 Branching is correct.** For each scenario below, the sequence of called workflows matches the sketch:

| Scenario | Expected calls after W1, W2 |
|---|---|
| `mode = noop` | none |
| `approve`, no recommendations | W3, W4, W6 |
| `approve` or `refine`, recommendations | W3, W4, W5, W6 |
| `reject`, no recommendations | W3, W4, T0.9 |
| `reject`, recommendations | W3, W4, W5, T0.9 (see flagged ambiguity) |

**W0-AC2 W1 failure is non-fatal.** When W1 fails (for example, all sources unreachable), the run records the
failure and still calls W2. Papers that were pending before the run are synthesized as usual.

**W0-AC3 Single, closed exit.** When a failure is injected into any called workflow, the run still ends with a
closed run record whose outcome is `incomplete`. Afterwards, `summary/research_summary.md` is unchanged, no
earlier numbered version or evaluation file is modified or deleted, and no paper is marked `integrated`.

**W0-AC4 Interrupted cycles are reconciled.** Given a state that shows a version left in progress by an earlier
run, the next run marks it `incomplete`, keeps its files, does not reuse its N, and includes its input papers in
the new input set.

**W0-AC5 Idempotent on unchanged inputs.** Two consecutive runs with an approved baseline and no new or revised
literature: the second run takes the `noop` path, creates no paper directory and no summary or evaluation file,
and adds exactly one run record.

**W0-AC6 Canonical and integration status are protected.** Across all scenarios, `research_summary.md` changes
only via W6 promotion or W2 restoration, and papers become `integrated` only via W6. A rejected initial
candidate leaves no `research_summary.md`. A rejected later candidate leaves the previous canonical in place.

**W0-AC7 Rejection is recorded.** On `reject`, `state.versions` marks N as rejected,
`evaluation_version<N>.md` records the rejection outcome, and the input papers remain pending.

**W0-AC8 Run record is sufficient.** From the run record alone, a reader can determine the mode, which workflows
ran and how each ended, the discovery limitations, the version number (if any) and the final outcome.

## Qualitative dimensions

- **Transparency:** how readily a maintainer can reconstruct the history of the synthesis from run records
  without opening the artifacts.
- **Thin orchestration:** how little scientific or domain logic lives in W0 rather than in W1–W6. A solution
  that duplicates subordinate decisions in W0 is weaker.
- **Graceful degradation:** how much useful progress (for example, partial W1 results) survives a failure
  without compromising X1.
- **Restart cost:** how much work a run after an interruption must repeat.
