# W4_evaluate_candidate — Workflow Description

Source: `WORKFLOW_SKETCH_v2.md` (W4, T4.1–T4.10; calls R2, R3); `SPECIFICATION.md` §7, §2.2.

## Purpose

Critically assess candidate N, independently of the synthesis that produced it. W4 judges the scientific
accuracy of its changes and the suitability of its conceptual structure, produces prioritized, actionable
recommendations, and reaches a verdict. W4 is the system's main quality gate. It must not merely rationalize
W3's decisions (§7.1).

Called by W0 (T0.6) after W3.

## Inputs

- `summary/research_summary_version<N>.md` (the candidate) and `mode`.
- In incremental mode, the previous approved summary (the baseline from W2).
- Primary sources: the input papers (and, in initial mode, the whole accepted corpus) from `papers/`.
- W3's synthesis notes and R1 extractions, as navigation aids only.

## Outputs

- `summary/evaluation_version<N>.md`, which contains:
  - the literature and summary versions reviewed;
  - in incremental mode, a diff with semantic classification of the changes (via R3);
  - coverage findings and claim and citation verification findings (via R2);
  - the five dimensions A–E;
  - consolidated, prioritized recommendations;
  - the verdict.
- `verdict ∈ {approve, refine, reject}` and the list of recommendations, returned to W0.
- `state.versions[N]` updated to evaluated.

## Preconditions

- The candidate file for N is complete (W3 succeeded).
- The primary sources for the input papers are accessible, or the limits of access are known.

## Steps

1. **T4.1 assemble_inputs_from_primary_sources** — W3 artifacts may guide navigation but are never evidence.
2. **R3_compare_summaries(previous_approved, candidate)** — Incremental mode only.
3. **T4.2 assess_coverage_of_input_set** — Against the whole corpus in initial mode; against the input papers in
   incremental mode.
4. **R2_verify_claims_and_citations(candidate)**.
5. **T4.3 assess_scientific_contribution** (§7.2-A) — Discoveries, methods and frameworks; incremental versus
   substantive advances; strength and limits of the evidence; implications.
6. **T4.4 assess_knowledge_placement** (§7.2-B) — Conceptual fit, terminology, redundancy, fragmentation. Name
   the passages to relocate, consolidate or connect.
7. **T4.5 assess_preservation_and_revision** (§7.2-C) — For each consequential change: the original claim, the
   revised or removed claim, the evidence, and whether the change is justified.
8. **T4.6 assess_summary_structure** (§7.2-D) — Use the structural limitation log. Never propose a new section
   for an isolated term or finding. Justify each proposed change and state its benefit.
9. **T4.7 assess_overall_quality** (§7.2-E).
10. **T4.8 consolidate_and_prioritize_recommendations** — Each recommendation names the affected content, the
    problem, the rationale and the intended fix, and is marked consequential or minor.
11. **T4.9 conclude_verdict** — `approve | refine | reject`. Thresholds are defined elsewhere.
12. **T4.10 write_evaluation_report**.

## Completion conditions

- **Successful:** The report is written with all required content and a verdict, and the verdict and
  recommendations are returned.
- **Unnecessary:** Not applicable. W4 is not called when `mode = noop`.
- **Unsuccessful:** No verdict can be reached (for example, the primary sources are inaccessible). No partial
  report may be presented as complete. The cycle ends `incomplete` and the candidate is never finalized.

## Constraints

- W4 is distinct from synthesis and grounded in the original literature (§7.1).
- Detect changes in meaning that a line-level diff would not show, examining related sections where needed (§7.1).
- Separate consequential scientific errors and omissions from issues of clarity or presentation (§7.2-E).
- Do not privilege the existing structure merely because it exists, but do not propose structure for isolated
  findings (§2.2, §7.2-D).
- The report must explain consequential changes well enough that the synthesis need not be repeated to
  understand them (§7.3).

## Ambiguities and inconsistencies (flagged, not resolved)

- **Degree of independence** (sketch Q6): how much W4 may rely on W3's notes and extractions is undefined beyond
  "navigation only".
- **`approve` with recommendations vs `refine`.** An `approve` verdict may still carry recommendations (which
  trigger W5). The boundary between "approve with minor recommendations" and "refine" is undefined.
- **Report layout.** W5 (T5.4) and W6 (T6.3) append to this report, but no layout is defined for those
  additions. Each workflow's contribution must remain identifiable.
- **Re-evaluation of `b`** (sketch Q1): W4 evaluates only `version<N>`. Whether §7.1's "each new research summary
  version" requires the five-dimension evaluation of `version<N>b` is open.
- **Rubric and verdict thresholds** (sketch Q13).
