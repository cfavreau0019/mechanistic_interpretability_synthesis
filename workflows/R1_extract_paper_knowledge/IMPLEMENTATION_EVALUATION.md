# R1_extract_paper_knowledge — Implementation Evaluation

| Criterion | Status | Evidence |
|---|---|---|
| R1-AC1 Faithfulness | Not verified | Method: 5 papers of different types, spot-check 10 findings and all numbers each against the PDF. |
| R1-AC2 Conditions with results | Structural | `conditions` is a required field of every finding. |
| R1-AC3 Locators | Structural | `locator` is required. The prompt allows an empty value only when it is truly impossible. |
| R1-AC4 Evidence classified correctly | Not verified | Live test with a probing-only paper and an ablation-only paper. |
| R1-AC5 Demonstrated vs interpreted | Structural | Required `status` field. Abstract-only extractions default to `interpreted`. |
| R1-AC6 Limitations captured | Structural | Required fields for limitations, negative results, alternative explanations and generalisation bounds. |
| R1-AC7 Reuse keyed to version | Verified | `test_extraction_reused_for_same_version`. A different version has a different key. |
| R1-AC8 No fabricated extraction | Verified | `test_extraction_without_text_fails_honestly`. Abstract-only extractions are marked `partial`. |
