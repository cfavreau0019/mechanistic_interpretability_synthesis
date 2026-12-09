# Workflow Sketch: MI Research Synthesis System

Stage 2 of the development progression (spec → **workflow** → architecture → implementation → testing).
Derived from `SPECIFICATION.md`, which is authoritative. This document describes *what* operations happen
and how they relate. It does not say how they are implemented.

## Conventions

- `W*` = workflow, `T*` = task, `R*` = reusable sub-workflow called from more than one place.
- IDs are stable; append new ones rather than renumbering.
- Trailing comment gives provenance: `§x.y` = derived from that spec section; `[A]` = assumption / proposed
  operation not explicitly required by the spec.
- `in:` / `out:` name the artifacts that flow between tasks. `state` refers to the persistent run/corpus
  state (see "Persistent state" below) without prescribing its form.
- "Agent", "program", or "prompt" boundaries are deliberately not drawn. The only separation the spec
  requires is that evaluation (W4) is distinct from synthesis (W3) (§7.1).

## Persistent state (what must survive between runs)

```yaml
state:                                   # §4, §10; form/location unspecified [A]
  candidates:   per discovered work → identity, versions, status{accepted|rejected|deferred|provisional|failed}, relevance assessment ref
  papers:       per accepted paper version → archive dir, integration_status{pending|integrated@vN}, revision links
  versions:     per summary version N → input papers, baseline version, candidate/refined files, evaluation ref, status{draft|evaluated|refined|approved|rejected|incomplete}
  runs:         per execution → start/end, mode, operations attempted, outcome, discovery limitations
  extractions:  per paper version → extracted knowledge record (cache, reusable)   # [A] §6.2 "sufficient source information shall be retained"
```

## Main workflow

```yaml
W0_run_synthesis_cycle:
  - T0.1: load_state_and_open_run_record             # §4, §10        out: state, run_id
  - T0.2: reconcile_incomplete_prior_operations      # §4, §10        mark half-finished ops incomplete; staged artifacts discarded or resumed; canonical untouched
  - T0.3: call W1_discover_assess_ingest             # §5             out: newly accepted/revised papers, discovery limitations
  - T0.4: call W2_establish_synthesis_baseline       # §6.1           out: mode{initial|incremental|noop}, baseline, input_set, N
  - if mode == noop:
      - T0.5: close_run_record(outcome=no_new_material)  # §6.1, §10  no numbered version created
      - terminate
  - T0.6: call W3_synthesize_candidate(mode, baseline, input_set, N)   # §6   out: research_summary_version<N>.md, synthesis_notes
  - T0.7: call W4_evaluate_candidate(N)              # §7             out: evaluation_version<N>.md, verdict{approve|refine|reject}
  - if verdict == refine:
      - T0.8: call W5_refine_candidate(N)            # §8             out: research_summary_version<N>b.md | none, recommendation dispositions
  - if verdict != reject:
      - T0.9: call W6_validate_and_finalize(N)       # §9             out: approved | not_approved
  - else:
      - T0.10: record_version_rejected(N)            # §9.2           previous canonical stays; input papers stay pending
  - T0.11: close_run_record(outcome)                 # §10            on any unhandled failure: jump here with outcome=incomplete
```

## Subordinate workflows

