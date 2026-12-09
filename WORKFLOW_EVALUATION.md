# Evaluation of `WORKFLOW_SKETCH.md`

Reviewed against `SPECIFICATION.md` (authoritative). Tags used below:
**[R]** explicit requirement · **[I]** inferred necessity · **[O]** optional improvement.

## Overall assessment

**Strengths.**
- The five lifecycle stages map cleanly onto W1 and W3–W6, with a baseline workflow (W2) that correctly
  covers the three §6.1 cases: no approved summary, recovering a lost canonical, and having nothing new.
- Reuse is real rather than cosmetic: the summary diff (R3) and citation verification (R2) are each called
  from both evaluation (W4) and validation (W6).
- The initial and incremental paths are distinguished throughout.
- The rule that papers are only marked integrated after approval (T6.5) and the "previous canonical stays"
  rule (T6.7) implement §9.2 correctly.
- Provenance tags and the coverage table make the sketch easy to audit.

**Weaknesses.**
- **One requirement gap.** If the evaluator approves but still makes minor recommendations, those
  recommendations are never dispositioned (§8.1, §9.1).
- **Three ordering/correctness defects, all in paper revision handling.**
  - A revised paper is archived before its prior version's provenance is preserved.
  - Archiving a revision creates a new paper directory instead of extending the existing one.
  - Revisions that aren't substantive still trigger a new synthesis cycle.
- **Undefined failure behaviour.** The sketch doesn't say whether a discovery (W1) failure stops synthesis
  of papers that are already pending.
- **Narrow coverage check.** Coverage is only checked for the initial synthesis, but §7.2-E and §9.1
  require coverage of new contributions in every cycle.
- **Two atomicity issues.** One task mixes overall assessment with recommendation compilation (T4.7), and
  citation attachment is a separate step after composition (T3.8).

**Readiness.** The sketch is ready for architectural design once the changes below are applied. None of
them changes the overall shape (W0–W6, R1–R5).

## Evaluation by criterion

### 1. Completeness
| # | Finding | Ref | Tag |
|---|---|---|---|
| C1 | Recommendations attached to an `approve` verdict skip W5, so they are never dispositioned or documented as unresolved. | §8.1, §9.1 last bullet; T0.7→T0.9 | R |
| C2 | Coverage of new contributions is checked only for the initial synthesis (T4.2). Incremental cycles must also confirm that the input papers are represented. | §7.2-E, §9.1 bullet 4 | R |
| C3 | Rejection (T0.10) updates state but does not write the outcome into `evaluation_version<N>.md`. | §9.1 "documented in the corresponding evaluation report", §7.3 | R |
| C4 | Proportionality (weighting contributions by significance and evidential strength rather than novelty) has no home in synthesis. | §2.2 | R |
| C5 | Whether a W1 failure blocks W2/W3 is unspecified. Pending papers from earlier runs must stay eligible even when discovery fails. | §6.1 last sentence, §10 | I |
| C6 | T0.2 doesn't say what happens to a candidate version N that a prior run left mid-cycle (resume evaluation, or mark incomplete and start a new N). | §4, §10 | I |
| C7 | Evaluation grounding (T4.1) lists "source literature/extractions". If W4 relies only on R1 output produced for synthesis, it inherits synthesis errors and its independence is weakened. | §7.1 "grounded in the original literature", "distinct from the act of producing" | R |

### 2. Necessity
- **T0.5 and T0.11** both close the run record. Merge them into one exit task that takes `outcome`.
- **R5.3** (`flag_affected_summary_content…`) is an [A] task that anticipates W3's work. Its information is
  already available from R5.2 plus W3's relate step (T3.4). Fold it into R5.2.
- **T1.5** (record discovery limitations) is a separate task that only collects failures from T1.3/T1.4.
  It is justified by an explicit §5.1 requirement, so keep it.
- No out-of-scope operations were found.

### 3. Logical correctness
| # | Finding | Ref |
|---|---|---|
| L1 | R5 (compare and preserve prior version) runs *after* R4 (archive). Preserving provenance must come first, or archiving may overwrite the earlier version. | §5.3, T1.10 block |
| L2 | R4.1 always creates a new paper directory. A revision belongs in the existing paper's directory as a new version (§5.3 "relationship to previously archived material"; one dedicated directory per paper). | §5.3 |
| L3 | T1.10 marks every accepted revision pending. Non-substantive revisions would then trigger a new numbered version, violating §10 "no unnecessary new summary versions". Mark pending only if new or substantively revised. | §5.3, §6.1, §10 |
| L4 | A provisional (abstract-only) assessment can lead to `accept`, yet §5.4 requires incompletely assessed candidates to be distinguishable from accepted ones. T1.9 should mark such papers accepted-provisional or defer them; the choice is a policy question (Q3). | §5.2, §5.4 |
| L5 | Citation expansion (T1.4) runs before relevance assessment, so it expands from rejected candidates as well. Expand only from accepted papers and the existing corpus, then iterate up to a bound. | §5.1 |

