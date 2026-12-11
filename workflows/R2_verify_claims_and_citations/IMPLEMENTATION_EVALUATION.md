# R2_verify_claims_and_citations — Implementation Evaluation

| Criterion | Status | Evidence |
|---|---|---|
| R2-AC1 Fabricated or dangling citations | Verified | `test_seeded_defects` (non-existent key), `test_rejected_paper_citation_is_dangling`. The preamble bug was caught live in the cycle test. |
| R2-AC2 Misattribution | Not verified | Depends on a live judgment. Seeded test: a real citation on an unrelated claim. |
| R2-AC3 Overstatement | Structural | The flow is verified (an `overstated` verdict becomes a finding, `test_seeded_defects`). Detection quality is not verified live. |
| R2-AC4 Missing citations | Structural | Heuristic pre-filter plus LLM confirmation. Live precision and recall not measured. |
| R2-AC5 Low false positives | Partly verified | A definitional sentence ("Interpretability is a field.") is not flagged (`test_seeded_defects`). Live rate not measured. |
| R2-AC6 Locatable, explained | Verified | Each finding carries section, claim, paper and problem. |
| R2-AC7 Coverage and honesty | Verified | `test_unchecked_listed_when_no_material`. `unverifiable` verdicts go to "unchecked". |
| R2-AC8 Read-only | Verified | R2 has no write path (code inspection); its tests check only returned reports. |

## Limitations

- Sentence splitting is heuristic. A claim split across sentences ("X was found. This holds only in Y.") is
  checked sentence by sentence.
