# System-level implementation evaluation

Evaluated 2026-12-11: `python -m unittest discover -s tests -t .` → 34 tests pass, covering 12 end-to-end
cycle scenarios and 22 unit tests. Live checks covered the arXiv client (working, date-filtered) and the
Semantic Scholar client (HTTP 429 without an API key). **No live LLM run has been made.**

## §11 acceptance criteria

| # | Spec criterion | Status | Evidence / gap |
|---|---|---|---|
| 1 | Literature discovered, assessed, archived without duplicates | Mechanism verified; quality not verified | W1, R4, R5 tests; idempotent rerun. Relevance accuracy needs a labelled live evaluation. |
| 2 | Initial summary from the complete accepted corpus | Mechanism verified | `test_initial_cycle_approves_and_integrates` (mode initial, all accepted papers as input). |
| 3 | Subsequent contributions integrated, preserving prior knowledge and organisation | Mechanism verified | `test_incremental_refine...` (baseline lines survive, new paper only). Preservation within edited sections needs live review. |
| 4 | Each candidate evaluated against literature and previous summary, with explicit differences | Verified (structure) | Report contains comparison (R3), coverage, R2 verification. |
| 5 | Report addresses the five dimensions | Verified (structure) | Headings A–E always present; substance needs live review. |
| 6 | Justified recommendations → separate refined version, original kept | Verified | `version2` and `version2b` coexist; dispositions recorded. |
| 7 | Only qualifying summaries become canonical | Verified | Validation failure, evaluation rejection and initial rejection all leave the canonical untouched or absent. Gates blocked a real defect. |
| 8 | Corpus, history, reports and provenance coherent across runs, including no-op and incomplete runs | Verified | noop, injected-failure, interrupted-run, canonical-restore and revision tests; every state change has a run-record event. |

## Cross-workflow consistency checks performed

- **Interfaces line up.** W2's `Baseline` feeds W3. W3 records `input_papers` and `baseline` in
  `state.versions[N]`. W4 reads them and writes `recommendations` and `verdict`. W5 writes `dispositions`. W6
  reads all of these. Exercised in every cycle test.
- **One owner per status change.** `integration_status` is set only by W1 (pending) and W6 (integrated).
  Version statuses: draft (W3), evaluated (W4), refined (W5), approved or rejected (W6, T0.9), incomplete (W0).
- **The evaluation report is built by three workflows** (W4, then W5, then W6/T0.9), each under its own
  heading.

## Recommended next evaluation steps (require user approval: live API cost)

1. A small live cycle: `W1.Config(per_query=3, influential_per_query=3, expand_papers=0)`, with credentials
   (`ant auth login` or `ANTHROPIC_API_KEY`) and `S2_API_KEY`. Inspect the summary and report by hand.
2. Seeded-defect evaluation of W4 and R2 (W4-AC4): one candidate with six planted defects, 3 runs.
3. Labelled relevance set for W1-AC5 (about 40 papers).
4. Review costs from `ClaudeLLM.calls` (per-task usage) before scaling the corpus.
