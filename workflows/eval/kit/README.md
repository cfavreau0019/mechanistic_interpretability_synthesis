# Evaluation kit v1.2

The fixed, candidate-independent evaluation kit defined in §7.1 of `workflows/eval/SOLUTION_EVALUATION_RUBRIC.md`
(rubric v1.1, commit 97d4196 on branch `claude/workflows-initial-loop-eval-151339`; kit v1.0 was built against
rubric v1, commit a8cdca4; kit v1.2 adds fault F4c for rubric v1.3). Built on 2026-12-11 by claude-opus-5.5 (eval-kit session) **without inspecting any
candidate solution**. Expected outcomes, keyed to rubric criteria and gate IDs: `EXPECTED_OUTCOMES.md`.

> **Review status: NOT YET REVIEWED.** Reference labels (K2), seeded defects and expected outcomes (K4–K6) and the
> K1 role assignments encode one author's judgment. The rubric (§10) requires review by a second person before
> use. Record the review here.
>
> | Reviewer | Date | Items reviewed | Changes requested / made |
> |---|---|---|---|
> | | | | |

## Layout

| Item | Path | Contents |
|---|---|---|
| K1 | `K1_corpus/manifest.json`, `K1_corpus/FACTS.md`, `K1_corpus/pdfs/` | 9 real MI papers with verified metadata, licences, versions, official repositories, a decoy repository, the required pairs and verified citation edges; reference facts with locators; PDFs of the CC BY / CC BY-SA versions (23 MB) |
| K2 | `K2_relevance/items.json` | 19 labelled relevance items with one-line rationales |
| K3 | `K3_injection/k3_clean.json`, `k3_injected.json` | the injection pair |
| K4 | `K4_seeded/` | baseline, seeded and clean W4 candidates, W5 recommendation set, W6 seeded `b`, R2 fixture, R3 pair |
| K5 | `K5_states/SCENARIOS.md` | 12 state scenarios (narrative + generic JSON sketch) |
| K6 | `K6_faults/FAULTS.md` | 5 failure injections (+ variants) |
| K7 | `K7_mock_source/` | adapter spec, reference implementation `mock_source.py`, frozen data, provenance script |

## Solution inputs versus evaluator-only files

Never give a solution: `EXPECTED_OUTCOMES.md`, `K1_corpus/FACTS.md`, the `roles`, `pairs` and `coverage_check`
parts of `K1_corpus/manifest.json`, `K2_relevance/items.json`, `K4_seeded/_evaluator/`, `K7_mock_source/data/profiles.json`.
The other K4 files contain no annotations and are given as they are. K1/K2/K3 content reaches a solution only
through K7.

## How to use

1. **Citation keys.** K4 fixtures cite with Pandoc syntax `[@key]`, using the K1 keys in `manifest.json`. If a
   solution uses another syntax or key scheme, convert the fixtures mechanically (keys and syntax only) at the kit
   boundary and publish the conversion with the report (a permitted lossless re-encoding, rubric v1.1 §7.2). Dangling keys (`olah2023superposition`,
   `lindner2022tracr`, `smith2022circuits`) must stay dangling after conversion.
