# R2_verify_claims_and_citations — Architecture

Implementation: `workflow_r2.py`. LLM tasks: `r2_check_support`, `r2_uncited`. Read-only.

| Task | Approach |
|---|---|
| Claim units | `common/text.claims`: every prose sentence with its section path and parsed citations. |
| T.R2.1 | Deterministic: a citation resolves only to a paper in `state.papers` whose candidate status is accepted (or provisional) and whose `metadata.json` exists. Everything else is reported as dangling, including citations outside the corpus (forum I5). |
| T.R2.2 | Claims are grouped by cited paper, with one call per paper (batches of 30). The call gets the paper's PDF, or, if absent, its R1 extraction explicitly labelled as such. Verdicts: supported, partially_supported, overstated, unsupported, misattributed, unverifiable. `unverifiable` goes to the "unchecked" list, never to "verified". |
| T.R2.3 | Deterministic pre-filter (uncited sentence with numbers or empirical verbs), then one low-effort call to decide which are substantive empirical claims. Without an LLM the heuristic result is reported and labelled heuristic. |
| `claim_filter` | Optional set of normalised sentences limiting LLM checks to changed claims (used by W6). Citation resolution always covers the whole document. |

## Decisions and alternatives

- **Primary text over extraction.** Checking against R1 output would make W4 depend on an artifact the
  synthesizer also used. The extraction is only a labelled fallback when no full text exists.
- **One call per cited paper** keeps the paper's text in one request and lets the model compare all claims
  attributed to it. Claims citing several papers are checked against each.
