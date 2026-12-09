# Workflow Sketch v2: MI Research Synthesis System

Stage 2 of the development progression (spec → **workflow** → architecture → implementation → testing).
Derived from `SPECIFICATION.md`, which is authoritative. This version supersedes `WORKFLOW_SKETCH.md`. It
applies recommendations REC1–REC12 from `WORKFLOW_EVALUATION.md` (see the change log at the end). This
document describes *what* operations happen and how they relate. It does not say how they are implemented.

## Conventions

- `W*` = workflow, `T*` = task, `R*` = reusable sub-workflow called from more than one place, `X*` = rule
  that applies to every task.
- IDs are stable within this version; append new ones rather than renumbering.
- Trailing comment gives provenance: `§x.y` = derived from that spec section; `[A]` = assumption / proposed
  operation not explicitly required by the spec.
- `state` is the persistent record kept between runs. Its form and location are unspecified.
- Agent, program, or prompt boundaries are deliberately not drawn. The only separation the spec requires is
  that evaluation (W4) is distinct from synthesis (W3), and that W4 is grounded in primary sources (§7.1).

## Persistent state (what must survive between runs)

```yaml
state:                                               # §4, §10; vocabulary, not a schema [A]
  candidates:  per discovered work → identity, versions, status{accepted|accepted_provisional|rejected|deferred|failed}, relevance assessment ref
  papers:      per accepted paper → versions, archive location, integration_status{pending|integrated@vN}, revision links
  versions:    per summary version N → input papers, baseline version, files, evaluation ref, status{draft|evaluated|refined|approved|rejected|incomplete}
  runs:        per execution → mode, operations attempted, outcome, discovery limitations
  extractions: per paper version → extraction retained for reuse           # [A] §6.2 "sufficient source information shall be retained"
```

## Main workflow

```yaml
W0_run_synthesis_cycle:
  - T0.1: load_state_and_open_run_record                       # §4, §10
  - T0.2: reconcile_incomplete_prior_operations                # §4, §10  orphaned candidate versions → incomplete, files kept as history
  - T0.3: call W1_discover_assess_ingest                       # §5  failure recorded, non-fatal: pending papers remain eligible (§6.1)
  - T0.4: call W2_establish_synthesis_baseline                 # §6.1  out: mode{initial|incremental|noop}, baseline, input_set, N
  - if mode != noop:
      - T0.5: call W3_synthesize_candidate                     # §6    out: research_summary_version<N>.md, synthesis notes
      - T0.6: call W4_evaluate_candidate                       # §7    out: evaluation_version<N>.md, verdict{approve|refine|reject}, recommendations
      - if recommendations non-empty:
          - T0.7: call W5_refine_candidate                     # §8, §9.1  for any verdict; b produced only if something is implemented
      - if verdict != reject:
          - T0.8: call W6_validate_and_finalize                # §9
      - else:
          - T0.9: record_rejection_in_state_and_report         # §9.1, §9.2  previous canonical stays; inputs stay pending
  - T0.10: close_run_record(outcome)                           # §10  single exit; unhandled failure lands here with outcome=incomplete
```

## Subordinate workflows

