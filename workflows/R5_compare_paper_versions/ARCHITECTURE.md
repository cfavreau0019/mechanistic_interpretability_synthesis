# R5_compare_paper_versions — Architecture

Implementation: `workflow_r5.py`. LLM task: `r5_compare_versions`.

| Task | Approach |
|---|---|
| T.R5.1 | R5 returns `previous_version`, which R4 stores as `revision_of` on the new version entry. The earlier version directory and metadata entry are never modified. A provenance event is logged. |
| T.R5.2 | If both full texts are available: one call with both PDFs and the new version's author comment → `substantive`, itemised changes (kind, affected claim, location in each version) and basis. If either full text is unavailable: `substantive = true`, `comparable = false`, no changes asserted (forum decision). |

## Decisions and alternatives

- **Uncomparable revisions are treated as substantive.** Missing a correction to integrated knowledge is worse
  than an unnecessary re-integration, which W3 handles conservatively anyway.
- **Withdrawals** are reported as `kind: withdrawal`. Nothing downstream removes knowledge automatically; W3
  sees the revision as a new contribution with a `weakens`/`supersedes` relation.
- **Scope:** affected claims are claims *in the paper*. Mapping them to summary passages is left to W3 and W4,
  since R5 does not receive the summary (flagged in the description).
