# W4_evaluate_candidate — Architecture

Contract: `WORKFLOW_DESCRIPTION.md`. Shared interfaces: `../common/ARCHITECTURE.md`.
Implementation: `workflow_w4.py`, entry point `evaluate_candidate(ctx, baseline: Baseline) -> result` (verdict, recommendations, …).

## Control flow

```
T4.1  inputs: candidate N, previous approved file, input papers' PDFs (primary), W3 structural-limitation log only
R3    incremental: compare_summaries(previous_approved, candidate)
T4.2  per input paper: one call with the paper's PDF + the summary passages citing it → represented? missing? misrepresented?
R2    verify_claims_and_citations(candidate)            # resolution (code) + support per source (PDF) + uncited claims
T4.3  A  call: primary PDFs + candidate
T4.4  B  call: candidate + R3 + findings
T4.5  C  call: previous + candidate + R3 + primary PDFs → per-change {original, revised, evidence, justified}
T4.6  D  call: candidate + structural limitations + R3
T4.7  E + T4.8 consolidation + T4.9 proposed verdict: one call over A–D + findings
T4.8  (code) each hard verification failure becomes an explicit consequential recommendation R-V*
T4.9  (code guard) approve with consequential findings → refine; refine with no recommendations → WorkflowError
T4.10 evaluation_version<N>.md (fixed section layout) + state/evaluations/version<N>.json; status evaluated
```

## Decisions

| Decision | Rationale against criteria |
|---|---|
| **Independence by construction.** A separate reviewer system prompt. W3's synthesis notes are *not* given to the dimension calls, except the structural-limitation log that T4.6 is required to use. Evidence comes from PDFs and the previous approved summary. | §7.1 and W4-AC9. This settles sketch Q6 at the design level: W3 artifacts are never passed as evidence. *Alternative:* a different model family for review. Stronger independence, but no second provider is configured. The `Reasoner` interface allows it later. |
| One call per dimension (A–D), then one consolidation call. | Each dimension gets the inputs it needs and a focused instruction (W4-AC2: dimensions with real content). Consolidation sees all the issues at once, to de-duplicate and prioritise them (W4-AC7). |
| **Verification failures become recommendations deterministically.** | Seeded defects found by R2 or coverage cannot be dropped by the consolidating model (W4-AC4). |
| **Deterministic verdict guard.** | W4-AC8: an `approve` with unresolved consequential findings is impossible. `refine` without recommendations is rejected (forum I7), and W0 records the cycle as incomplete. |
| Primary PDFs capped per call (`evaluation.max_pdfs_per_call`). Further papers enter as abstracts, and the basis is listed in the report. | Request-size limits. Coverage (T4.2) and support checks (R2) remain per paper, against full text, so every paper is checked against its primary source somewhere. |
| Coverage is checked against the citing passages only. **An input paper the candidate never cites is marked not represented in code, without a model call** (deterministic floor). | Each coverage call stays small. Because "represented" means cited, the uncited case needs no judgment, and the floor cannot be lost to a model that says "represented" (W4-AC4, D5). The hard failure becomes an `R-V*` recommendation like any other. |
| Report layout is fixed (shared architecture). A JSON twin is the interface to W5 and W6. | Downstream workflows never parse Markdown. The appendable layout resolves the W4 report-layout ambiguity. |

## Limitations

- The boundary between "approve with minor recommendations" and "refine" is left to the reviewer's judgment,
  plus the guard. Real thresholds are deferred (Q13).
- `version<N>b` is not evaluated in five dimensions (Q1). W6 re-verifies it instead.

## Verification

| Criterion | Verified by |
|---|---|
| W4-AC1, AC2 (structure), AC3, AC7 (shape), AC8 | `tests/test_w3_to_w6.py` (report sections and identification; diff present only in incremental mode; guard approve→refine; refine without recommendations raises; R2 failures become R-V recommendations) |
| W4-AC9 | `tests/test_w3_to_w6.py` (synthesis notes other than the limitation log never reach the model) |
| W4-AC4 floor | D4 (dangling citation) via R2 in code; D5 (uncited input paper) in code: `tests/test_eval_fixes.py` `W4OmittedPaperFloor` (flagged even when the coverage model says "represented"). External harness "EO-K4-01 W4-AC4-floor D5" passes. |
| W4-AC4 beyond the floor, AC5, AC6 and the quality dimensions | Seeded-defect detection by a live model is **not yet verified**. |