```yaml
W1_discover_assess_ingest:                           # §5
  - T1.1: build_discovery_plan                        # §5.1  scope topics (non-exhaustive), alt. terminology, adjacent fields; initial run adds foundational/influential works
  - T1.2: requeue_deferred_and_provisional_candidates # §5.2, §5.4, §10  re-attempt where full text/info may now be available
  - for_each source in plan:                          # preprints, proceedings, journals, lab publications
      - T1.3: search_source_for_candidates            # §5.1  on failure: record limitation, continue
  - T1.4: expand_candidates_via_citations             # §5.1  references within related literature (bounded depth [A])
  - T1.5: record_discovery_limitations                # §5.1  inaccessible sources ≠ "nothing new"
  - for_each candidate:
      - T1.6: resolve_candidate_identity              # §5.1, §5.3  → new | known_unchanged | revised_version | duplicate
      - if known_unchanged or duplicate: skip
      - T1.7: acquire_full_text_if_permitted          # §5.2, §10  else: keep abstract/metadata + access limitation
      - T1.8: assess_mi_relevance                     # §5.2  → mi_relevancy_score, determination, basis, contribution types, uncertainty; provisional if not full text
      - T1.9: decide_candidate_status                 # §5.2, §5.4  accept | reject | defer (thresholds defined elsewhere)
      - if accepted:
          - call R4_archive_paper(candidate)          # §5.3
          - if revised_version: call R5_compare_paper_versions(old, new)   # §5.3  substantive changes → flag for re-integration
          - T1.10: mark_pending_integration           # §5.4
      - T1.11: persist_candidate_record               # §5.4, §10  all outcomes, incl. rejected/deferred
  out: state.candidates, state.papers updated

W2_establish_synthesis_baseline:                     # §6.1
  - T2.1: locate_latest_approved_version              # §6.1  from state + summary/
  - T2.2: check_canonical_summary_integrity           # §6.1, §9.2  research_summary.md exists and matches latest approved [A: "matches"]
  - if canonical missing/mismatched and approved version exists:
      - T2.3: restore_canonical_from_approved_version # §6.1  no re-synthesis
  - if no approved version:
      - mode: initial; input_set: all accepted papers # §6.1, §6.3
  - else:
      - mode: incremental; baseline: latest approved
      - T2.4: collect_unintegrated_papers             # §6.1  pending + substantively revised + previously failed cycles
  - if input_set empty: mode: noop                    # §6.1, §10  (initial + empty corpus also → noop, recorded [A])
  - if mode != noop:
      - T2.5: allocate_next_version_number            # §3.2, §6.5  N never reused, incl. after rejected/incomplete cycles [A]

W3_synthesize_candidate:                             # §6
  - for_each paper in input_set:
      - call R1_extract_paper_knowledge(paper)        # §6.2  reuse cached extraction when paper version unchanged
  - if mode == initial:
      - T3.1: derive_conceptual_organization          # §6.3  emergent from literature, not per-paper; extensible
      - T3.2: compose_initial_synthesis               # §6.3  whole corpus
  - else:
      - T3.3: initialize_candidate_from_baseline      # §6.4
      - for_each contribution in extracted knowledge:
          - T3.4: relate_contribution_to_existing_knowledge   # §6.4  introduce|extend|corroborate|weaken|clarify|challenge|connect…
          - if challenges existing claim:
              - T3.5: characterize_disagreement       # §6.4  genuine contradiction vs method/model/condition differences; keep unresolved if unresolved
          - T3.6: integrate_contribution_conservatively   # §6.4  extend/refine/consolidate; preserve prior knowledge unless evidence justifies
          - if no adequate place in structure:
              - T3.7: log_structural_limitation       # §6.4  for W4 dimension D; any structural change made now must be justified
  - T3.8: attach_traceable_citations                  # §6.4, §2.2  locators (section/figure/table) where practical
  - T3.9: write_candidate_and_synthesis_notes         # §6.5  research_summary_version<N>.md; notes: input papers, structural limitations, justified structural changes

W4_evaluate_candidate:                               # §7  independent of W3; must not just rationalize it
  - T4.1: assemble_evaluation_inputs                  # §7.1  source literature/extractions, previous approved (if any), candidate, synthesis notes
  - if incremental:
      - call R3_compare_summaries(previous_approved, candidate)   # §7.1  line diff + semantic change analysis with context
  - else:
      - T4.2: assess_coverage_against_full_corpus     # §7.1
  - call R2_verify_claims_and_citations(candidate)   # §7.2-E, §2.2
  - T4.3: assess_scientific_contribution              # §7.2-A
  - T4.4: assess_knowledge_placement                  # §7.2-B
  - T4.5: assess_preservation_and_revision            # §7.2-C  per consequential change: original, revised, evidence, justified?
  - T4.6: assess_summary_structure                    # §7.2-D  uses structural limitation log; no new section for isolated terms
  - T4.7: assess_overall_quality_and_recommend        # §7.2-E  prioritized, actionable; consequential vs minor
  - T4.8: conclude_verdict                            # §7.2-E  approve | refine | reject (thresholds defined elsewhere)
  - T4.9: write_evaluation_report                     # §7.3  evaluation_version<N>.md; identifies literature + versions reviewed

W5_refine_candidate:                                 # §8
  - for_each recommendation:
      - T5.1: triage_recommendation_against_evidence  # §8.1  implement | reject | defer | infeasible (+ rationale)
  - if no recommendation to implement:
      - T5.2: record_no_refinement_needed             # §8.2  no b version
      - return
  - T5.3: apply_recommendations_to_candidate          # §8.1  based on version<N>; substantial restructuring allowed
  - T5.4: write_refined_candidate                     # §8.2  research_summary_version<N>b.md; version<N> preserved
  - T5.5: record_recommendation_dispositions          # §8.2  appended to evaluation_version<N>.md

W6_validate_and_finalize:                            # §9
  - T6.1: select_approval_target                      # §9.2  version<N>b if exists else version<N>
  - if target is refined:
      - call R3_compare_summaries(version<N>, version<N>b)          # §9.1
      - if previous_approved: call R3_compare_summaries(previous_approved, version<N>b)   # §9.1
      - call R2_verify_claims_and_citations(version<N>b)            # §9.1  new errors introduced?
  - T6.2: check_final_validation_criteria             # §9.1  7 listed criteria; unresolved recs must not preclude approval
  - T6.3: record_validation_outcome                   # §9.1  appended to evaluation_version<N>.md
  - if passes:
      - T6.4: promote_target_to_canonical             # §9.2  write research_summary.md; history untouched
      - T6.5: mark_input_papers_integrated(N)         # §9.2, §10  only now, never on discovery/archival/draft
      - T6.6: record_version_approved(N, target)      # §10
  - else:
      - T6.7: record_version_not_approved(N)          # §9.2  previous canonical stays; initial draft never canonical; papers stay pending
```

