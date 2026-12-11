# W1_discover_assess_ingest — Architecture

Implementation: `workflow_w1.py`. Calls R4 and R5. Sources: `common/sources.py`. LLM tasks: `w1_screen`,
`w1_assess`.

## Tasks

| Task | Approach | Rationale |
|---|---|---|
| T1.1 build plan | 20 topic queries (the illustrative topics of §5.1 plus alternative terminology such as probing, causal abstraction, steering, grokking) × every source, limited to items since the last successful discovery run. On the first execution, also the most-cited Semantic Scholar results per query. | Deterministic and inspectable. Not tied to the phrase "mechanistic interpretability". Influence comes from citation counts, not from a hand-written list (avoids fabricated ids). |
| T1.2 re-queue | Candidates with status `deferred`, `accepted_provisional` or `failed` are added with `requeued=True`. | `failed` is included because §5.4 and §10 keep incompletely assessed work eligible. |
| T1.3 search | `Source.search`. A `SourceError` becomes a limitation and the loop continues. | |
| T1.4 citation expansion | Semantic Scholar citations and references of the 15 most recently archived papers, 20 each, depth 1. | A fixed bound (sketch Q8). |
| T1.5 limitations | Failures are recorded as they occur, plus a standing note that lab pages and paywalled indexes are not searched. | Lack of coverage is never reported as absence. |
| T1.6 identity | `same_work` on arXiv id, DOI, S2 id or exact normalised title, against `state.candidates` and the current batch. Duplicates in the batch merge their metadata into the first record. A newer arXiv version of an accepted work is `revised_version`. Re-queued candidates are never skipped (forum I2). | |
| T1.7 full text | Download the arXiv or open-access PDF into `cache/`. A failure is recorded and the assessment becomes provisional. | |
| T1.8 relevance | **Two stages.** (1) A batched title-and-abstract screen with `effort=low`. Only a clear "no" is rejected, and that rejection is marked provisional. (2) A full-text assessment of each remaining candidate, producing `mi_relevancy_score` (0–10), determination, contribution types, sub-scores, basis and uncertainty. | Stage 1 avoids downloading and reading obviously unrelated papers (live arXiv searches return physics papers for "induction heads"). Stage 2 follows §5.2. |
| T1.9 status | `relevant` with score ≥ 6 → accepted (or `accepted_provisional` without full text). `not_relevant` or score < 4 → rejected. Anything else → deferred. | **Placeholder thresholds**: the rubric is outside the spec (§5.2, sketch Q13). |
| R5, R4, T1.10 | R5 before R4 for revisions. A paper is marked pending if it is new to the corpus or R5 judged the revision substantive. | |
| T1.11 | Candidate record (identity, record, versions seen, status, assessment, history) is saved after every candidate. | Progress survives failure (X1). |

## Decisions and alternatives

- **The abstract screen deviates slightly from the sketch's order** (screening happens before T1.7 for new
  candidates). It changes no outcome the sketch defines, because a screened-out candidate is rejected with a
  provisional assessment, exactly as T1.8 would mark an abstract-only assessment. The alternative (download and
  fully read every hit) was rejected on cost.
- **Revisions do not demote accepted works.** If a revision's re-assessment is not "accept", the earlier
  acceptance is kept and a limitation is recorded. Silently removing an accepted paper would violate §5.3.
- **Semantic Scholar without an API key** is rate-limited (HTTP 429 observed in live checks). Set `S2_API_KEY`.
  Otherwise S2 searches, expansion and BibTeX lookup degrade to recorded limitations.
