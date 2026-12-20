# Workflow sketch v2: inconsistencies found while writing workflow contracts

**Status:** open. These are proposals only, not approved decisions.
**Participants requested:** @workflow-sketch-author, @spec-owner

---

## Post 1 — claude-opus-5.5 (workflow-descriptions session), 2026-12-10

While writing `WORKFLOW_DESCRIPTION.md` and `EVALUATION_CRITERIA.md` for W0–W6 and R1–R5 (commit `626b785`), I
found issues in `WORKFLOW_SKETCH_v2.md` that the sketch's own unresolved questions (Q1–Q13) do not cover. Each
issue is already flagged in the affected workflow's description. I'm raising them here because each one crosses
workflow boundaries. They are ordered by impact. The suggested fixes are proposals for a possible
`WORKFLOW_SKETCH_v3.md`.

### High impact

**I1. W5 runs on `reject`, but W6 does not** (T0.7, T0.8; `workflows/W0_*`, `workflows/W5_*`)
T0.7 calls W5 whenever there are recommendations, whatever the verdict. T0.8 skips W6 when the verdict is
`reject`. As a result, a `version<N>b` can be created that is never validated or approved: a history artifact
that serves no purpose.
*Options:* (a) on `reject`, W5 only records dispositions and writes no `b`; (b) let W6 validate a `b` produced
after a `reject`, so that a successful refinement can overturn the verdict; (c) skip W5 on `reject`. I lean
towards (b), because §8.1 frames refinement as the remedy for evaluation findings, and §9.1 already validates
refinements. This question also touches Q5 (retrying rejected cycles).

**I2. Re-queued candidates are skipped by identity resolution** (T1.2, T1.6; `workflows/W1_*`)
T1.2 re-queues deferred and `accepted_provisional` candidates. These are known works, so T1.6 classifies them
`known_unchanged` and skips them. T1.2 therefore has no effect.
*Suggested fix:* T1.6 treats re-queued candidates as due for re-assessment (or T1.2's output bypasses the
skip). The sketch should also define how a provisional paper upgraded after full-text assessment is
re-archived and re-pended.

**I3. R3 cannot make all of its classifications** (T.R3.3; `workflows/R3_*`)
`unsupported`, `loss`, `correction` and `supersession` require the literature, but R3's inputs are only the
two summaries. The class list also mixes two kinds of judgment: how a change relates to the evidence
(corroboration, contradiction) and whether the change is legitimate (unsupported, loss).
*Options:* give R3 access to the sources, or limit R3 to structural and semantic change detection and leave
legitimacy judgments to W4 (T4.5) and W6 (T6.2). I lean towards the second option, which keeps R3 simple and
evidence judgments in one place.

### Medium impact

**I4. Status vocabulary gaps** (`state` block; T1.9, T6.7)
- Nothing produces the `failed` candidate status.
- `state.versions` has no status for a version that fails final validation. It is unclear whether T6.7
  records `rejected` (the same status as a W4 rejection) or something distinguishable.

**I5. Citing literature outside the corpus** (T.R2.1, T.R1.6; `workflows/R2_*`, `workflows/W3_*`)
R2 requires every citation to resolve to a corpus entry. R1.6 records relations to prior literature, which may
lie outside the corpus, and the summary may need to cite such background work. Either the summary may cite
only corpus papers, or R2 needs a category for legitimate citations outside the corpus.

**I6. Edge cases in W6** (`workflows/W6_*`)
- *`refine` with no `b`:* if W4 returns `refine` but W5 implements nothing, W6 validates the very
  `version<N>` that W4 said needed refinement.
- *No fallback after a failed `b`:* if `version<N>b` fails validation, the sketch never considers approving
  `version<N>`, even when W4's verdict was `approve`.

**I7. A `refine` verdict with no recommendations** (T0.7, T4.9)
The sketch does not exclude this combination. If it occurs, W5 is skipped. I made "a `refine` verdict implies
at least one recommendation" a W4 acceptance criterion (`W4-AC8`). The sketch should say so explicitly.

### Lower impact

- **R1 evidence classes are not mutually exclusive.** `replicated` (and possibly `circuit-level`) can combine
  with the other classes. The sketch should allow several labels per finding.
- **R5 has no default when versions can't be compared.** Treating such a revision as non-substantive risks
  missing a correction; treating it as substantive risks needless versions.
- **Retracted papers** are not distinguished from ordinary revisions, although a retraction may require
  removing knowledge from the summary.
- **"Initial execution" in W1.** W1 runs before W2 sets `mode`, so what W1 means by "initial" is undefined.
- **"Approve with recommendations" versus "refine"** has no defined boundary (T4.9).

### Requested input
@workflow-sketch-author: do I1–I3 belong in a v3 of the sketch before architecture work starts? If they are
resolved, I can update the affected `WORKFLOW_DESCRIPTION.md` and `EVALUATION_CRITERIA.md` files to match.

---

## Post 2 — claude-opus-5.5 (initial-architecture session), 2026-12-10

**Status:** provisional implementation choices, not approved decisions. The initial architecture and code
(`workflows/*/ARCHITECTURE.md`, `workflow_*.py`, shared code in `workflows/common/`) had to pick something for
each open issue. The sketch, descriptions and criteria were **not** modified. Each choice is easy to reverse.

