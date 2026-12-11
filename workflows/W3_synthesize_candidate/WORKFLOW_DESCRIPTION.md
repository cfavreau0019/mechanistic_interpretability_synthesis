# W3_synthesize_candidate — Workflow Description

Source: `WORKFLOW_SKETCH_v2.md` (W3, T3.1–T3.9; calls R1, optionally R2); `SPECIFICATION.md` §2.2, §6.

## Purpose

Produce the candidate research summary for version N. In initial mode, W3 builds a synthesis of the whole
accepted corpus, organized around concepts rather than papers. In incremental mode, it integrates the new
contributions into the latest approved summary conservatively and in proportion to their weight, preserving
established knowledge. W3 is the only workflow that turns literature into summary content. Its output is a
candidate, never canonical.

Called by W0 (T0.5) when `mode ≠ noop`.

## Inputs

- From W2: `mode`, `baseline` (incremental only), `input_set` and `N`.
- Archived papers in `papers/` (full text where available) and their relevance assessments.
- Retained extractions in `state.extractions` for unchanged paper versions.

## Outputs

- `summary/research_summary_version<N>.md`: the candidate.
- Synthesis notes for version N, containing the input papers, logged structural limitations, and any structural
  changes made, each with its justification (T3.9). These are a navigation aid for W4, not evidence.
- Retained extractions for every newly extracted paper version (via R1).
- `state.versions[N]` recorded with its input papers and baseline.

## Preconditions

- W2 returned `mode ∈ {initial, incremental}`, a non-empty `input_set` and an unused `N`.
- In incremental mode, the baseline file exists.

## Steps

1. **R1_extract_paper_knowledge** for each paper in `input_set`. Reuse the retained extraction if the paper
   version is unchanged.
2. Initial mode:
   - **T3.1 derive_conceptual_organization** — Derive the organization from the concepts, phenomena, methods and
     relationships in the literature. Do not use a per-paper sequence or a predetermined taxonomy. The
     organization must be extensible.
   - **T3.2 compose_initial_synthesis_with_citations** — Use traceable citations, with section, figure, table or
     result locators where practical.
3. Incremental mode:
   - **T3.3 initialize_candidate_from_baseline**.
   - For each contribution:
     - **T3.4 relate_and_weigh_contribution** — Identify the relation type (new, extends, corroborates, refines,
       strengthens or weakens, clarifies, challenges or supersedes, reveals a limitation, connects domains).
       Weigh it by significance, evidential strength and relevance.
     - **T3.5 characterize_disagreement** (if it challenges an existing claim) — Distinguish genuine
       contradiction from differences in method, model or conditions.
     - **T3.6 integrate_conservatively_with_citations** — Extend, refine or consolidate existing passages. Prior
       knowledge is preserved unless evidence justifies a change.
     - **T3.7 log_structural_limitation** (if no adequate place exists) — Any structural change made now must be
       justified explicitly.
4. **T3.8 self_check_via_R2** — Optional. W4 verifies independently.
5. **T3.9 write_candidate_and_synthesis_notes**.

## Completion conditions

- **Successful:** The candidate file and synthesis notes are written for N. Every input paper is either
  represented or its non-representation is noted.
- **Unnecessary:** Not applicable. W3 is not called when `mode = noop`.
- **Unsuccessful:** No complete candidate is produced. Any partial file must be identifiable as incomplete
  (reconciled by T0.2 on the next run). The canonical summary and baseline are untouched.

## Constraints

- Integrate knowledge around concepts and questions, not paper summaries (§2.2, §6.3).
- Distinguish demonstrated findings from interpretations and speculation. Do not treat observational,
  decodable, interventional, necessity, sufficiency, circuit-level and replicated evidence as interchangeable.
  The presence of a representation does not show causal reliance on it (§6.2).
- Do not generalize across architectures, scales, datasets, tasks or conditions beyond the evidence (§6.2).
- Newer findings are not privileged automatically. Unresolved disagreements are communicated, not resolved
  prematurely (§6.4).
- Substantive empirical claims carry traceable citations. No citation, result or claim is fabricated (§2.2, §6.4).
- In incremental mode, prefer conservative structural change. Do not force material into an inappropriate
  section (§6.4).
- Attention is proportional to significance and evidence, not novelty or publicity (§2.2).
- The baseline and all historical files are read-only (X1).

## Ambiguities and inconsistencies (flagged, not resolved)

- **Synthesis notes are not a specified artifact.** §3.2 does not list them. Their location and retention are
  assumptions of the sketch.
- **Omitting low-weight contributions.** Proportionality (T3.4) may justify giving a paper little or no space,
  while W4's coverage check (T4.2) expects substantive contributions to be represented. The threshold between
  the two is undefined.
- **Citing non-corpus literature.** R1.6 records relations to prior literature, which may be outside the corpus.
  R2.1 requires citations to resolve to corpus entries. Whether the summary may cite non-corpus works is
  unspecified.
- **Provisionally accepted papers as inputs** (sketch Q4) and **initial synthesis at scale** (sketch Q12).
- **Reusing a rejected initial draft.** After a rejected initial cycle, whether the next initial synthesis may
  start from the rejected draft or must start afresh is unspecified.
