# R5_compare_paper_versions — Evaluation Criteria

Assess R5 on pairs of real or constructed paper versions with known differences.

## Mandatory acceptance criteria

**R5-AC1 Provenance is preserved.** After R5 and R4, the earlier version's materials and metadata are still
present and are linked to the new version. Nothing earlier is overwritten.

**R5-AC2 Substantive changes are detected.** Each of the following is identified and leads to
`substantive_revision = true`:
- a changed headline number;
- a removed or added experiment;
- a weakened or strengthened conclusion;
- a new negative result;
- a corrected method;
- a withdrawn claim.

**R5-AC3 Editorial changes are not escalated.** A version with typo fixes, reformatting, an updated
bibliography or a camera-ready layout yields `substantive_revision = false`.

**R5-AC4 Changes are itemized.** Each reported substantive change names the affected claim or result and
locates it in both versions, so that W3 and W4 can act on it without re-comparing the papers.

**R5-AC5 Uncomparable versions are handled honestly.** When the new text is inaccessible, the output states
that the comparison was not possible and on what basis any determination was made. R5 does not report "no
substantive changes" as if it had verified this.

## Qualitative dimensions

- **Precision of the determination:** the determination agrees with expert judgment on borderline revisions
  (for example, an added appendix experiment).
- **Usefulness to synthesis:** the change list makes clear which earlier findings in the summary may need to be
  revisited.
- **Economy:** the comparison effort is proportionate to the size of the revision.
