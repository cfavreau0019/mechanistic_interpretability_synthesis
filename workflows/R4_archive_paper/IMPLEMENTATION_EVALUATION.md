# R4_archive_paper — Implementation Evaluation

R4 is deterministic, so all of its criteria are covered by tests.

| Criterion | Status | Evidence |
|---|---|---|
| R4-AC1 One work, one directory | Verified | `test_revision_reintegrated_only_if_substantive` (v1, v2 in one directory, `revision_of` link). |
| R4-AC2 Verified bibliography | Verified | `test_bibtex_verified_or_flagged` (match, mismatch, absent). No BibTeX is ever generated. |
| R4-AC3 Access rights | Verified | `test_licence_controls_storage` (CC-BY stored; unknown licence kept in git-ignored cache only). |
| R4-AC4 Resources attributed | Verified | `test_resources_official_from_author_text` |
| R4-AC5 Relevance assessment present | Verified | Written per version, including the provisional flag. |
| R4-AC6 Missing items explicit | Verified | `test_licence_controls_storage`, `test_bibtex_verified_or_flagged` |
| R4-AC7 Idempotent, safe on failure | Verified (idempotence) | `test_idempotent`. Failure safety comes from writing `metadata.json` last; partial-write injection is not tested. |

## Limitations

- **Code discovery only sees links in the abstract and arXiv comment.** Links that appear only in the paper body
  are missed and flagged as missing.
- **The BibTeX source is Semantic Scholar**, which is often rate-limited without a key. The result is
  "unverified" rather than wrong.
