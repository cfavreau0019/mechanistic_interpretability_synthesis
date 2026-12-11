# R4_archive_paper — Architecture

Contract: `WORKFLOW_DESCRIPTION.md`. Shared interfaces: `../common/ARCHITECTURE.md`.
Implementation: `workflow_r4.py`, entry point `archive_paper(ctx, work, assessment, identity_class, pdf, r5)`.

## Approach

R4 is **fully deterministic**. Archiving is file handling plus lookups at authoritative sources. Model
inference would add risk (invented metadata) and no benefit (R4-AC2). `metadata.json` is written **last** and
`state` is updated only after it. Until both are written, the work is not recorded as archived (R4-AC7, X1).

```
archive_paper(work, assessment, identity_class, pdf, r5):
  T.R4.1 dir = papers/<paper_id>; meta = existing metadata.json or new
         if work.version already in meta.versions: return meta                  # idempotent
  T.R4.2 licence = sources.get_license(work)                                    # arXiv-declared licence (OAI-PMH), else OpenAlex best_oa_location
         if pdf and licence in config.licences_storable: write <version>/paper.pdf
         else: record access_note (licence unknown or restrictive) + authoritative landing/pdf URL
  T.R4.3 bibtex = sources.get_bibtex(work)                                      # doi.org content negotiation
         ok → citation.bib (current version); the BibTeX of each version is also kept in metadata
         fail → missing["bibtex"] = reason                                      # never synthesised
  T.R4.4 resources = work.resource_links() labelled official (stated by the authors in abstract or comments)
         third-party search not performed → recorded as a limitation in missing[]
  T.R4.5 relevance/<version>.json = assessment
  T.R4.6 missing = every standard item absent, with a reason
  write metadata.json (versions[version] = {work, licence, files, access_note, bibtex, resources, missing, revision})
  state.papers[paper_id] ← archive_dir, versions, current_version, revision_links
```

## Tasks

| Task | Approach | Inputs → outputs | Dependencies |
|---|---|---|---|
| T.R4.1 | One directory per `paper_id`. A revision adds a `versions[v]` entry and its own `<v>/` subdirectory. Earlier versions are never touched. | work → directory | `paths.make_paper_id` |
| T.R4.2 | Store the file only if the licence (arXiv-declared first, else OpenAlex) is on the allowlist of open licences. Otherwise store the link and an access note. An unknown licence counts as "not storable". | pdf, licence → `paper.pdf` or note | `Sources.get_license` |
| T.R4.3 | BibTeX from the DOI registration agency. arXiv-only works use their DataCite DOI. "Verified" means it came from that authority (this settles R4's ambiguity at the design level). | doi → `citation.bib` | `Sources.get_bibtex` |
| T.R4.4 | Regex over author-provided text (abstract, arXiv comments) for GitHub, GitLab, HuggingFace, Zenodo and OSF links, labelled `official`. | work → resources | — |
| T.R4.5 | Writes the T1.8 record unchanged, including its `provisional` flag. | assessment → file | — |
| T.R4.6 | Each of pdf, bibtex, code and third-party resources that is absent gets an explicit reason. | — → `missing{}` | — |

## Alternatives considered

- *Ask the model to collect resources from the full text:* finds more links, but it is unverifiable and can
  attach links from cited papers to this one (R4-AC4). Rejected for now. Recorded as a limitation and a
  candidate improvement.
- *Store every fetched PDF:* simpler, but it violates §5.3 and X3. Unlicensed PDFs go only to the git-ignored
  `.cache/`, for reading.

## Limitations and open items

- Third-party implementations are not searched. `missing["third_party_resources"]` says so.
- Licence data is incomplete (arXiv-declared licences cover arXiv papers; OpenAlex the rest), so some open papers are stored as links only (a conservative error).
- If the run fails after the PDF or BibTeX is written but before `metadata.json`, unreferenced files can remain.
  They are inert, and the next archive of the same version rewrites them.

## Verification against `EVALUATION_CRITERIA.md`

| Criterion | Verified by |
|---|---|
| R4-AC1, AC5, AC6, AC7 | `tests/test_r4_archive.py` (directory per work, revision extends, relevance record, missing flags, idempotence, failure before metadata) |
| R4-AC3 | `tests/test_r4_archive.py` (licence gating both ways) |
| R4-AC2, AC4 | Partly: BibTeX only from source, never generated. Accuracy against real records needs live spot checks (**not yet verified**). |
