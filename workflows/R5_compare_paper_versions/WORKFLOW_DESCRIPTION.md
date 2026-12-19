# R5_compare_paper_versions — Workflow Description

Source: `WORKFLOW_SKETCH_v2.md` (R5, T.R5.1–T.R5.2); `SPECIFICATION.md` §5.1, §5.3, §6.1.

## Purpose

When a new version of an archived paper is found, preserve the provenance of the earlier version and decide
whether the revision is substantive: whether it changes claims, results or methods in ways that may affect the
synthesis. That decision determines whether the paper re-enters the integration queue (T1.10), so revisions
neither silently replace the scientific record nor trigger unnecessary re-synthesis.

Called by W1 for each candidate resolved as `revised_version` and accepted, before R4 archives it.

## Inputs

- The archived earlier version (materials in `papers/`, its `state.papers` entry and its retained extraction, if any).
- The newly discovered version (its full text if permitted, otherwise its metadata or change notes).

## Outputs

- The earlier version's provenance, recorded and linked to the new version (T.R5.1).
- A list of substantive changes and the claims they affect (T.R5.2).
- A `substantive_revision` determination, consumed by W1 (T1.10).

## Preconditions

- T1.6 resolved the candidate as a `revised_version` of an archived work, and T1.9 accepted it.

## Steps

1. **T.R5.1 preserve_prior_version_provenance**.
2. **T.R5.2 identify_substantive_changes_and_affected_claims** — Determines `substantive_revision`.

## Completion conditions

- **Successful:** Provenance is recorded and a determination is made, with the changes supporting it.
- **Unnecessary:** Not applicable. Known, unchanged works are skipped before R5.
- **Unsuccessful:** The versions cannot be compared (for example, the new full text is inaccessible). The
  limitation is recorded, and the earlier version and its integration status remain unchanged. The sketch does
  not say whether such a revision is treated as substantive (see below).

## Constraints

- Revisions never silently replace the scientific record (§5.3).
- Changes to results, claims, evidence, methods or conclusions count as potentially substantive. Editorial
  changes do not (§5.3, §6.1).
- No change may be asserted without a basis in the compared material (§2.2).

## Ambiguities and inconsistencies (flagged, not resolved)

- **Threshold for "substantive"** (sketch Q7) is undefined.
- **Scope of "affected claims".** It is unclear whether R5 identifies only the claims changed within the paper,
  or also the passages of the current summary that rely on them. The latter would help W3 and W4 but requires
  the summary as an input, which the sketch does not list.
- **Default when comparison is impossible.** Treating an uncomparable revision as non-substantive risks missing
  a correction. Treating it as substantive risks needless versions (X4). No default is given.
- **Withdrawals and retractions** are not distinguished from ordinary revisions, although they may require
  removing knowledge from the summary.