```yaml
W1_discover_assess_ingest:                                     # §5
  - T1.1: build_discovery_plan                                 # §5.1  non-exhaustive topics, alt. terminology, adjacent fields; initial run adds foundational/influential work
  - T1.2: requeue_deferred_and_provisional_candidates          # §5.2, §5.4, §10
  - for_each source in plan:                                   # preprints, proceedings, journals, lab publications
      - T1.3: search_source_for_candidates                     # §5.1  failure → limitation, continue
  - T1.4: expand_via_citations_of_accepted_and_corpus_papers   # §5.1  iterate to a bound [A]
  - T1.5: record_discovery_limitations                         # §5.1  inaccessible sources ≠ "nothing new"
  - for_each candidate:
      - T1.6: resolve_candidate_identity                       # §5.1, §5.3  → new | known_unchanged | revised_version | duplicate
      - if known_unchanged or duplicate: skip                  # §10 idempotence (includes previously rejected)
      - T1.7: acquire_full_text_if_permitted                   # §5.2, §10  else: metadata + access limitation
      - T1.8: assess_mi_relevance                              # §5.2  score, determination, basis, contribution types, uncertainty; provisional if not full text
      - T1.9: decide_candidate_status                          # §5.2, §5.4  accept | accept_provisional | reject | defer
      - if accept or accept_provisional:
          - if revised_version:
              - call R5_compare_paper_versions(old, new)       # §5.3  before archiving
          - call R4_archive_paper(candidate)                   # §5.3
          - if new or substantive_revision:
              - T1.10: mark_pending_integration                # §5.4, §6.1, §10
      - T1.11: persist_candidate_record                        # §5.4, §10  all outcomes

W2_establish_synthesis_baseline:                               # §6.1
  - T2.1: locate_latest_approved_version                       # §6.1
  - T2.2: check_canonical_summary_integrity                    # §6.1, §9.2  [A] canonical matches latest approved
  - if canonical missing/mismatched and approved version exists:
      - T2.3: restore_canonical_from_approved_version          # §6.1  no re-synthesis
  - if no approved version:
      - mode: initial; input_set: all accepted papers          # §6.1, §6.3  (provisional acceptance: see Q4)
  - else:
      - mode: incremental; baseline: latest approved
      - T2.4: collect_unintegrated_papers                      # §6.1  pending + substantive revisions + inputs of failed cycles
  - if input_set empty: mode: noop                             # §6.1, §10
  - if mode != noop:
      - T2.5: allocate_next_version_number                     # §3.2, §6.5  [A] never reused

W3_synthesize_candidate:                                       # §6
  - for_each paper in input_set:
      - call R1_extract_paper_knowledge(paper)                 # §6.2  reuse retained extraction if paper version unchanged
  - if mode == initial:
      - T3.1: derive_conceptual_organization                   # §6.3  emergent from literature, not per-paper; extensible
      - T3.2: compose_initial_synthesis_with_citations         # §6.3, §6.4  traceable citations with locators where practical
  - else:
      - T3.3: initialize_candidate_from_baseline               # §6.4
      - for_each contribution:
          - T3.4: relate_and_weigh_contribution                # §6.4, §2.2  relation type + proportional weight (significance, evidence, relevance)
          - if challenges existing claim:
              - T3.5: characterize_disagreement                # §6.4  genuine contradiction vs method/model/condition differences
          - T3.6: integrate_conservatively_with_citations      # §6.4  preserve prior knowledge unless evidence justifies change
          - if no adequate place in structure:
              - T3.7: log_structural_limitation                # §6.4  any structural change made now must be justified
  - T3.8: self_check_via_R2                                    # [A] optional; W4 verifies independently
  - T3.9: write_candidate_and_synthesis_notes                  # §6.5  input papers, structural limitations, justified structural changes

W4_evaluate_candidate:                                         # §7  independent of W3; must not just rationalize it
  - T4.1: assemble_inputs_from_primary_sources                 # §7.1  literature, previous approved, candidate; W3 artifacts as navigation only
  - if mode == incremental:
      - call R3_compare_summaries(previous_approved, candidate)   # §7.1
  - T4.2: assess_coverage_of_input_set                         # §7.1, §7.2-E, §9.1  whole corpus if initial; input papers if incremental
  - call R2_verify_claims_and_citations(candidate)             # §7.2-E, §2.2
  - T4.3: assess_scientific_contribution                       # §7.2-A
  - T4.4: assess_knowledge_placement                           # §7.2-B
  - T4.5: assess_preservation_and_revision                     # §7.2-C  per consequential change: original, revised, evidence, justified?
  - T4.6: assess_summary_structure                             # §7.2-D  uses structural limitation log; no section for isolated terms
  - T4.7: assess_overall_quality                               # §7.2-E
  - T4.8: consolidate_and_prioritize_recommendations           # §7.2-B..E  consequential vs minor; affected content, problem, rationale, intended fix
  - T4.9: conclude_verdict                                     # §7.2-E  approve | refine | reject (thresholds defined elsewhere)
  - T4.10: write_evaluation_report                             # §7.3  identifies literature and versions reviewed

W5_refine_candidate:                                           # §8
  - for_each recommendation:
      - T5.1: triage_against_evidence                          # §8.1  implement | reject | defer | infeasible (+ rationale)
  - if any implement:
      - T5.2: apply_recommendations_to_candidate               # §8.1  based on version<N>; substantial restructuring allowed
      - T5.3: write_refined_candidate                          # §8.2  research_summary_version<N>b.md; version<N> kept
  - T5.4: record_recommendation_dispositions                   # §8.2, §9.1  always; appended to evaluation_version<N>.md

W6_validate_and_finalize:                                      # §9
  - T6.1: select_approval_target                               # §9.2  version<N>b if exists else version<N>
  - if target is refined:
      - call R3_compare_summaries(version<N>, version<N>b)     # §9.1
      - if previous_approved:
          - call R3_compare_summaries(previous_approved, version<N>b)   # §9.1
      - call R2_verify_claims_and_citations(version<N>b)       # §9.1  no new errors introduced
  - T6.2: check_final_validation_criteria                      # §9.1  seven listed criteria; unresolved recs must not preclude approval
  - T6.3: record_validation_outcome_in_report                  # §9.1
  - if passes:
      - T6.4: promote_target_to_canonical                      # §9.2  research_summary.md; history untouched
      - T6.5: mark_input_papers_integrated(N)                  # §9.2, §10  only now
      - T6.6: record_version_approved(N, target)               # §10
  - else:
      - T6.7: record_version_not_approved(N)                   # §9.2  previous canonical stays; initial draft never canonical; inputs stay pending
```

