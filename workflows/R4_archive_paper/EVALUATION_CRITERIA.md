# R4_archive_paper — Evaluation Criteria

## Mandatory acceptance criteria

**R4-AC1 One work, one directory.** Each accepted work has exactly one directory under `papers/`. Archiving a
revision extends that directory, and both versions remain present and distinguishable.

**R4-AC2 Bibliographic records are verified.** The BibTeX entry and metadata match an authoritative source
(title, authors, venue or status, year, persistent identifiers). Spot-checks find no invented fields. Fields that
cannot be verified are flagged, not guessed.

**R4-AC3 Access rights are respected.** For an openly licensed paper, the file is stored. For a restricted
paper, only the authoritative link and an access note are stored. No restricted file appears in the repository.

**R4-AC4 Resources are attributed correctly.** Each linked code repository, dataset, checkpoint or supplement
belongs to this paper and is labelled official or third-party correctly. Resources of similarly named papers
are not attached.

**R4-AC5 The relevance assessment is present.** The full T1.8 record, including its provisional flag, is in the
directory.

**R4-AC6 Missing items are explicit.** Every standard material that is absent (PDF, BibTeX, code, data) has an
explicit flag with a reason. A reader never has to infer absence from silence.

**R4-AC7 Idempotent and safe on failure.** Re-running on the same work changes nothing. An injected failure
partway through leaves no directory that `state` records as a complete archive.

## Qualitative dimensions

- **Completeness of resource discovery:** official code and data that exist are found.
- **Self-description:** a human or downstream workflow can understand the entry's identity, version history and
  limitations from the directory alone.
- **Economy:** nothing irrelevant or redundant is stored.
