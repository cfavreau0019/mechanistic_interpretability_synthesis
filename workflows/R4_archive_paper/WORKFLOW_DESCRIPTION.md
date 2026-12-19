# R4_archive_paper — Workflow Description

Source: `WORKFLOW_SKETCH_v2.md` (R4, T.R4.1–T.R4.6); `SPECIFICATION.md` §3.1, §5.3, §10.

## Purpose

Archive an accepted paper in the corpus with its verified bibliographic record, its relevance assessment and
its supporting resources. Where materials cannot be stored, record their authoritative references and the
access limitations. R4 gives every corpus entry a stable, honest and self-describing home, which W3, W4 and R2
rely on.

Called by W1 for each candidate accepted (including provisionally). For revised versions, R5 runs first.

## Inputs

- The accepted candidate: resolved identity, version, and identity class (`new` or `revised_version`).
- The full text, if acquired and permitted (T1.7), or the authoritative reference and access limitation.
- The relevance assessment (T1.8) and the status (T1.9).
- For revisions, R5's output (prior-version provenance and substantive changes).

## Outputs

- A dedicated directory under `papers/` for the work, newly created or extended for a revision. It contains,
  where available and permitted:
  - the paper (preferably as a PDF) or its authoritative link with an access note;
  - a verified BibTeX entry and bibliographic metadata (persistent identifiers, publication status, version);
  - the relevance assessment record;
  - links to code, datasets, checkpoints and supplements, each labelled official or third-party;
  - explicit flags for missing or unverifiable materials.
- The `state.papers` entry: archive location, versions, revision links.

## Preconditions

- The candidate's status is `accept` or `accept_provisional`.
- For a `revised_version`, R5 has completed.

## Steps

1. **T.R4.1 create_or_extend_paper_directory** — One directory per work. A revision extends the existing
   directory and does not replace it.
2. **T.R4.2 store_paper_or_reference_with_limitation**.
3. **T.R4.3 verify_bibtex_and_bibliographic_metadata**.
4. **T.R4.4 collect_supporting_resources** — Distinguish official from third-party resources.
5. **T.R4.5 write_relevance_assessment_record**.
6. **T.R4.6 flag_missing_or_unverifiable_materials**.

## Completion conditions

- **Successful:** The directory contains every available, permitted item and an explicit flag for each missing
  one, and `state.papers` points to it.
- **Unnecessary:** Not applicable. W1 skips known, unchanged works before R4.
- **Unsuccessful:** Archiving fails. No partially written directory may be recorded as a complete archive (X1),
  and the candidate is not left recorded as accepted with no archive.

## Constraints

- Never fabricate BibTeX, identifiers, links or materials. Unverifiable items are flagged (§5.3).
- Store files only where access and redistribution rights permit. Otherwise, keep the reference and the
  limitation (§5.3, X3).
- Revisions preserve earlier versions and their provenance and never overwrite them (§5.3).
- Supporting resources must be associated with the correct paper (§5.3).
- Repeating the operation for an already archived work creates no duplicates (X4).

## Ambiguities and inconsistencies (flagged, not resolved)

- **What "verified" means.** The standard for a "verified BibTeX citation" (for example, against which
  authority) is not defined.
- **Directory naming and layout** are deferred (sketch Q13).
- **Provisional papers.** It is unspecified whether a provisionally accepted paper's archive must state its
  provisional status, and whether it is re-archived after a later full-text assessment.