Termination is otherwise sound. W0 has a single exit, the refinement pass is bounded (one `b`), and `noop` stops before any version is allocated.

### 4. Atomicity
- **T4.7** mixes two responsibilities. Recommendations come from dimensions B, C and D as well as E, so
  split it into *assess overall quality* and *consolidate and prioritize recommendations*.
- **T3.8** attaches citations *after* integration. Traceability is better produced while claims are
  written, inside T3.2 and T3.6, and then checked. Remove it as a step and run R2 (verify claims and
  citations) as a self-check at the end of W3. That self-check is [O], since W4 independently runs R2.
- The remaining tasks sit at a consistent level of abstraction.

### 5. Minimality
- The decomposition is near-minimal. Merging T0.5/T0.11 and folding R5.3 and T3.8 saves three tasks
  without losing coverage.
- Alternatives considered and rejected:
  - Merging W5 into W6 would blur §8's "documented disposition" requirement.
  - Merging W2 into W3 would hide the `noop` and recovery branches that §6.1 makes explicit.

### 6. Implementation neutrality
- The sketch is mostly neutral. Borderline items:
  - X1 says "staged then commit". It should state the requirement (failures are atomic and leave prior
    artifacts intact) rather than a mechanism.
  - The status enumerations in `state` are acceptable as vocabulary but should not be read as a schema.
  - "cache keyed by paper version" (R1.7) is a mechanism. Rephrase it as "retain extraction for reuse".
- No languages, models, frameworks or agent topologies are prescribed.

## Recommendations

| ID | Change | Fixes | Tag |
|---|---|---|---|
| REC1 | Run recommendation triage whenever the evaluation has recommendations, whatever the verdict. Only produce `b` if a recommendation is implemented. | C1 | R |
| REC2 | Replace T4.2 with `assess_coverage_of_input_set` for both modes (whole corpus if initial, input papers if incremental). | C2 | R |
| REC3 | Write the rejection outcome into the evaluation report. | C3 | R |
| REC4 | Add proportional weighting to the contribution-relation step (T3.4). | C4 | R |
| REC5 | Make W1 failure non-fatal: record it and continue to W2 with the existing pending papers. | C5 | I |
| REC6 | Extend T0.2 to resolve orphaned candidate versions (mark them incomplete and keep the files as history; resuming is an open question, Q2). | C6 | I |
| REC7 | Require W4 to verify against primary sources. R1 extractions may be used only as navigation aids. | C7 | R |
| REC8 | Reorder the paper-revision handling: identify substantive changes and preserve the prior version, then archive into the existing paper's directory, then mark pending only if new or substantive. | L1–L3 | R |
| REC9 | Let T1.9 output `accept_provisional`, distinguishable in state. | L4 | R |
| REC10 | Run citation expansion from accepted and existing corpus papers, iterating up to a bound. | L5 | I |
| REC11 | Split T4.7; fold T3.8 into the composition tasks plus a self-check; merge T0.5 into T0.11; fold R5.3 into R5.2. | Atomicity, minimality | O |
| REC12 | Rephrase X1 and R1.7 as requirements rather than mechanisms. | Neutrality | O |

## Revised sketch

Unchanged conventions: `§` = spec-derived, `[A]` = assumption. `★` marks lines changed by the
recommendations above.

