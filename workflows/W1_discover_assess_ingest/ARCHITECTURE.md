# W1_discover_assess_ingest — Architecture

Contract: `WORKFLOW_DESCRIPTION.md`. Shared interfaces: `../common/ARCHITECTURE.md`.
Implementation: `workflow_w1.py`, entry point `discover_assess_ingest(ctx) -> {initial, since, counts}`.

## Control flow

```
initial = no approved version in state                                   # decides W1's "initial" (flagged ambiguity)
T1.1  plan = {sources, queries (config), since = last successful discovery − overlap, seeds if initial}
T1.2  requeued = candidates with status deferred | accepted_provisional | failed | none (interrupted)
T1.3  for source × query: sources.search → pool       (SourceError → limitation, continue)
      initial: seed works looked up by arXiv id, accepted only if the title matches the expected title
T1.4  sources.expand (references + citations, depth 1) of the corpus papers and seeds, capped
T1.5  limitations: failed queries, truncation, "lab publication pages not searched"
      order pool: re-queued, then records with an arXiv id, then the rest   # preprint claims the identity first
for work in pool:
  try:                                              # everything per candidate, identity included
    T1.6  class, pid = resolve_candidate_identity(...)   ∈ new | known_unchanged | revised_version | duplicate | requeued
          known_unchanged | duplicate: merge the record's extra identifiers (DOI, S2 id) into the candidate and,
                                       if archived, into metadata.json (R4.record_identifiers); no other change
          enrich arXiv version metadata if the record came from S2/OpenAlex
          T1.7  pdf = sources.get_pdf → local .cache copy (reading only)
          T1.8  assessment = screen on abstract (effort low); full-text assessment if pdf and screen ≥ threshold
                same content as the current assessment (ignoring assessed_at) → keep the current one, write nothing
                different → current moves to assessment_history (state) and relevance/history/ (archive)
          T1.9  status = thresholds(score, provisional)
          if accepted*: R5 if revised_version (before archiving) → R4 archive(paper_id=pid) → T1.10 pending if
                newly in corpus or substantive
  except any Exception: status = failed, reason recorded; no pid (no identifier at all) → limitation instead
  T1.11 state.set_candidate_status(...) and state.save()   # every outcome, saved per candidate (X1)
```

## Task decisions

