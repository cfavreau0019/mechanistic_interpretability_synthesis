# R1_extract_paper_knowledge — Workflow Description

Source: `WORKFLOW_SKETCH_v2.md` (R1, T.R1.1–T.R1.7); `SPECIFICATION.md` §6.2, §2.2, §12.

## Purpose

Produce a critical, faithful and reusable account of one paper version's scientific contributions: what was
studied, what was found and under what conditions, how strong the evidence is, what is demonstrated versus
interpreted, and where the limits lie. R1 retains enough source information for synthesis and later
verification (§6.2), so downstream workflows need not re-read the paper for every judgment.

Called by W3 for each paper in `input_set`. W4 may consult its output as a navigation aid.

## Inputs

- One accepted paper version from `papers/`: the full text where available, otherwise the available material.
- Its relevance assessment, including whether it is provisional.
- Any retained extraction for the same paper version (`state.extractions`).

## Outputs

- An extraction for the paper version, containing:
  - the research context (questions, assumptions, models and checkpoints, datasets, tasks, methods);
  - findings with their conditions and source locators;
  - the evidence type and strength of each finding;
  - which findings are demonstrated and which are interpreted;
  - limitations, negative results, confounds, alternative explanations and bounds on generalization;
  - relations to prior literature.
- The extraction, retained and keyed to the paper version (T.R1.7).

## Preconditions

- The paper is accepted and archived.

## Steps

1. If a retained extraction exists for this exact paper version, return it.
2. **T.R1.1 extract_research_context**.
3. **T.R1.2 extract_findings_with_conditions_and_locators** — Empirical, methodological and theoretical findings,
   and quantitative results with the conditions under which they were obtained.
4. **T.R1.3 classify_evidence_type_and_strength** — `observational | decodable | intervention | necessity |
   sufficiency | circuit-level | replicated`.
5. **T.R1.4 separate_demonstrated_from_interpreted**.
6. **T.R1.5 record_limitations_and_generalization_bounds**.
7. **T.R1.6 record_relations_to_prior_literature**.
8. **T.R1.7 retain_extraction_for_reuse**.

## Completion conditions

- **Successful:** An extraction covering the paper's substantive contributions is produced and retained.
- **Unnecessary:** A retained extraction exists for the same paper version. It is reused.
- **Unsuccessful:** The paper content cannot be accessed or processed. The failure is reported to W3. No
  extraction is fabricated from the title or reputation.

## Constraints

- Represent findings, methods, conditions and conclusions faithfully. No invented numbers or claims (§2.2).
- The evidence classes are not interchangeable. The presence of a representation does not show causal reliance;
  an intervention effect does not show a complete mechanism (§6.2).
- Critically assess the evidence rather than restating the authors' conclusions (§2.2).
- A revised paper version gets its own extraction. Reuse is valid only for an identical version.

## Ambiguities and inconsistencies (flagged, not resolved)

- **The evidence classes overlap.** `replicated` (and arguably `circuit-level`) is not exclusive of the other
  classes: an intervention result may also be replicated. The sketch lists them as one enumeration. Whether a
  finding may carry several classes is unstated.
- **Extraction from incomplete material.** For provisionally accepted papers (abstract only), the sketch does not
  say whether R1 runs, or whether its output must be marked provisional (sketch Q4; §5.2 requires this for
  relevance assessments).
- **Retention is an assumption** (`[A]` in the sketch), derived from §6.2's "sufficient source information shall
  be retained".