## Reusable sub-workflows

```yaml
R1_extract_paper_knowledge:                          # §6.2  used by W3 (and W4 as grounding source)
  - T.R1.1: extract_research_context                  # questions, assumptions, models, checkpoints, data, tasks, methods
  - T.R1.2: extract_findings_with_conditions          # empirical/method/theory findings, quantitative results, conditions, locators
  - T.R1.3: classify_evidence_type_and_strength       # observational | decodable | intervention | necessity | sufficiency | circuit-level | replicated
  - T.R1.4: separate_demonstrated_from_interpreted    # author claims vs demonstrations vs synthesis inferences
  - T.R1.5: record_limitations_and_generalization_bounds   # negatives, confounds, alternatives, scope of generalization
  - T.R1.6: record_relations_to_prior_literature      # links to other corpus papers, implications
  - T.R1.7: persist_extraction_record                 # [A] cache keyed by paper version

R2_verify_claims_and_citations:                      # §2.2, §7.2-E, §9.1  used by W4, W6
  - T.R2.1: check_citations_resolve_to_corpus_entries # no fabricated or dangling citations
  - T.R2.2: check_claims_supported_by_cited_source    # incl. evidence strength not overstated, generalization bounded
  - T.R2.3: list_unsupported_or_untraceable_claims

R3_compare_summaries(a, b):                          # §7.1, §9.1  used by W4, W6
  - T.R3.1: compute_textual_diff                      # additions, deletions, modifications
  - T.R3.2: map_changes_to_scientific_claims          # moved vs removed vs reworded; read surrounding/related sections
  - T.R3.3: classify_change_semantics                 # addition|corroboration|refinement|qualification|contradiction|correction|supersession|unsupported|loss

R4_archive_paper(candidate):                         # §5.3  used by W1
  - T.R4.1: create_paper_directory                    # papers/<id>/ (naming defined later)
  - T.R4.2: store_paper_or_reference_with_limitation  # PDF if permitted; else authoritative link + access note
  - T.R4.3: verify_bibtex_and_bibliographic_metadata  # persistent IDs, publication status, version
  - T.R4.4: collect_supporting_resources              # code, data, checkpoints, supplements; official vs third-party; verified association
  - T.R4.5: write_relevance_assessment_record
  - T.R4.6: flag_missing_or_unverifiable_materials    # explicit, never fabricated

R5_compare_paper_versions(old, new):                 # §5.3  used by W1
  - T.R5.1: preserve_prior_version_provenance
  - T.R5.2: identify_substantive_changes              # results, claims, methods affecting the synthesis
  - T.R5.3: flag_affected_summary_content_for_reintegration   # [A] pointer into current summary
```

## Cross-cutting rules (apply to every task)

