# W6_validate_and_finalize — Architecture

Contract: `WORKFLOW_DESCRIPTION.md`. Shared interfaces: `../common/ARCHITECTURE.md`.
Implementation: `workflow_w6.py`, entry point `validate_and_finalize(ctx, baseline: Baseline) -> outcome`.

## Control flow

```
T6.1 target = version<N>b if W5 recorded and wrote it, else version<N>
if target is refined:
  R3(version<N>, b); R3(previous approved, b) when one exists
  R2(b, skip = sentences W4 already verified as supported and still present unchanged)   # only re-check what changed
else:
  reuse W4's R2 report (same file; sketch Q3 left as written)
T6.2 one validation call: seven §9.1 criteria judged separately from the evidence bundle
     (code guards) C2 fails on any unresolved citation or unsupported claim; C7 fails on an unimplemented
     recommendation marked precludes_approval; C1 fails if W4 said refine but no b exists (forum I6)
     pass = all seven satisfied
T6.3 append "## Final validation (W6)" + JSON (per-criterion result, evidence, guard failures, re-verification)
pass: T6.5 + T6.6 written to state and saved → then T6.4 atomic write of research_summary.md
fail: T6.7 status rejected, rejected_at = validation; canonical untouched; inputs stay pending
```

## Decisions

| Decision | Rationale against criteria |
|---|---|
| **Two-phase promotion: state first, then file.** | The sketch orders T6.4 before T6.5 and T6.6. The *effect* is preserved (all three happen only on a pass), but recording approval first means a crash between the steps is repaired by W2 (T2.3 restores the file from the approved state). Canonical and integration status never disagree permanently (W6-AC7). The ordering change is an implementation detail, not a change to the workflow. |
| Model judgment plus deterministic guards per criterion. | The criteria need reading (C3–C6), but the clear-cut failures (C2, C7, refine-without-b) must not depend on the model (W6-AC4, AC9). |
| R2 on `b` skips sentences already verified in `version<N>`. | Proportionate effort (W6-Q3). Every changed or new sentence is still checked against its source. |
| `refine` verdict with no `b` → C1 fails. | Settles forum issue I6a conservatively: W6 does not approve the version W4 judged to need refinement. |
| No fallback to `version<N>` when `b` fails. | The sketch has none (I6b). The cycle ends not approved, and its inputs stay pending for the next cycle. |
| Not approved = status `rejected` with `rejected_at: "validation"`. | Keeps the sketch's status vocabulary while keeping validation failures distinguishable from W4 rejections (forum I4). |
| Integration marks apply only to the paper version that was synthesized. | If W1 archived a newer version during the cycle, that paper stays pending for it. |

## Verification

| Criterion | Verified by |
|---|---|
| W6-AC1, AC2, AC3, AC5, AC6, AC7, AC8, AC9 | `tests/test_w3_to_w6.py` (target selection, both R3 calls, seven criteria present, byte-identical promotion, exact integration marks, failure leaves canonical and statuses unchanged, guard on precluding recommendations, crash between state and file recovered by W2) |
| W6-AC4 | Guard path tested with a seeded unresolved citation in `b`. Detection of subtler regressions depends on the live model (**not yet verified**). |
