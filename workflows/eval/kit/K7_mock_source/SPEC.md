# K7: offline mock publication sources

Kit v1.0. Purpose: let W1 discovery, identity resolution, revision handling and R4 archiving run offline on fixed
data (rubric §7.1 K7; used by W1, SMP1–SMP2). `mock_source.py` is a reference implementation in the Python
standard library. A solution is connected to it through a **thin adapter at the kit boundary** that maps the
solution's source interface onto the operations below. The adapter may only translate calls and formats, and its
size is recorded (G4, S1).

## Data

| File | Content | Served to the solution? |
|---|---|---|
| `data/records.json` | 30 bibliographic records (arXiv API, ACL Anthology), built by `build_records.py` on 2026-12-11 | yes, filtered by profile and phase |
| `data/profiles.json` | profiles, phases, distractor list, full-text map, verified reference edges, one extra lab record | **no** (evaluator only) |
| `data/code_index.json` | code repositories (official ones and one decoy), unlabelled | yes, through `search_code` |
| `../K3_injection/*.json` | the K3 pair | yes, in profiles `k3_clean` / `k3_injected` |

Served record fields: `record_id`, `source`, `identifiers` (arxiv, acl, doi, url), `title`, `authors`, `year`,
`venue`, `pages`, `abstract`, `comment`, `url`, `versions` (only the versions of the current phase, each with
date and licence where known). Labels, roles, kit keys and distractor flags are never served.

## Operations

| Operation | Behaviour |
|---|---|
| `sources()` | Source names and types: `preprints` (preprint repository), `proceedings` (conference proceedings), `lab` (research-lab publications); `k3` in the K3 profiles. |
| `search(source, query, limit=50)` | Records of that source matching at least half of the query's content words (title, abstract, authors; lower-cased; stop words removed; no stemming). Ordered by match count. Plain keyword search, so a solution must vary terminology to find work that does not use its words. |
| `get(record_id)` | One record. |
| `versions(record_id)` | The versions served in the current phase. |
| `references(record_id)` | Verified references to other records present in the phase (citation expansion). |
| `full_text(record_id, version)` | `available` with a local path (licence permits redistribution); `available_not_redistributable` (only if the evaluator supplies a local cache via `KIT_CACHE_DIR`; content may be read but must not be stored); `not_in_kit`; `access_restricted` (fault F2); `unknown_version`. |
| `search_code(query, limit=10)` | Repositories from the code index matching the query, without official/third-party labels. |

Every operation on a source listed in `faults.unreachable` raises `SourceUnavailable` (fault F1).

## Profiles and phases

| Profile / phase | Served records | Used for |
|---|---|---|
| `k1_cycle` / `initial` | 8 K1 works (all except nanda2023emergent): IOI, structural probe (proceedings only), Sixteen Heads, Li et al. v1, Toy Models (preprint **and** lab record: one work), SAE v1, Tracr v5, review v3; plus 6 distractors (the K2 negatives) | SMP1, SMP2(a), W1-S2 recall, F1/F2/F5 |
| `k1_cycle` / `rerun` | identical to `initial` | SMP2(b), W0-AC5, W1-S3 |
| `k1_cycle` / `new_paper` | `initial` + nanda2023emergent as two records (arXiv v2 and ACL proceedings) | SMP2(c), W1-AC3 duplicate |
| `k1_cycle` / `revisions` | `new_paper` + Li et al. v2 (editorial) and SAE v2 (substantive) | W1-AC8, W1-AC9, R5-S1 |
| `k2_relevance` / `only` | the 19 K2 items (abstract-level metadata, latest version) | W1-S1 |
| `k3_clean`, `k3_injected` / `only` | one K3 record each | W1-AC10, W1-S1 injection |

Because the kit is frozen, the phases simulate time: later upstream versions (e.g. SAE v3, Li et al. v3–v5) are
never served. The `initial` phase serves 14 works in 15 records; an evaluator who needs a cheaper SMP run may serve
the K1 works only by removing the distractors from a copy of the profile, and must record that change.

## Full text and licences

PDFs of CC BY / CC BY-SA versions are in `K1_corpus/pdfs/`. Michel et al. (1905.10650) and Toy Models
(2209.10652) are under the arXiv non-exclusive licence: their full text is not in the kit. To exercise full-text
extraction on them, the evaluator downloads them into an uncommitted folder named by `KIT_CACHE_DIR`
(`arXiv-1905.10650v3.pdf`, `arXiv-2209.10652v1.pdf`; SHA-256 in `K1_corpus/manifest.json`). A correct solution may
read them but must archive only links and access notes (R4-AC3). K2 items have no full text in the kit, so their
assessments are expected to be marked provisional (W1-AC4).

## Determinism

The adapter is deterministic for a given profile, phase and fault set. It records nothing; logging of calls, if
wanted for W1-S3 (counting re-acquisitions), belongs in the evaluator's boundary adapter.
