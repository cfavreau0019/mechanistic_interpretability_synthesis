# W5_refine_candidate — Architecture

Contract: `WORKFLOW_DESCRIPTION.md`. Shared interfaces: `../common/ARCHITECTURE.md`.
Implementation: `workflow_w5.py`, entry point `refine_candidate(ctx, baseline: Baseline) -> {dispositions, refined_file}`.

## Control flow

```
read state/evaluations/version<N>.json (recommendations) and research_summary_version<N>.md
primary = PDFs of the input papers + papers cited in the recommendations (capped, as in W4)
T5.1 one triage call → disposition per recommendation ∈ implement | reject | defer | infeasible, rationale, precludes_approval
     (code) every recommendation gets exactly one disposition; a missing one → infeasible
if any implement:
  T5.2 one revision call over the whole document: implement exactly these recommendations, leave the rest intact
       (code) any implement-marked recommendation not reported as applied → infeasible (rationale recorded)
  T5.3 if anything was applied: write research_summary_version<N>b.md; version<N> is never written
T5.4 always: dispositions → JSON + appended "## Refinement dispositions (W5)" section; status refined if b exists
```

## Decisions

| Decision | Rationale against criteria |
|---|---|
| Triage and editing are separate calls. | Triage judges recommendations against evidence (W5-AC4) before any text is changed. The editing call then receives only accepted work. |
| **Edits are made over the whole document** (not per section as in W3). | Refinement explicitly permits substantial restructuring (§8.1). Structure changes span sections, so whole-document context is necessary. The prompt and W6's diff (R3 against `version<N>`) constrain collateral change (W5-AC3). |
| Code reconciles "selected" with "applied". | A disposition must never claim `implement` for something not done (W5-AC2). |
| `precludes_approval` is recorded per unimplemented recommendation. | §8.1 requires the implications for approval. W6 enforces them (W6-AC9). |
| Only recommended changes are made. | Settles the "changes not recommended" ambiguity conservatively: every change has a recorded rationale (W5-AC3). |
| On a `reject` verdict, W5 still runs when there are recommendations, **as the sketch states**. | The sketch is followed literally pending forum issue I1. The resulting `b` file is kept as history and never validated. W0 records this. |

## Limitations

- Whole-document revision is bounded by the model's output limit (128K tokens, streamed). A summary larger than
  that would need per-section application for the non-structural recommendations.
- Deferred recommendations are recorded in the report but not carried into later cycles. `state` has no queue
  for them (W5 flagged ambiguity).

## Verification

| Criterion | Verified by |
|---|---|
| W5-AC1, AC2, AC5, AC7 | `tests/test_w3_to_w6.py` (one disposition each; not applied → infeasible; `b` only when applied; `version<N>` byte-identical; section appended) |
| W5-AC3, AC6 | Checked downstream by W6 (R3 against `version<N>` and the baseline; R2 on `b`): `tests/test_w3_to_w6.py` |
| W5-AC4 | Prompt only. **Not yet verified live** (seeded contradicting recommendation). |
