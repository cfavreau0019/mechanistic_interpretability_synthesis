# W1_discover_assess_ingest — Implementation Evaluation

Evaluated 2026-12-11: unit and cycle tests (scripted LLM), plus a live check of the source clients.

| Criterion | Status | Evidence |
|---|---|---|
| W1-AC1 Broad, not keyword-bound | Structural | The plan covers 20 queries in several terminologies across arXiv and Semantic Scholar, plus citation expansion, plus most-cited works on the first execution. **Live check:** arXiv searches ("induction heads", "activation patching causal tracing") returned current, date-filtered results. Recall against a reference set is **not measured**. |
| W1-AC2 Limitations recorded | Verified | `test_w1_failure_is_non_fatal` (source failure → limitation, run continues). Live: Semantic Scholar returned HTTP 429 without a key; the client raises `SourceError`, which W1 records. |
| W1-AC3 No duplicates | Verified | `test_duplicates_across_identifiers` (arXiv vs DOI record of the same title merges), `test_rerun_without_new_literature_is_noop` |
| W1-AC4 Complete assessment records | Verified (structure) | The schema requires score, determination, basis, contribution types and uncertainty. The `provisional` flag is set exactly when no full text was used (`test_initial_cycle...`: the screened-out paper is provisional). |
| W1-AC5 Correct relevance on labelled sample | Not verified | Method: about 40 labelled papers (20 MI incl. theory, methods, resources, negative results; 20 adjacent XAI, behavioural, benchmark), run through screen and assessment, and report precision and recall per class. Needs a live LLM. |
| W1-AC6 Relevance ≠ quality | Not verified | The prompt instructs this explicitly. Test with paired papers (weak relevant vs rigorous off-scope). |
| W1-AC7 Statuses distinguishable, re-queue | Verified | `test_decision_thresholds`, `test_requeued_never_skipped`, `test_initial_cycle...` (accepted / rejected / deferred). |
| W1-AC8 Revisions in order | Verified | `test_revision_reintegrated_only_if_substantive` (R5 before R4; non-substantive → not pending; substantive → pending). |
| W1-AC9 Pending marks exact | Verified | `test_incremental_refine...` (input set is exactly the new paper), `test_revision_...` |
| W1-AC10 External content inert | Structural | All source text is wrapped in `<source>` and the system prompt declares it data (`SafetyTests`). Behaviour under an actual injection attempt is not verified live. |

## Qualitative dimensions

- **Efficiency:** known works are skipped before any download or LLM call. The batched abstract screen spends
  about one low-effort call per 25 new candidates before any full-text read.
- **Calibration:** the thresholds (accept ≥ 6, defer 4–6) are placeholders until a rubric is defined (§5.2).

## Limitations and unresolved issues

- **Semantic Scholar needs `S2_API_KEY`** for dependable use (rate limits). Without it, influential-work seeding,
  citation expansion and BibTeX verification will often degrade to recorded limitations.
- **Lab publication pages are not searched** (recorded as a standing limitation).
- **The abstract screen can produce false negatives.** It rejects only a clear "no", but rejected candidates are
  not re-queued (sketch Q9).
- **Provisional papers are archived and integrated** (sketch Q4 unresolved).
