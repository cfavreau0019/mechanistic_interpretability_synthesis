# R5_compare_paper_versions — Architecture

Contract: `WORKFLOW_DESCRIPTION.md`. Shared interfaces: `../common/ARCHITECTURE.md`.
Implementation: `workflow_r5.py`, entry point `compare_paper_versions(ctx, paper_id, old_version, new_work, new_pdf)`.

## Approach

```
compare_paper_versions(paper_id, old_version, new_work, new_pdf):
  T.R5.1 provenance: the old version stays in metadata.json and its own <version>/ directory (R4 only appends);
         the returned record {old_version, new_version} becomes a revision link in state.papers (written by R4)
  T.R5.2 old_pdf = corpus.full_text(paper_id, old_version)          # archived, cached, or re-fetched by version URL
         both PDFs   → LLM compares the full texts           basis = full_text
         otherwise   → LLM compares abstracts and author comments   basis = metadata
         neither has content to compare → substantive = true, basis = none  (conservative default)
  return {old_version, new_version, basis, substantive, changes[{kind, description, old_locator, new_locator,
          affected_claim}], summary}
```

## Decisions

| Decision | Rationale |
|---|---|
| The model judges substance; code decides the default. | Telling a corrected result from reformatting needs reading (R5-AC2/AC3). What happens when no comparison is possible is a policy choice, kept in code. |
| **Uncomparable means substantive** (`basis: none`). | The sketch leaves this open (R5 ambiguity, forum I-lower). Missing a correction risks scientific accuracy, which ranks above avoiding an extra version (X4). The record states the basis, so it is never presented as verified (R5-AC5). |
| Change kinds: `result_changed`, `claim_strengthened`, `claim_weakened`, `claim_withdrawn`, `method_corrected`, `experiment_added`, `experiment_removed`, `negative_result_added`, `editorial`. | Covers the changes listed in R5-AC2 and §5.3. A withdrawal is a kind, not a separate workflow (retraction handling remains open). |
| "Affected claims" are claims *within the paper*. | R5 has no access to the summary (the sketch does not pass it). W3 and W4 map these claims to summary passages. |
| Substantive threshold (Q7): any non-`editorial` change. | A placeholder that is explicit in the prompt and easy to tighten later. |

## Dependencies

`Reasoner` (effort `compare_versions`), `common.corpus.full_text`, R4 (which persists the record).

## Verification

| Criterion | Verified by |
|---|---|
| R5-AC1 | `tests/test_w1_ingest.py` (revision keeps the old version and links both) |
| R5-AC5 | `tests/test_r_routines.py` (no content → `basis: none`, conservative, not reported as verified) |
| R5-AC2, AC3, AC4 | Prompt and schema are in place; judgment accuracy on real revision pairs is **not yet verified** (needs a labelled set of revision pairs). |