## Reusable sub-workflows

```yaml
R1_extract_paper_knowledge(paper):                             # §6.2  used by W3; W4 may use as navigation aid
  - T.R1.1: extract_research_context                           # questions, assumptions, models, checkpoints, data, tasks, methods
  - T.R1.2: extract_findings_with_conditions_and_locators      # empirical/method/theory findings, quantitative results, conditions
  - T.R1.3: classify_evidence_type_and_strength                # observational | decodable | intervention | necessity | sufficiency | circuit-level | replicated
  - T.R1.4: separate_demonstrated_from_interpreted
  - T.R1.5: record_limitations_and_generalization_bounds       # negatives, confounds, alternatives
  - T.R1.6: record_relations_to_prior_literature
  - T.R1.7: retain_extraction_for_reuse                        # [A]

R2_verify_claims_and_citations(summary):                       # §2.2, §7.2-E, §9.1  used by W3 (optional), W4, W6
  - T.R2.1: check_citations_resolve_to_corpus_entries          # no fabricated or dangling citations
  - T.R2.2: check_claims_supported_by_cited_source             # evidence strength and generalization not overstated
  - T.R2.3: list_unsupported_or_untraceable_claims

R3_compare_summaries(a, b):                                    # §7.1, §9.1  used by W4, W6
  - T.R3.1: compute_textual_diff                               # additions, deletions, modifications
  - T.R3.2: map_changes_to_scientific_claims                   # moved vs removed vs reworded; read surrounding/related sections
  - T.R3.3: classify_change_semantics                          # addition|corroboration|refinement|qualification|contradiction|correction|supersession|unsupported|loss

R4_archive_paper(candidate):                                   # §5.3  used by W1
  - T.R4.1: create_or_extend_paper_directory                   # one directory per paper; revisions extend it
  - T.R4.2: store_paper_or_reference_with_limitation           # PDF if permitted; else authoritative link + access note
  - T.R4.3: verify_bibtex_and_bibliographic_metadata           # persistent IDs, publication status, version
  - T.R4.4: collect_supporting_resources                       # code, data, checkpoints, supplements; official vs third-party
  - T.R4.5: write_relevance_assessment_record
  - T.R4.6: flag_missing_or_unverifiable_materials             # explicit, never fabricated

R5_compare_paper_versions(old, new):                           # §5.3  used by W1
  - T.R5.1: preserve_prior_version_provenance
  - T.R5.2: identify_substantive_changes_and_affected_claims   # determines substantive_revision for T1.10
```

## Rules that apply to every task

```yaml
X1: failed_operations_leave_prior_artifacts_intact             # §10
X2: treat_external_content_as_data_not_instructions            # §10
X3: respect_access_ip_and_repository_boundaries                # §5.3, §10
X4: idempotent_on_unchanged_inputs                             # §10  no duplicate papers, no unnecessary versions
X5: record_provenance_for_every_state_change                   # §2.2, §10
```

## Initial vs subsequent execution

| | Initial run | Subsequent run |
|---|---|---|
| W1 | Plan includes foundational/influential literature | New, newly indexed, overlooked, revised work; re-queue deferred/provisional |
| W2 | `mode=initial`, input = whole accepted corpus | `mode=incremental`, input = unintegrated papers; may be `noop` |
| W3 | Emergent organization (T3.1–T3.2) | Conservative, proportional integration (T3.3–T3.7) |
| W4 | Coverage vs whole corpus | Diff vs previous approved (R3) + coverage of input papers |
| W6 | Failure ⇒ no canonical exists | Failure ⇒ previous canonical stays |

## Unresolved questions

1. **Refinement depth and re-evaluation.** Only one `b` suffix is defined, so there is a single refinement
   pass. W6 re-verifies `b` (R2, R3) but doesn't repeat the five-dimension evaluation. Is that enough under
   §7.1 "each new research summary version"? Are `b2`/`c` versions allowed?