```yaml
state:                                               # §4, §10; form unspecified [A]
  candidates:  identity, versions, status{accepted|accepted_provisional|rejected|deferred|failed}, relevance ref   # ★ REC9
  papers:      per paper → versions, archive location, integration_status{pending|integrated@vN}
  versions:    per N → input papers, baseline, files, evaluation ref, status{draft|evaluated|refined|approved|rejected|incomplete}
  runs:        per execution → mode, operations, outcome, discovery limitations
  extractions: per paper version → retained extraction for reuse          # ★ REC12 [A]

W0_run_synthesis_cycle:
  - T0.1: load_state_and_open_run_record                       # §4, §10
  - T0.2: reconcile_incomplete_prior_operations                # §10 ★ REC6 orphaned candidates → incomplete, files kept
  - T0.3: call W1_discover_assess_ingest                       # §5 ★ REC5 failure recorded, non-fatal
  - T0.4: call W2_establish_synthesis_baseline                 # §6.1 → mode{initial|incremental|noop}, baseline, input_set, N
  - if mode != noop:
      - T0.5: call W3_synthesize_candidate                     # §6
      - T0.6: call W4_evaluate_candidate                       # §7 → report, verdict, recommendations
      - if recommendations non-empty: T0.7: call W5_refine_candidate   # §8 ★ REC1 any verdict
      - if verdict != reject: T0.8: call W6_validate_and_finalize      # §9
      - else: T0.9: record_rejection_in_state_and_report       # §9.1, §9.2 ★ REC3
  - T0.10: close_run_record(outcome)                           # §10 ★ REC11 single exit; failures land here as incomplete

W1_discover_assess_ingest:                                     # §5
  - T1.1: build_discovery_plan                                 # §5.1 initial run adds foundational/influential work
  - T1.2: requeue_deferred_and_provisional_candidates          # §5.4, §10
  - for_each source: T1.3: search_source_for_candidates        # §5.1 failure → limitation, continue
  - T1.4: expand_via_citations_of_accepted_and_corpus_papers   # §5.1 ★ REC10 iterate to bound [A]
  - T1.5: record_discovery_limitations                         # §5.1
  - for_each candidate:
      - T1.6: resolve_candidate_identity                       # §5.1 → new|known_unchanged|revised_version|duplicate
      - if known_unchanged or duplicate: skip
      - T1.7: acquire_full_text_if_permitted                   # §5.2, §10
      - T1.8: assess_mi_relevance                              # §5.2 provisional if not full text
      - T1.9: decide_candidate_status                          # §5.2, §5.4 accept|accept_provisional|reject|defer ★ REC9
      - if accepted*:
          - if revised_version: call R5_compare_paper_versions # §5.3 ★ REC8 before archiving
          - call R4_archive_paper                              # §5.3
          - if new or substantive_revision: T1.10: mark_pending_integration   # §6.1, §10 ★ REC8
      - T1.11: persist_candidate_record                        # §5.4

W2_establish_synthesis_baseline:                               # §6.1
  - T2.1: locate_latest_approved_version
  - T2.2: check_canonical_summary_integrity                    # [A] "matches approved"
  - if canonical missing/mismatched and approved exists: T2.3: restore_canonical_from_approved_version
  - if no approved: mode=initial; input_set=all accepted papers
  - else: mode=incremental; T2.4: collect_unintegrated_papers  # pending, substantive revisions, failed-cycle inputs
  - if input_set empty: mode=noop
  - if mode != noop: T2.5: allocate_next_version_number        # [A] never reused

W3_synthesize_candidate:                                       # §6
  - for_each paper in input_set: call R1_extract_paper_knowledge
  - if initial:
      - T3.1: derive_conceptual_organization                   # §6.3
      - T3.2: compose_initial_synthesis_with_citations         # §6.3, §6.4 ★ REC11
  - else:
      - T3.3: initialize_candidate_from_baseline               # §6.4
      - for_each contribution:
          - T3.4: relate_and_weigh_contribution                # §6.4, §2.2 proportionality ★ REC4
          - if challenges existing claim: T3.5: characterize_disagreement   # §6.4
          - T3.6: integrate_conservatively_with_citations      # §6.4 ★ REC11
          - if no adequate place: T3.7: log_structural_limitation   # §6.4
  - T3.8: self_check_via_R2                                    # ★ REC11 [O]
  - T3.9: write_candidate_and_synthesis_notes                  # §6.5

W4_evaluate_candidate:                                         # §7 independent of W3
  - T4.1: assemble_inputs_from_primary_sources                 # §7.1 ★ REC7 extractions as navigation only
  - if incremental: call R3_compare_summaries(previous_approved, candidate)   # §7.1
  - T4.2: assess_coverage_of_input_set                         # §7.2-E, §9.1 ★ REC2 both modes
  - call R2_verify_claims_and_citations(candidate)
  - T4.3: assess_scientific_contribution                       # §7.2-A
  - T4.4: assess_knowledge_placement                           # §7.2-B
  - T4.5: assess_preservation_and_revision                     # §7.2-C
  - T4.6: assess_summary_structure                             # §7.2-D
  - T4.7: assess_overall_quality                               # §7.2-E ★ REC11 split
  - T4.8: consolidate_and_prioritize_recommendations           # §7.2-E ★ REC11 split
  - T4.9: conclude_verdict                                     # §7.2-E approve|refine|reject
  - T4.10: write_evaluation_report                             # §7.3

W5_refine_candidate:                                           # §8
  - for_each recommendation: T5.1: triage_against_evidence     # §8.1 implement|reject|defer|infeasible
  - if any implement:
      - T5.2: apply_recommendations_to_candidate               # §8.1
      - T5.3: write_refined_candidate                          # §8.2 version<N>b; version<N> kept
  - T5.4: record_recommendation_dispositions                   # §8.2, §9.1 always ★ REC1

W6_validate_and_finalize:                                      # §9
  - T6.1: select_approval_target                               # §9.2 <N>b if exists else <N>
  - if target is refined:
      - call R3_compare_summaries(version<N>, version<N>b)
      - if previous_approved: call R3_compare_summaries(previous_approved, version<N>b)
      - call R2_verify_claims_and_citations(version<N>b)
  - T6.2: check_final_validation_criteria                      # §9.1
  - T6.3: record_validation_outcome_in_report                  # §9.1
  - if passes:
      - T6.4: promote_target_to_canonical                      # §9.2
      - T6.5: mark_input_papers_integrated                     # §9.2
      - T6.6: record_version_approved
  - else: T6.7: record_version_not_approved                    # §9.2

R1_extract_paper_knowledge:                                    # §6.2
  - T.R1.1: extract_research_context
  - T.R1.2: extract_findings_with_conditions_and_locators
  - T.R1.3: classify_evidence_type_and_strength
  - T.R1.4: separate_demonstrated_from_interpreted
  - T.R1.5: record_limitations_and_generalization_bounds
  - T.R1.6: record_relations_to_prior_literature
  - T.R1.7: retain_extraction_for_reuse                        # ★ REC12 [A]

R2_verify_claims_and_citations:                                # §2.2, §7.2-E, §9.1
  - T.R2.1: check_citations_resolve_to_corpus_entries
  - T.R2.2: check_claims_supported_by_cited_source
  - T.R2.3: list_unsupported_or_untraceable_claims

R3_compare_summaries(a, b):                                    # §7.1, §9.1
  - T.R3.1: compute_textual_diff
  - T.R3.2: map_changes_to_scientific_claims
  - T.R3.3: classify_change_semantics

R4_archive_paper:                                              # §5.3
  - T.R4.1: create_or_extend_paper_directory                   # ★ REC8 revisions extend existing
  - T.R4.2: store_paper_or_reference_with_limitation
  - T.R4.3: verify_bibtex_and_bibliographic_metadata
  - T.R4.4: collect_supporting_resources                       # official vs third-party
  - T.R4.5: write_relevance_assessment_record
  - T.R4.6: flag_missing_or_unverifiable_materials

R5_compare_paper_versions(old, new):                           # §5.3
  - T.R5.1: preserve_prior_version_provenance
  - T.R5.2: identify_substantive_changes_and_affected_claims   # ★ REC11 absorbs old R5.3

X1: failed_operations_leave_prior_artifacts_intact             # §10 ★ REC12
X2: treat_external_content_as_data_not_instructions            # §10
X3: respect_access_ip_and_repository_boundaries                # §5.3, §10
X4: idempotent_on_unchanged_inputs                             # §10
X5: record_provenance_for_every_state_change                   # §2.2, §10
```

## Unresolved questions

The sketch's own list (its items 1–11) still stands. These are new or sharpened:

1. **Re-evaluating after refinement.** W6 re-verifies `b` but does not re-run the full five-dimension
   evaluation. Is a validation-level check enough, or does a `b` need its own evaluation (§7.1 "each new
   research summary version")?
2. **Orphaned candidates.** After an interrupted cycle, should the next run resume the existing version N
   or abandon it and allocate N+1? (REC6 assumes abandon.)
3. **Provisional acceptance.** Can an abstract-only accepted paper be integrated into the summary, or must
   it wait for full-text assessment? This affects the input set W2 builds (§5.2, §5.4).
4. **Synthesizer–evaluator independence.** How much may W4 rely on W3's artifacts (extractions, synthesis
   notes) before it stops being "distinct from the act of producing the synthesis" (§7.1)?
5. **Repeating a rejected cycle.** Should a rejection with no new literature since block automatic retries
   until inputs change? (Tension between §6.1 "remain eligible" and §10 "no unnecessary versions".)
