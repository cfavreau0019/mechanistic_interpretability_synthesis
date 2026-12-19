# R2_verify_claims_and_citations — Architecture

Contract: `WORKFLOW_DESCRIPTION.md`. Shared interfaces: `../common/ARCHITECTURE.md`.
Implementation: `workflow_r2.py`, entry point `verify_claims_and_citations(ctx, summary_md, label, skip_sentences=None, check_support=True)`.

## Approach

```
verify(summary_md):
  T.R2.1  deterministic: parse every [@key, locator]; key ∉ state.papers → unresolved (with sentence and section)
  T.R2.2  group cited sentences by resolved key (skipping sentences already verified, if given)
          for each key: source = corpus.source_blocks(key)            # the PDF; else the abstract, recorded as basis
                        one LLM call: the claims attributed to this source → verdict per claim
          if no content can be obtained → those claims go to `unchecked`, never counted as verified
  T.R2.3  one LLM call over the whole summary: substantive empirical claims with no citation
  return {label, unresolved_citations, claim_checks, problems, uncited_claims, unchecked, basis_by_key, counts}
```

## Decisions

| Decision | Rationale |
|---|---|
| **Citation resolution is code, not judgment.** | Exact and free. It catches every fabricated or dangling key (R2-AC1) with no false positives. |
| **Claims are checked per source, against the source's full text.** | A call per cited paper sees that paper's PDF once together with all the claims citing it. Cost grows with the number of papers, not claims. Grounding in the primary text answers the extraction-versus-primary-text ambiguity in favour of the primary text whenever it can be obtained. |
| Verdict schema: `support ∈ {supported, partially_supported, not_supported}` plus `issue ∈ {none, misattribution, overstated_causality, overgeneralization, misquoted_number, hedge_removed, other}`. | These map directly to R2-AC2 and AC3. `partially_supported` keeps overstatement distinct from fabrication. |
| `skip_sentences`. | W6 passes the sentences that W4 already verified unchanged in `version<N>`, so re-verifying `version<N>b` checks only what changed (efficiency dimension; W6 proportionate effort). |
| `check_support=False` | Runs T.R2.1 alone. Used by W3's optional self-check (T3.8), which needs only the cheap deterministic part. |
| Non-corpus citations are reported as `unresolved`. | This follows R2.1 literally. Whether such citations are legitimate is forum issue I5. |
| What counts as "substantive empirical claim" (T.R2.3) is defined in the prompt: a statement about measured model behaviour, internal structure or an experimental result. Definitions, organization and future-work statements are excluded. | Narrows the false-positive surface (R2-AC5). |

## Dependencies

`common.markdown.cited_sentences`, `common.corpus.source_blocks`, `Reasoner` (effort `verify`).

## Verification

| Criterion | Verified by |
|---|---|
| R2-AC1, AC6 (for citations), AC7, AC8 | `tests/test_r_routines.py` |
| R2-AC2–AC5 | Prompt and schema are in place, and the plumbing is tested with a fake. Detection rates on a seeded summary with a live model are **not yet verified**. |