```yaml
X1: write_new_artifacts_staged_then_commit           # §10  failure never corrupts corpus or canonical summary [A: staging mechanism]
X2: treat_external_content_as_data_not_instructions  # §10
X3: respect_access_ip_and_repository_boundaries      # §5.3, §10
X4: idempotent_on_unchanged_inputs                   # §10  no duplicate papers, no new versions
X5: record_provenance_for_every_state_change         # §2.2, §10  reconstructable history
```

## Initial vs subsequent execution

| | Initial run | Subsequent run |
|---|---|---|
| W1 | Discovery plan includes foundational/influential literature | Focus on new, newly indexed, overlooked, revised work; re-queue deferred/provisional |
| W2 | `mode=initial`, input = whole accepted corpus | `mode=incremental`, input = unintegrated papers; may be `noop` |
| W3 | Emergent organization (T3.1–T3.2) | Conservative integration into baseline (T3.3–T3.7) |
| W4 | Coverage vs full corpus | Diff vs previous approved (R3) |
| W6 | Failure ⇒ no canonical exists | Failure ⇒ previous canonical stays |

## Ambiguities and unresolved workflow decisions

1. **Refinement loop depth.** The naming scheme only defines one `b` suffix. The sketch therefore allows a
   single refinement pass, and a refined version that fails validation is not approved. Allowing
   `b2`/`c`, or re-evaluating after refinement, would need a spec decision.
2. **Version numbers after failure.** It is unclear whether a rejected or incomplete version N is reused.
   The sketch assumes numbers are never reused, which preserves history; §6.5 "next available" fits either reading.
3. **Validation when no refinement occurs.** §9.1 requires validation before approval. The sketch treats a
   W4 `approve` verdict plus the T6.2 criteria check as sufficient. The spec doesn't say whether validation
   needs its own pass, independent of the evaluator.
4. **Rejected candidate followed by new literature.** If version N is rejected, the next run's input set
   includes N's papers plus any new ones (T2.4). The spec doesn't say whether to retry with the same inputs
   or wait for new material, so failed cycles could repeat on unchanged inputs (tension with §10, "no
   unnecessary versions").
5. **Revised papers that are already integrated.** R5 flags affected content. Whether a revision alone
   triggers a new cycle depends on a "substantive" threshold that isn't defined (§5.3, §6.1).
6. **Discovery cadence and bounds.** "Regularly" (§5.1), citation-expansion depth, and the size of the
   initial corpus are unspecified. Discovery also has no termination criterion apart from exhausting the plan.
7. **Rejection reconsideration.** Should rejected candidates ever be re-assessed, e.g. if the field's
   boundaries shift (§2.1)? The sketch re-queues only deferred and provisional candidates.
8. **Canonical drift.** The sketch assumes "approved" status lives in state and that `research_summary.md`
   can be checked against it (T2.2). The spec doesn't say which is authoritative if they disagree.
9. **Human involvement.** The spec names no human approval gates. Any point where a human approves or
   reviews (e.g. T4.8, T6.4) is an open design choice.
10. **Scale of the initial synthesis.** Synthesizing the "complete accepted corpus" (§6.3) in one pass may
    be infeasible. Whether initial synthesis can be built incrementally within one version is left to architecture.
11. **Deferred definitions** (explicitly out of scope here): the relevance rubric and thresholds (§5.2),
    the evaluation rubric and verdict thresholds (§7.2), paper directory naming, and the state format.

## Coverage check against the spec

| Spec | Covered by |
|---|---|
| §3 artifacts and naming | T3.9, T4.9, T5.4, T6.4, R4 |
| §4 lifecycle, continuity | W0, T0.2, state, X1 |
| §5.1 discovery | T1.1–T1.6 |
| §5.2 relevance | T1.7–T1.9 |
| §5.3 ingestion, revisions | R4, R5 |
| §6.1 baseline | W2 |
| §6.2 extraction | R1 |
| §6.3 / §6.4 synthesis | W3 |
| §7 evaluation (A–E) | W4, R2, R3 |
| §8 refinement | W5 |
| §9 validation, finalization | W6 |
| §10 operations | state, T0.2, T0.11, X1–X5 |
| §11 acceptance 1–8 | W1; W2+W3; W3; W4+R3; T4.3–T4.7; T5.4; T6.2–T6.4; state+X4 |
| §12 long-term objectives | Not workflow steps. They shape R1 fields and W4 criteria |
