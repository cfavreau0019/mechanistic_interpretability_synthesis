# W1_discover_assess_ingest — Architecture

Contract: `WORKFLOW_DESCRIPTION.md`. Shared interfaces: `../common/ARCHITECTURE.md`.
Implementation: `workflow_w1.py`, entry point `discover_assess_ingest(ctx) -> {initial, since, counts}`.

## Control flow

```
initial = no approved version in state                                   # decides W1's "initial" (flagged ambiguity)
T1.1  plan = {sources, queries (config), since = last successful discovery − overlap, seeds if initial}
T1.2  requeued = candidates with status deferred | accepted_provisional
T1.3  for source × query: sources.search → pool       (SourceError → limitation, continue)
      initial: seed works looked up by arXiv id, accepted only if the title matches the expected title
T1.4  sources.expand (references + citations, depth 1) of the corpus papers and seeds, capped
T1.5  limitations: failed queries, truncation, "lab publication pages not searched"
for work in pool:
  T1.6  class = resolve_candidate_identity(...)   ∈ new | known_unchanged | revised_version | duplicate | requeued
        skip known_unchanged | duplicate
        enrich arXiv version metadata if the record came from S2/OpenAlex
        try:
          T1.7  pdf = sources.get_pdf → local .cache copy (reading only)
          T1.8  assessment = screen on abstract (effort low); full-text assessment if pdf and screen ≥ threshold
          T1.9  status = thresholds(score, provisional)
          if accepted*: R5 if revised_version (before archiving) → R4 archive → T1.10 pending if newly in corpus or substantive
        except Source/Reasoner/Workflow/OS error: status = failed (reason recorded)
  T1.11 state.set_candidate_status(...) and state.save()   # every outcome, saved per candidate (X1)
```

## Task decisions

| Task | Approach | Rationale against criteria |
|---|---|---|
| T1.1 | Static, version-controlled query list (config) that is deliberately broader than "mechanistic interpretability", plus arXiv categories. Incremental window from the last successful discovery, minus an overlap. | Reproducible and reviewable (W1-AC1). Adaptivity to the field comes from citation expansion (T1.4), not from model-generated queries. *Alternative rejected for now:* model-proposed queries per run. It adapts faster but is not reproducible. Revisit if recall on a reference set (W1-Q1) is poor. |
| T1.2 | Re-queued candidates get a distinct identity class, `requeued`, which bypasses the skip in T1.6. | **Resolves forum issue I2 at the design level:** as written in the sketch, T1.6 would skip them. Proposed in the forum; the sketch is not changed. |
| T1.3 | arXiv (preprints), Semantic Scholar and OpenAlex (proceedings and journals). Each failure becomes a limitation. | W1-AC2. Lab pages have no API, so a limitation is always recorded instead of implying full coverage. |
| T1.4 | Semantic Scholar references and citations of the most recent corpus papers and seeds, depth 1, capped by config. | Bounded expansion (Q8 left to config). |
| T1.6 | Deterministic. A record matches by arXiv id, then DOI, then normalised title with year ±1. A higher arXiv version or a newly published DOI is a `revised_version`. Records without version data never trigger a revision. | Exactness and idempotence (W1-AC3, X4). A preprint that gets published is treated as a revision, so its publication status is retained (§5.1). |
| T1.7 | Fetch the open-access PDF. Keep it only in the git-ignored `.cache/` for reading. R4 decides on storage. | Reading is permitted; redistribution depends on the licence (X3). |
| T1.8 | **Two stages.** (1) A screen on the abstract for every candidate (`effort: low`). (2) A full-text assessment with the PDF for candidates that pass the screen. A screen rejection is recorded as a *provisional* assessment. | §5.2 requires the full text "when reasonably accessible". Reading every search hit in full is not reasonable at scale, so cheap rejections are labelled provisional, as §5.2 allows. The schema records score, determination, basis, contribution types, specificity, distinction from adjacent fields and uncertainty (W1-AC4). The prompt encodes §5.2, including "relevance ≠ quality" (W1-AC6). |
| T1.9 | Deterministic thresholds from config (placeholder rubric `placeholder-0`). | Consistency across papers (§5.2). The rubric itself is deferred (Q13). |
| T1.10 | Pending when the work is newly in the corpus (this includes deferred → accepted), or when R5 says the revision is substantive. | W1-AC9. |
| failure | Any per-candidate exception → status `failed`, with the reason. | **Fills the sketch gap on `failed` (forum I4).** |
| T1.11 | State is saved after every candidate. | A crash loses at most one candidate; earlier outcomes persist (X1). |

## Dependencies

`Sources` (search, lookup_arxiv, expand, get_pdf), `Reasoner` (`T1.8.screen`, `T1.8.assess`), R4, R5.

## Known limitations

- Deferred candidates are re-assessed on every run until their score changes. The cost grows with the size of
  the deferred set. A re-assessment interval may be needed.
- Upgrading `accepted_provisional` to `accepted` rewrites the relevance record of the archived version. It does
  not make the paper pending again if it was already integrated (open: forum I2 follow-up).
- The placeholder thresholds are not validated.

## Verification

| Criterion | Verified by |
|---|---|
| W1-AC2, AC3, AC7, AC8, AC9 | `tests/test_w1_ingest.py` (source failure → limitation; cross-identifier duplicates; revision → R5 before R4; non-substantive revision not pending; requeue re-assessed; failure → `failed`; idempotent second run) |
| W1-AC4 | `tests/test_w1_ingest.py` (provisional iff no full text) |
| W1-AC10 | Structural only: paper text reaches the model as labelled data under the X2 preamble. Behaviour under injected instructions is **not yet verified live**. |
| W1-AC1, AC5, AC6 | **Not yet verified.** Needs a labelled reference set of relevant and adjacent papers and live runs. |
