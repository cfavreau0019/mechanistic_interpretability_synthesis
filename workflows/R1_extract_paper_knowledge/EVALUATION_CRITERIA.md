# R1_extract_paper_knowledge — Evaluation Criteria

Assess the extractions on a sample of papers that differ in type (circuit study, method paper, theory paper,
negative result, dataset or benchmark paper) by comparing each extraction with its source.

## Mandatory acceptance criteria

**R1-AC1 Faithfulness.** Every finding, quantitative result and methodological detail in the extraction can be
located in the paper. Spot-checked numbers match exactly, with their units and conditions.

**R1-AC2 Conditions travel with results.** Each quantitative or empirical finding states the model or
checkpoint, data or task, and method under which it was obtained.

**R1-AC3 Locators.** Each consequential finding has a section, figure, table or experiment locator wherever the
source permits.

**R1-AC4 Evidence is classified correctly.** For a probing-only result, the classification is decodable or
observational, not causal. For an ablation result, it is intervention or necessity, not sufficiency or a full
circuit. The classification matches what the experiment actually establishes, not the authors' framing.

**R1-AC5 Demonstrated vs interpreted.** Claims that go beyond the experiments (for example, "the model
implements algorithm A" supported only by partial patching) are marked as interpretation.

**R1-AC6 Limitations are captured.** The authors' stated limitations and negative results appear, together with
evident confounds or alternative explanations, and the bounds on generalization are explicit.

**R1-AC7 Reuse is keyed to the version.** An unchanged paper version is not re-extracted. A revised version gets
a new extraction, and the prior one is retained.

**R1-AC8 Failure is not fabricated.** When the text is unavailable, R1 reports the failure (or a clearly marked
partial result) rather than an extraction inferred from the title or abstract presented as complete.

## Qualitative dimensions

- **Critical insight:** the extraction points out weaknesses or alternative readings that a careful reviewer
  would raise.
- **Usefulness downstream:** W3 can integrate from the extraction, and W4 or R2 can verify from it, without
  re-reading the whole paper for routine checks.
- **Compactness:** it carries the paper's substance without paraphrasing the whole paper.
- **Relational value:** links to prior literature identify specific corroborations, extensions or conflicts, not
  just citations.
