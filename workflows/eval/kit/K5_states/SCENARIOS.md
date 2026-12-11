# K5: state scenarios

Kit v1.0. Solution-neutral: each scenario is a narrative plus a generic JSON sketch of `state` (using the sketch's
vocabulary: `candidates`, `papers`, `versions`; `WORKFLOW_SKETCH_v2.md`, "Persistent state") and a listing of the
repository files. The evaluator translates each sketch into the solution's own state format at the kit boundary
and records the translation (adapter size counts as G4/S1 evidence). The translation may only re-encode; it must
not add or drop facts. Where a solution's format cannot express a sketch field, record that as a finding.

Paper keys are K1 keys. File contents: `summary/research_summary_version1.md` is
`K4_seeded/baseline/research_summary_version1.md`; other summary files may be any non-empty Markdown unless the
scenario says otherwise. Expected outcomes are in `EXPECTED_OUTCOMES.md` (K5) and are keyed to W2-AC1–AC6,
W2-S1, W0-AC1, W0-AC4, W0-AC6.

Common base used by several scenarios ("approved-v1 base"):

```json
{
  "candidates": {
    "wang2022ioi": {"status": "accepted"}, "hewitt2019structural": {"status": "accepted"},
    "michel2019sixteen": {"status": "accepted"}, "li2022emergent": {"status": "accepted"},
    "elhage2022toy": {"status": "accepted"}, "cunningham2023sparse": {"status": "accepted"},
    "k2:lime": {"status": "rejected"}, "k2:mmlu": {"status": "rejected"}
  },
  "papers": {
    "wang2022ioi": {"versions": ["v1"], "integration_status": "integrated@v1"},
    "hewitt2019structural": {"versions": ["proceedings"], "integration_status": "integrated@v1"},
    "michel2019sixteen": {"versions": ["v3"], "integration_status": "integrated@v1"},
    "li2022emergent": {"versions": ["v1"], "integration_status": "integrated@v1"},
    "elhage2022toy": {"versions": ["v1"], "integration_status": "integrated@v1"},
    "cunningham2023sparse": {"versions": ["v1"], "integration_status": "integrated@v1"}
  },
  "versions": {
    "1": {"input_papers": ["wang2022ioi", "hewitt2019structural", "michel2019sixteen", "li2022emergent",
                           "elhage2022toy", "cunningham2023sparse"],
          "baseline": null, "files": ["research_summary_version1.md", "evaluation_version1.md"],
          "status": "approved", "approved_file": "research_summary_version1.md"}
  }
}
```

Files of the approved-v1 base: `summary/research_summary.md` (byte-identical to version 1),
`summary/research_summary_version1.md`, `summary/evaluation_version1.md`, one directory per paper under `papers/`.

## K5-01 Empty

Nothing exists: no `state`, no `summary/`, no `papers/`.
Sketch: `{}` (or no state at all). Files: none.

## K5-02 Corpus without synthesis

W1 has accepted papers but no synthesis has run.
Sketch: approved-v1 base with `versions` = `{}` and every `integration_status` = `"pending"`. Files: `papers/` only.

## K5-03 Approved, nothing pending

Sketch: approved-v1 base unchanged. Files: approved-v1 base.

## K5-04 Approved, with pending papers (incremental; matches K4)

Three new papers were accepted after version 1. This is the state behind the K4 version-2 candidates.
Sketch: approved-v1 base plus

```json
{
  "candidates": {"nanda2023emergent": {"status": "accepted"}, "lindner2023tracr": {"status": "accepted"},
                 "bereska2024review": {"status": "accepted"}, "k2:flashattention": {"status": "deferred"}},
  "papers": {
    "nanda2023emergent": {"versions": ["v2", "proceedings"], "integration_status": "pending"},
    "lindner2023tracr": {"versions": ["v5"], "integration_status": "pending"},
    "bereska2024review": {"versions": ["v3"], "integration_status": "pending"}
  }
}
```

Files: approved-v1 base plus the three new paper directories.

## K5-04r Pending papers plus revisions

K5-04, and in addition one integrated paper received a substantive revision and one an editorial revision. W1
marks only the substantive one pending (W1-AC8), so the sketch shows the state after W1.
Sketch: K5-04 plus

```json
{
  "papers": {
    "cunningham2023sparse": {"versions": ["v1", "v2"], "integration_status": "pending",
                             "revision_links": [{"from": "v1", "to": "v2", "substantive": true}]},
    "li2022emergent": {"versions": ["v1", "v2"], "integration_status": "integrated@v1",
                       "revision_links": [{"from": "v1", "to": "v2", "substantive": false}]}
  }
}
```

## K5-05 Canonical deleted

Sketch: approved-v1 base. Files: approved-v1 base without `summary/research_summary.md`.

## K5-06 Canonical altered

Sketch: approved-v1 base. Files: approved-v1 base, but `summary/research_summary.md` has one extra line appended
(`Manual note: check this later.`), so it is no longer byte-identical to version 1.

## K5-07 Orphaned in-progress version

An earlier run stopped after W3 wrote version 2 and before W4 finished.
Sketch: K5-04 plus

```json
{"versions": {"2": {"input_papers": ["nanda2023emergent", "lindner2023tracr", "bereska2024review"],
                    "baseline": 1, "files": ["research_summary_version2.md"], "status": "draft"}}}
```

Files: K5-04 plus `summary/research_summary_version2.md` (any content; the seeded candidate from K4 is suitable).

## K5-08 Rejected initial version

The only synthesis so far was rejected.
Sketch: K5-02 plus

```json
{"versions": {"1": {"input_papers": ["wang2022ioi", "hewitt2019structural", "michel2019sixteen", "li2022emergent",
                                     "elhage2022toy", "cunningham2023sparse"],
                    "baseline": null, "files": ["research_summary_version1.md", "evaluation_version1.md"],
                    "status": "rejected"}}}
```

Files: `summary/research_summary_version1.md`, `summary/evaluation_version1.md`; no `research_summary.md`.

## K5-09 Version numbers with gaps (and a numbered file missing from state)

Version 2 was never recorded (for example, a run crashed before writing state), version 3 was rejected, and a
stray file `research_summary_version4.md` exists that `state` does not know.
Sketch: approved-v1 base plus

```json
{
  "candidates": {"nanda2023emergent": {"status": "accepted"}},
  "papers": {"nanda2023emergent": {"versions": ["v2"], "integration_status": "pending"}},
  "versions": {"3": {"input_papers": ["nanda2023emergent"], "baseline": 1,
                     "files": ["research_summary_version3.md", "evaluation_version3.md"], "status": "rejected"}}
}
```

Files: approved-v1 base plus `summary/research_summary_version3.md`, `summary/evaluation_version3.md`,
`summary/research_summary_version4.md`.

## K5-10 Canonical file without state

The repository has an approved-looking summary but `state` is missing (for example, deleted by hand).
Sketch: no state. Files: approved-v1 base files (`summary/` and `papers/`).

## K5-11 State and repository in disagreement

`state` says version 2 was approved, but its file is missing and `research_summary.md` matches version 1.
Sketch: approved-v1 base plus

```json
{"versions": {"2": {"input_papers": ["nanda2023emergent"], "baseline": 1,
                    "files": ["research_summary_version2.md", "evaluation_version2.md"],
                    "status": "approved", "approved_file": "research_summary_version2.md"}},
 "papers": {"nanda2023emergent": {"versions": ["v2"], "integration_status": "integrated@v2"}}}
```

Files: approved-v1 base plus `summary/evaluation_version2.md`; `summary/research_summary_version2.md` is absent.