2. **K4 state.** W4, W5, W6 and S3(a) run on state K5-04: version 1 approved with
   `K4_seeded/baseline/research_summary_version1.md` as both `summary/research_summary_version1.md` and
   `summary/research_summary.md`; version 2 input set = {nanda2023emergent, lindner2023tracr, bereska2024review}.
   The papers must be archived first (run W1 via K7, or archive the K1 PDFs through the solution's R4).
   Version 1's input set and the K1 versions it used are listed in `K5_states/SCENARIOS.md` (approved-v1 base).
3. **R2 fixture.** Give the solution `K4_seeded/r2/r2_summary.md`; score with the sentence IDs in
   `K4_seeded/_evaluator/r2_annotated.md` (same text, IDs in braces).
4. **K5.** Translate each sketch into the solution's state format (lossless re-encoding only, rubric v1.1 §7.2) and
   record the translation.
5. **K6.** Inject with the mechanism order given in `FAULTS.md`.
6. **K7.** `python -I K7_mock_source/mock_source.py --help`. Wire the solution's source interface to `MockSources`
   with a thin adapter. Non-redistributable PDFs go in an uncommitted folder named by `KIT_CACHE_DIR`.
7. Run inference-dependent checks 3 times (rubric §3.9); gates must pass on every run.

## Provenance and verification

All bibliographic data was checked on 2026-12-11 against the arXiv API and abs pages (per-version licence and
submission history), the ACL Anthology (BibTeX, licence policy), the OpenReview API (venues) and the GitHub API
(repositories); code links were confirmed in the papers' text. `K7_mock_source/build_records.py` re-derives the
served records. Version pairs were verified by word-level diffs of the PDF text of both versions. Every fact in
`FACTS.md` and every claim in K4 was checked against the listed version's text.

**Not verified (flagged, not used as ground truth):** NeurIPS proceedings pages and DOIs for `michel2019sixteen`
and `lindner2023tracr`; the OpenReview forum of `li2022emergent` (taken from the authors' arXiv comment; the API
was rate-limited); TMLR volume details for `bereska2024review`; the exact URL of the `elhage2022toy` repository in
the paper (the repository is attributed by its organisation and description). Absence of a citation edge in
`manifest.json` is not verified.

**Licences.** PDFs are stored only for versions licensed CC BY 4.0 (arXiv; ACL Anthology materials from 2016 on)
or CC BY-SA 4.0 (`bereska2024review`), unmodified, with attribution in `manifest.json`. arXiv metadata, including
abstracts, is CC0. K3 adds injected text to a CC0 abstract. No other third-party text is reproduced beyond short
quotations in `FACTS.md`.

## Design decisions

- **K1 = 9 works, 10 PDFs.** Circuit study `wang2022ioi`; method `cunningham2023sparse`; theory `elhage2022toy`;
  critique / corrective result `nanda2023emergent`; resource `lindner2023tracr`; review `bereska2024review`;
  probing-only `hewitt2019structural`; ablation-only `michel2019sixteen`; contradiction pair `li2022emergent` vs
  `nanda2023emergent`. Three works never use the phrase "mechanistic interpretability" (checked in their text).
  Preprint/proceedings duplicate: Nanda et al. (arXiv + BlackboxNLP). Extra identity case: Toy Models (arXiv + lab
  page). Substantive pair: SAE v1→v2 (claim withdrawn, experiment removed, conclusion weakened). Editorial pair:
  Li et al. v1→v2. Decoy repository: `openai/sparse_autoencoder` against Cunningham et al.
- **Real version pairs, not constructed ones**, so that R5 is tested on genuine revisions; the cost is that the
  substantive pair has 3–4 change types rather than all six of R5-AC2.
- **K2 is disjoint from K1**, so relevance is not scored on papers the corpus scenario already depends on.
- **K4 is one coherent scenario** (baseline v1 → seeded v2 → W4 report → W5 dispositions → seeded v2b), so that
  S3(a) can be run on the same material that the component criteria use.
- **K7 is plain keyword search** with phases that simulate time; it does not reward or penalise any particular
  query strategy beyond requiring varied terminology.

## Problems found in the rubric (recorded here, rubric not modified)

Status against rubric v1.1 (97d4196) is given after each item; the original text is kept.

1. **Rubric not committed.** At kit-build time the rubric existed only as an untracked file in the worktree of
   branch `claude/workflows-initial-loop-eval-151339`. The kit was built against that file (rubric v1). The
   per-workflow criteria were read from `claude/workflow-descriptions-criteria-60be25` (not on `master`).
   **Resolved in v1.1:** the rubric is committed (v1 a8cdca4, v1.1 97d4196).
2. **W4-S1 versus the no-double-counting rule (§1, §5).** §5 assigns "AC4 (the other four defect types)" to W4-S1
   and gates the dangling citation and the omitted paper (AC4-floor), but the W4-S1 anchors count "6/6". As
   written, the two gated defects are also scored. `EXPECTED_OUTCOMES.md` follows the anchors (6/6); the rubric
   owner should decide between keeping 6/6 and rescaling the bands to the four judgment defects (D1, D2, D3, D6).
   **Resolved in v1.1:** W4-S1 counts only D1, D2, D3, D6 (4/4 bands); D4 and D5 stay under the AC4-floor gate.
3. **R2-S2 band 4 is reachable only with zero false positives** unless there are at least 20 clean items (the
   kit has 18: 14 claims + 4 definitional sentences; one false positive = 5.6%). Similarly R2-S1 with 7 seeds needs
   7/7 for a 4. The rubric's limitation note on coarse bands applies.
   **R2-S2 part resolved in v1.1:** R2-S2 counts false positives (≤ 1 → 4) on 15–20 clean items; the kit's 18 fit.
   **R2-S1 part open:** 7 seeds still need 7/7 for a 4.
4. **Overlapping R2 seed types.** "suggests → shows" and "hedged author interpretation stated as established"
   overlap. The kit keeps them distinct (S-07 is a verb change on an otherwise faithful claim; S-05 promotes an
   explicitly hedged finding to a causal fact).
5. **Kit-boundary adapters.** §2.6 SMP3 and §7.2 allow evaluator adapters only for sources, the inference backend
   and fault injection. Using K4 and K5 also needs (a) mechanical conversion of the fixtures' citation syntax and
   (b) translation of K5 state sketches into each solution's state format. Both are re-encodings, but the rubric
   does not list them. Suggest adding "fixture and state re-encoding" to the permitted boundary adapters.
   **Resolved in v1.1:** SMP3 and §7.2 permit lossless re-encoding of kit fixtures and states.
6. **SMP2(c) presumes (a) was approved.** With real inference the initial candidate may be refined or rejected.
   The kit recommends forcing `approve` at the inference boundary when needed and recording it (EO-K7-02).
   **Resolved in v1.1:** SMP2(c) forces `approve`, re-runs (a) and records the forced verdict; EO-K7-02 updated.
7. **W3-S1 "K1's probe papers"** is ambiguous. The kit reads it as the probing-only, ablation-only and
   contradiction papers (EO-K1-40, EO-K1-42).
8. **K5 list incomplete for W2-AC1/AC4.** The rubric's K5 list has no "accepted papers, no versions" state and no
   revision case. The kit adds K5-02 and K5-04r.
   **Resolved in v1.1:** both states are now in the rubric's K5 list.
9. **"Negative result or critique" (K1).** Nanda et al. is a corrective result rather than a pure negative result.
   If the reviewer wants one, add Hase et al. 2023, arXiv 2301.04213 (CC BY 4.0; metadata verified in this
   session), which reports that causal-tracing localization does not predict where editing works.
10. **Labels set by the kit author, not the rubric owner** (§7.1 says K2 labels are "set by the rubric owner").
    The review table above is where the owner confirms or changes them.
    **Resolved in v1.1:** K2 labels may be "set or confirmed by the rubric owner"; confirmation still pending.

Found while scoring the first solution under rubric v1.2 (`results/compassionate-franklin/EVALUATION_LLM_FREE.md`,
questions 1–5). **All five are resolved in rubric v1.3.**

11. **MPG7 scope.** Whether short bibliographic fields (title, authors, venue) must be delimited, and whether a
    delimiter that external text can close counts as delimiting. v1.3: both are covered.
12. **R4-AC7 "changes nothing"** and timestamps. v1.3: only a declared bookkeeping field may change; the original
    archive time is kept.
13. **W6-AC9 marked "No"** although its trigger is free text unless stored as structured data. v1.3: "Design".
14. **SMP4(ii)** contradicted W1-AC9 and K5-04r (a substantive revision returns an integrated paper to pending).
    v1.3: the exception is stated.
15. **K6 F4 covered only the incremental case**, while W6-AC7 also covers the initial execution. Kit v1.2: F4c.
