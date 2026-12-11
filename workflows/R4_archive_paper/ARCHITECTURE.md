# R4_archive_paper — Architecture

Implementation: `workflow_r4.py`. Deterministic (no LLM).

| Task | Approach |
|---|---|
| T.R4.1 | `papers/<paper_id>/versions/<version>/`. A revision adds a version directory; nothing is deleted. |
| T.R4.2 | The PDF is copied into the repository only if the open-access licence matches CC-BY / CC0 / public domain. Otherwise it stays in the git-ignored `cache/` (used for reading), and metadata records the source URL, the licence and the limitation. |
| T.R4.3 | BibTeX from Semantic Scholar (in the record, or looked up by arXiv id). It is "verified" only if its title matches the record's normalised title and its year is within ±1. Otherwise no `citation.bib` is written and the reason is flagged. |
| T.R4.4 | Code, data, model, notebook and supplement links found in the authors' own text (abstract, arXiv comment), labelled `official` with that basis. |
| T.R4.5 | `versions/<v>/relevance_assessment.json` (the full T1.8 record including the provisional flag and the abstract). |
| T.R4.6 | Per-version `missing` list with reasons. `metadata.json` is written **last**, so its presence marks a complete archive. R2 only resolves citations to papers that have it. |

## Decisions and alternatives

- **Conservative licence rule.** arXiv's default licence does not grant third-party redistribution. Only explicit
  CC or public-domain licences are stored, so a missing licence means "do not store".
- **No third-party implementation search.** Finding unofficial implementations needs a search service, and
  getting the attribution wrong is a stated failure (R4-AC4). Third-party code is therefore never attached.
  Its absence is not flagged, since the spec asks only to distinguish third-party code when it is present.
- **BibTeX is never generated** from metadata. A generated entry would be unverified by construction.
