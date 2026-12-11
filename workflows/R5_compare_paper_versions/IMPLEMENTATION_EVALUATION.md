# R5_compare_paper_versions — Implementation Evaluation

| Criterion | Status | Evidence |
|---|---|---|
| R5-AC1 Provenance preserved | Verified | `test_revision_reintegrated_only_if_substantive` (both versions in metadata, `revision_of: v1`). |
| R5-AC2 Substantive changes detected | Not verified | Needs live pairs of real arXiv versions with known result changes. |
| R5-AC3 Editorial changes not escalated | Not verified | Needs live pairs (e.g. camera-ready reformatting). |
| R5-AC4 Changes itemised | Structural | The schema requires kind, affected claim and both locations. |
| R5-AC5 Uncomparable handled honestly | Verified | `test_r5_uncomparable_is_substantive` (`comparable=false`, no changes asserted). |

## Limitations

- Comparing two full PDFs per revision is expensive for long papers. An abstract-and-comment pre-check could
  skip obviously editorial revisions; this was not added before measurement shows it is needed.