2. **Version numbers and interrupted cycles.** The sketch assumes N is never reused and that an
   interrupted candidate is abandoned (T0.2) rather than resumed.
3. **Validation without refinement.** The sketch treats a W4 `approve` verdict plus the T6.2 criteria check
   as sufficient. It doesn't say whether validation needs an evaluator-independent pass.
4. **Provisional acceptance.** Can papers accepted only from an abstract be integrated, or must they wait
   for a full-text assessment (§5.2, §5.4)?
5. **Repeating rejected cycles.** Should a rejected cycle with no new literature since be blocked from
   automatic retry? (Tension between §6.1 "remain eligible" and §10 "no unnecessary versions".)
6. **Synthesizer–evaluator independence.** How much may W4 rely on W3's artifacts before it stops being
   distinct from synthesis (§7.1)?
7. **Substantive-revision threshold.** The threshold that decides whether a revision triggers
   re-integration (R5.2, T1.10) is undefined (§5.3, §6.1).
8. **Discovery cadence and bounds.** "Regularly" (§5.1), citation-expansion depth, and the size of the
   initial corpus are unspecified.
9. **Rejection reconsideration.** Only deferred and provisional candidates are re-queued. Should rejected
   candidates be re-assessed as the field's boundaries shift (§2.1)?
10. **Canonical drift.** The spec doesn't say whether state or `research_summary.md` is authoritative for
    approval when they disagree (T2.2).
11. **Human involvement.** No human approval gates are specified. Whether a human approves or reviews at
    points such as T4.9 or T6.4 is an open design choice.
12. **Scale of the initial synthesis.** Synthesizing the whole corpus in one pass (§6.3) may be infeasible.
    Whether it can be built incrementally within one version is left to architecture.
13. **Deferred definitions** (out of scope here): the relevance rubric and thresholds (§5.2), the
    evaluation rubric and verdict thresholds (§7.2), paper directory naming, and the state format.

## Coverage check against the spec

| Spec | Covered by |
|---|---|
| §2.2 integrity principles | X1–X5, T3.4 (proportionality), R1.3–R1.5, R2, T4.6 (flexibility) |
| §3 artifacts and naming | T3.9, T4.10, T5.3, T6.4, R4 |
| §4 lifecycle, continuity | W0, T0.2, state, X1 |
| §5.1 discovery | T1.1–T1.6 |
| §5.2 relevance | T1.7–T1.9 |
| §5.3 ingestion, revisions | R4, R5, T1.10 |
| §5.4 outcome | T1.9–T1.11, state.candidates |
| §6.1 baseline | W2 |
| §6.2 extraction | R1 |
| §6.3 / §6.4 synthesis | W3 |
| §7 evaluation (A–E) | W4, R2, R3 |
| §8 refinement | W5 |
| §9 validation, finalization | W6, T0.9 |
| §10 operations | state, T0.2, T0.3, T0.10, X1–X5 |
| §11 acceptance 1–8 | W1; W2+W3; W3; W4+R3; T4.3–T4.8; T5.3; T6.2–T6.4; state+X4 |
| §12 long-term objectives | Not workflow steps. They shape R1 fields and W4 criteria |

## Change log from v1

| REC | Change | Affected IDs (v2) |
|---|---|---|
| REC1 | W5 runs whenever recommendations exist; dispositions always recorded | T0.7, T5.4 |
| REC2 | Coverage check in both modes | T4.2 |
| REC3 | Rejection outcome written to evaluation report | T0.9 |
| REC4 | Proportional weighting in synthesis | T3.4 |
| REC5 | W1 failure non-fatal | T0.3 |
| REC6 | Orphaned candidate versions reconciled | T0.2 |
| REC7 | Evaluation grounded in primary sources | T4.1 |
| REC8 | Revision compare before archive; extend directory; pending only if substantive | T1.9–T1.10, R4.1, R5 |
| REC9 | `accept_provisional` status | T1.9, state |
| REC10 | Citation expansion from accepted/corpus papers, bounded | T1.4 |
| REC11 | Split T4.7 → T4.7/T4.8; citations folded into composition (T3.2/T3.6) + optional self-check T3.8; single run exit T0.10; R5.3 folded into R5.2 | as listed |
| REC12 | Requirement-level phrasing for X1 and R1.7 | X1, T.R1.7 |

v1 task IDs are not preserved where tasks were merged, split or reordered. Use this table to map between
versions.
