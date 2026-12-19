# W4_evaluate_candidate — Architecture

Implementation: `workflow_w4.py`. Calls R2 and R3. LLM tasks: `w4_coverage`, `w4_dim_A`–`E`, `w4_consolidate`,
`w4_verdict`.

| Task | Approach |
|---|---|
| T4.1 | Primary material: the candidate, the previous approved summary, and each reviewed paper's title and abstract from `papers/`. Full texts are read by R2. W3's notes are passed **only** to dimension D (the structural-limitation log) and labelled navigation-only. |
| R3 | Incremental mode: claim-level diff, LLM-classified. |
| T4.2 | Deterministic: input papers never cited → "not represented". Cited papers: batched LLM judgment of abstract vs citing sentences (adequately / partially / no). |
| R2 | Full verification of the candidate (citations deterministic; claims against full texts). |
| T4.3, T4.4, T4.6, T4.7 | One call per dimension (A, B, D, E) over the shared evaluation context, each with its §7.2 brief. Each returns an assessment text and findings (affected content, problem, rationale, intended fix, severity). |
| T4.5 | A dedicated call returns a table of original claim / revised claim / evidence / judgment for consequential changes. In initial mode a fixed statement explains that dimension C does not apply. |
| T4.8 | Deterministic findings (dangling citations, unsupported claims, uncited claims, coverage gaps) are always added to the dimension findings. An LLM merges duplicates, then a deterministic check re-adds anything the merge dropped. Consequential findings come first, then the rest; IDs are `REC-<N>-<k>`. |
| T4.9 | LLM verdict, then a deterministic guard: `approve` with any consequential recommendation becomes `refine`, and `refine` without recommendations becomes `approve`. Both corrections are logged in the report. |
| T4.10 | Markdown report: versions and literature reviewed, comparison, coverage, verification, A–E, recommendations table, verdict. W5 and W6 append clearly headed sections later. |

## Decisions and alternatives

- **Separate calls per dimension** rather than one combined call keep each §7.2 brief focused and its output
  attributable. A combined call would be cheaper; that is untested.
- **Independence** (sketch Q6): W4 never sees W3's prompts or reasoning, uses notes only for D, and checks
  claims against full texts through R2.
- **Abstracts as the coverage baseline** keep coverage cheap. A contribution that is absent from the abstract
  can be missed there, but R2 and dimension A still see the literature.
