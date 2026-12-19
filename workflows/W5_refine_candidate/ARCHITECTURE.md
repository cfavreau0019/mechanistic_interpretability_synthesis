# W5_refine_candidate — Architecture

Implementation: `workflow_w5.py`. LLM tasks: `w5_triage`, `w5_apply`.

| Task | Approach |
|---|---|
| T5.1 | One call over all recommendations, with the evaluation report (including verification against full texts), the abstracts and the candidate. Returns a disposition per recommendation (`implement / reject / defer / infeasible`), a rationale, and implications for approval. A recommendation missing from the reply becomes `defer` with "not triaged". |
| T5.2 | One whole-document revision call (streamed, up to 128k output tokens) implementing only the accepted recommendations. Returns the revised document and where and what changed for each id. A deterministic check turns any `implement` that was not reported applied into `infeasible`. |
| T5.3 | `research_summary_version<N>b.md` only if at least one recommendation remains `implement`. `version<N>` is never touched. |
| T5.4 | Always: a disposition table is appended to `evaluation_version<N>.md` under "Refinement dispositions (W5)". |

## Decisions and alternatives

- **Whole-document revision rather than per-section edits.** §8.1 allows substantial restructuring, and
  structural recommendations span sections. Per-section edits (as in W3) cannot move content between
  sections. W6's R3 comparison of `version<N>` against `version<N>b` makes collateral changes visible.
- **On `reject`, W5 still runs** (sketch T0.7). The report and state mark a resulting `b` as refined after
  rejection and never validated (forum I1).
- **Unrecommended changes are prohibited** in the prompt (W5 ambiguity). W6's comparison surfaces any that occur.
- **Deferred recommendations** are recorded in the report and state only. No future cycle picks them up
  automatically (unresolved in the sketch).