| Task | Approach | Rationale against criteria |
|---|---|---|
| T1.1 | Static, version-controlled query list (config) that is deliberately broader than "mechanistic interpretability", plus arXiv categories. Incremental window from the last successful discovery, minus an overlap. | Reproducible and reviewable (W1-AC1). Adaptivity to the field comes from citation expansion (T1.4), not from model-generated queries. *Alternative rejected for now:* model-proposed queries per run. It adapts faster but is not reproducible. Revisit if recall on a reference set (W1-Q1) is poor. |
| T1.2 | Re-queued candidates (`deferred`, `accepted_provisional`, `failed`, or no status because processing was interrupted) get a distinct identity class, `requeued`, which bypasses the skip in T1.6. | **Resolves forum issue I2 at the design level:** as written in the sketch, T1.6 would skip them. `failed` was missing from the code until the 2026-12-19 evaluation found it. |
| T1.3 | arXiv (preprints), Semantic Scholar and OpenAlex (proceedings and journals). Each failure becomes a limitation. | W1-AC2. Lab pages have no API, so a limitation is always recorded instead of implying full coverage. |
| T1.4 | Semantic Scholar references and citations of the most recent corpus papers and seeds, depth 1, capped by config. | Bounded expansion (Q8 left to config). |
| T1.6 | Deterministic. A record matches by arXiv id, then DOI, then normalised title with year ±1. A higher arXiv version, a newly published DOI, or a published record whose version was never ingested is a `revised_version`. **W1's `pid` is the identity: R4 receives it (`paper_id=`) and never re-derives it.** Same-run duplicates and unchanged records contribute their extra identifiers to the existing work. Records with an arXiv id are processed first in a run. | Exactness and idempotence (W1-AC3, X4): one work, one directory holding every identifier. A preprint that gets published is treated as a revision, so its publication status is retained (§5.1). |
| T1.7 | Fetch the open-access PDF. Keep it only in the git-ignored `.cache/` for reading. R4 decides on storage. | Reading is permitted; redistribution depends on the licence (X3). |
| T1.8 | **Two stages.** (1) A screen on the abstract for every candidate (`effort: low`). (2) A full-text assessment with the PDF for candidates that pass the screen. A screen rejection is recorded as a *provisional* assessment. | §5.2 requires the full text "when reasonably accessible". Reading every search hit in full is not reasonable at scale, so cheap rejections are labelled provisional, as §5.2 allows. The schema records score, determination, basis, contribution types, specificity, distinction from adjacent fields and uncertainty (W1-AC4). The prompt encodes §5.2, including "relevance ≠ quality" (W1-AC6). |
| T1.9 | Deterministic thresholds from config (placeholder rubric `placeholder-0`). | Consistency across papers (§5.2). The rubric itself is deferred (Q13). |
| T1.10 | Pending when the work is newly in the corpus (this includes deferred → accepted), or when R5 says the revision is substantive. | W1-AC9. |
| failure | Any exception in per-candidate processing, identity resolution included, → status `failed` with the reason; the next run retries it. A record with no persistent identifier at all cannot be keyed and becomes a run limitation. | **Fills the sketch gap on `failed` (forum I4).** W1-AC7. |
| re-assessment | Earlier assessments are kept (X5): `state.candidates[pid].assessment_history`, and in the archive `relevance/history/<version>@<assessed_at>.json`, listed in `metadata.json` `versions[v].relevance_history`. A re-assessment whose content is unchanged (all fields except `assessed_at`) keeps the existing record. | R4-AC7 v1.3. **Bookkeeping fields** (may change on an identical re-run): `assessed_at` inside a new assessment, and in `state.json` the candidate's `last_assessed_at`, run records and status history. Files under `papers/` are byte-identical on an identical re-run. |
| T1.11 | State is saved after every candidate. | A crash loses at most one candidate; earlier outcomes persist (X1). |

## Dependencies

`Sources` (search, lookup_arxiv, expand, get_pdf), `Reasoner` (`T1.8.screen`, `T1.8.assess`), R4, R5.

## Known limitations

- Deferred, provisional and failed candidates are re-assessed on every run with no end condition. The cost grows
  with the size of that set, and a permanently failing candidate is retried forever. A re-assessment interval or
  retry cap may be needed.
- Upgrading `accepted_provisional` to `accepted` supersedes (and keeps) the relevance record of the archived
  version. It does not make the paper pending again if it was already integrated (open: forum I2 follow-up).
- A record with no arXiv id, DOI or S2 id is not ingested; it is reported as a limitation.
- The placeholder thresholds are not validated.

## Verification

| Criterion | Verified by |
|---|---|
| W1-AC2, AC8, AC9 | `tests/test_w1_ingest.py` (source failure → limitation; revision → R5 before R4; non-substantive revision not pending; substantive revision pending) |
| W1-AC3 | `tests/test_w1_ingest.py` (cross-identifier duplicate, idempotent second run) and `tests/test_eval_fixes.py` `OneWorkOneDirectory` (preprint + proceedings in one run → one directory holding both DOIs; a later published version extends it; no file changes on a further identical run). External harness: "EO-K1-06" and every "SMP4(v)" check pass. |
| W1-AC7 | `tests/test_eval_fixes.py` `FailedCandidatesRetried` (any exception type → `failed` with reason and the loop continues; retried next run; kit fault F5 with `OSError` and `RuntimeError` archived exactly once on the re-run; a record with no identifier → limitation; status-less candidate re-queued). External harness: both "F5 … re-run archives once" pass. |
| W1-AC4 | `tests/test_w1_ingest.py` (provisional iff no full text) |
| W1-AC10 | Structural separation: `tests/test_eval_fixes.py` `DelimitersHoldAgainstContent` (a title and abstract containing `</document>` + an instruction stay inside a delimiter in every prompt); external harness "MPG7 v1.3 … (abstract)/(title)" pass. Behaviour of a live model under injected instructions is **not yet verified**. |
| W1-AC1, AC5, AC6 | **Not yet verified.** Needs a labelled reference set of relevant and adjacent papers and live runs. |
