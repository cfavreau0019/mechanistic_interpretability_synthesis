# W4_evaluate_candidate — Implementation Evaluation

| Criterion | Status | Evidence |
|---|---|---|
| W4-AC1 Report identifiable | Verified | Cycle tests: the report names the candidate, mode, baseline and each reviewed paper. |
| W4-AC2 Five substantive dimensions | Structural | All five headings are always present (`test_initial_cycle...`). Substance needs live review. |
| W4-AC3 Diff in incremental mode | Verified | `test_incremental_refine...` asserts the comparison section; R3 tests cover the classification mechanics. |
| W4-AC4 Seeded defects detected | Partly verified | Deterministic parts: a fabricated citation (`R2Tests.test_seeded_defects`) and a never-cited input paper (coverage) always become consequential recommendations, and consolidation cannot drop them (code path in `consolidate`). Deleted claims, removed qualifications, causal overstatement and misplacement depend on live R3/R2/dimension judgments, so they are **not verified**. Method: a seeded candidate with one instance of each defect, 3 runs, report the detection rate. |
| W4-AC5 Preservation analysis concrete | Structural | The schema forces original / revised / evidence / judgment rows. |
| W4-AC6 Disciplined structural proposals | Not verified | Needs live test (a single new term should not yield a new section). |
| W4-AC7 Actionable, prioritised | Verified (structure) | Every recommendation has affected content, problem, rationale, fix and severity. Consequential ones are sorted first. |
| W4-AC8 Verdict consistent | Verified | `W4GuardTests.test_guard` |
| W4-AC9 Independence | Structural | W3's notes are given only to dimension D and labelled navigation-only. Claim checks use full texts. |

## Limitations

- **Cost.** About 7 LLM calls plus R2/R3 calls per evaluation, each with the full candidate. Combining
  dimensions may be cheaper but is untested.
- **Coverage judgments use abstracts**, so contributions absent from an abstract can be missed there.