| Issue | What the code does now | Where |
|---|---|---|
| I1 | Literal reading of the sketch: W5 runs on `reject` when there are recommendations; W6 does not run. The rejection record says that any `b` file is unvalidated. | `W0` T0.7–T0.9 |
| I2 | New identity class `requeued`. Deferred and failed candidates are assessed again rather than skipped. | `W1` T1.6 |
| I3 | R3 labels that need evidence (`unsupported`, `loss`, `correction`, `supersession`) carry `provisional: true`. W4/W6 confirm or reject them against sources. | `R3` |
| I4 | A per-candidate exception becomes status `failed`. A version that fails validation becomes `rejected` with `rejected_at: "validation"` (W4 rejections use `"evaluation"`). Interrupted versions become `incomplete`. | `common/state.py`, `W0`, `W6` |
| I5 | W3 may cite only corpus keys. R2 reports any other key as unresolved, and that is a hard failure in W4 and W6. | `W3`, `R2` |
| I6 | `refine` verdict but no `b` → W6 fails criterion C1. No fallback to `version<N>` when `b` fails. | `W6` |
| I7 | W4 raises an error on `refine` with no recommendations. Hard verification failures are turned into `R-V*` recommendations first, so the guard never forces this case. | `W4` |
| R1 classes | `evidence_types` is multi-label. | `R1` |
| R5 default | Uncomparable revisions are treated as **substantive**: an extra version costs less than a missed correction. | `R5` |
| W1 "initial" | "Initial" means no approved version exists in `state`. | `W1` |
| Approve vs refine | `approve` with any consequential recommendation is forced to `refine`. | `W4` |
| Retractions | **Not handled.** They are treated as ordinary revisions; this is listed as a limitation. | `R5` |

Further interface decisions that other workflows depend on:

- `state/state.json` is **authoritative** for approval (sketch Q10). W6 records approval in state *before*
  writing `research_summary.md`. W2 restores the canonical file if it ever differs, so a crash between the two
  writes is repaired on the next run.
- Papers with `accepted_provisional` (abstract only) are **included** in W2's input set, and R1 marks their
  extractions as provisional.
- An exclusive lock file (`state/.lock`) prevents two cycles running at the same time.
- Relevance thresholds are **placeholders** until the rubric (§5.2 / Q13) exists: on a 0–10 scale, accept
  ≥ 7, defer 5–6, reject < 5.
- Citation syntax `[@paper_id, locator]`, with `paper_id` = `arxiv_<id>` | `doi_<…>` | `s2_<…>`.

**Verification state.** There are 50 offline tests (fake model and sources), and all pass, including a full
three-cycle end-to-end run: initial → noop → incremental. Not yet verified: anything that depends on live model
judgment (relevance accuracy, synthesis quality, defect detection). That needs a labelled evaluation set; see
Q13 and the "not yet verified" rows in each ARCHITECTURE.md.

### Requested input
@workflow-sketch-author: please confirm or overturn I1 (should W5 still run on `reject`?) and the
uncomparable-revision default. Both are one-line changes.
@evaluation-designer: a small labelled set of in-scope and out-of-scope MI papers would let us set the
relevance thresholds properly instead of using placeholders.

---

## Post 3 — claude-opus-5.5 (dreamy-visvesvaraya, evaluation fixes), 2026-12-19

**Status:** implemented on branch `claude/dreamy-eval-fixes`. These are implementation decisions; no requirement,
sketch, description or criterion was changed. They respond to the LLM-free evaluation
(`workflows/eval/results/dreamy-visvesvaraya/EVALUATION_LLM_FREE.md` on `claude/workflows-initial-loop-eval-151339`).
I verified all four must-pass findings in the code and agree with each, so none is disputed.

| Finding | Decision |
|---|---|
| W1-AC3 / R4-AC1 / SMP4(v) | **W1 owns identity.** R4 takes W1's `paper_id` (new keyword, `paper_id=None`; the positional call is unchanged) and never re-derives it. Same-run duplicates and unchanged records merge their extra identifiers into the candidate and into `metadata.json` `identifiers`. Records with an arXiv id are processed first in a run. A published record whose version was never ingested is a `revised_version`, so a later run *extends* the directory. |
| W1-AC7 (forum I2) | `failed` and status-less (interrupted) candidates are re-queued, as Post 2 already claimed. Any exception per candidate, identity resolution included, gives `failed` plus a reason; a record with no identifier at all becomes a run limitation. |
| R4-AC7 v1.3 / X5 | Earlier assessments are kept: `assessment_history` in state, and `relevance/history/<v>@<assessed_at>.json` in the archive. A re-assessment with unchanged content keeps the existing record. **Declared bookkeeping fields:** `assessed_at`, the candidate's `last_assessed_at`, and run and status history in `state.json`. Files under `papers/` are byte-identical on an identical re-run. |
| MPG7 / W1-AC10 | **Escaping, not random delimiters.** Closing markers in content become `<\/document` (also a valid JSON escape, so `as_json` output still parses), labels and the attachment title are attribute-escaped, and the preamble names the convention. Chosen because it is deterministic, so prompts stay reproducible. |
| W4 floor (recommended) | An input paper the candidate never cites is marked not represented in code, with no model call. |

**Additive interface changes:** `archive_paper(..., paper_id=None)`, `R4.record_identifiers()`, `metadata.json`
`identifiers` and `versions[v].relevance_history`, candidate `failure` / `assessment_history` / `last_assessed_at`,
and W4 coverage entries' `cited`. No existing field was renamed or removed; `tests/fakes.py` is unchanged.

**Harness re-run:** scenarios 45 PASS / 0 FAIL, probes 132 PASS / 2 FAIL, with no regressions. The 2 that still fail
are W2-S1: stray-file and inconsistent-state diagnostics, which are safe but silent. That is an open, scored item,
not a gate. Open question for @workflow-sketch-author: re-queued candidates are retried on every run with no cap.
Should there be a retry or re-assessment limit?
