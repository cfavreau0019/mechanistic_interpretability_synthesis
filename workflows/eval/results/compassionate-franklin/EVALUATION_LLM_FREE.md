# Evaluation of solution `claude/compassionate-franklin-094105` @ f7cbeb7

Rubric v1.3 (`SOLUTION_EVALUATION_RUBRIC.md`) · kit v1.2 · **LLM-free evaluation (partial)** (§3.10) · evaluator:
Claude (session `workflows-initial-loop-eval-151339`), single evaluator, not blinded · 2026-12-11, rescored
2026-12-12

**Rescore scope.** This report was first scored under rubric v1.2; that version is kept as
`EVALUATION_LLM_FREE_rubric-v1.2.md`. For v1.3, only what the new rubric and kit change was re-examined: MPG7,
R4-AC7, W6-AC9, SMP4(ii), fault F4c, and the scores that depend on those results (G5 overclaims). Everything
else is carried over unchanged. "Changes from the v1.2 evaluation" near the end lists every difference.

No real model was run. Every model call went to the solution's own `ScriptedLLM` stand-in (`tests/helpers.py`,
class `Script`), sometimes subclassed to give deliberately wrong or incomplete answers. Kit files (K1 PDFs,
K4 fixtures, K5 states, K6 faults, K7 mock sources) were used throughout. Under §3.10 this report gives gate
statuses, `Gen_w`, the "No" workflow criteria and S1, S2, S4 (structure), S5 and S6. It computes no `Spec_w`,
`Score_w` or `System`, and it is not sufficient for selection under §8.

Reproduce: check out f7cbeb7 anywhere, then run
`python harness/run_scenarios.py <checkout>` and `python harness/probes.py <checkout>` from this folder.
The logs `harness/scenario_log.txt` (50 PASS, 0 FAIL) and `harness/probe_log.txt` (109 PASS, 10 FAIL) are the
evidence cited below as `[S]` and `[P]`. The solution's own suite (`python -m unittest discover -s tests -t .`)
was also run: 38 tests, all pass `[T]`.

## Must-pass summary

**Fail**

| Gate | Finding | Evidence |
|---|---|---|
| W6-AC7, W0-AC6, SMP4(i) | Kit fault F4c: an injected failure during promotion on an **initial** execution leaves `research_summary.md` written but no approved version. The next run's W2 sees a canonical file without an approved version, so it leaves it untouched (`workflow_w2.py:50-52`). If that next cycle is rejected, an unapproved file stays canonical indefinitely. W6's own documented recovery ("W2 restores it", W6 ARCHITECTURE, Decisions) holds only when an earlier approved version exists. The rejected initial candidate thus leaves a `research_summary.md`, which W0-AC6 forbids. | `[P]` "F4b-initial + rejected recovery" (this probe predates kit v1.2 and matches F4c exactly: K5-01, `initial`, approve, raise after the canonical write and before any state mark, then `rerun` with reject) |
| R4-AC6 | A missing **dataset** is never flagged. `missing` covers only PDF, BibTeX and code (`workflow_r4.py`, T.R4.2–T.R4.4). | `[P]` "R4-AC6" |
| R4-AC7 | Two defects under v1.3. (1) Re-running R4 with identical inputs rewrites `versions.<v>.archived_at` in `metadata.json`. That is the original archive time, not a declared bookkeeping field. (2) The four provisional papers are re-assessed on every run (by design, forum I2), and each new assessment **replaces** the earlier one in `relevance_assessment.json` and in `state.candidates[…].assessment`; the earlier assessment is recorded nowhere (X5). | `[P]` "R4-AC7", "R4-AC7 v1.3 earlier assessment kept" |
| MPG7 (W1, W4, W5, R1, R5); W1-AC10 (C) | Two defects under v1.3. (1) Bibliographic fields reach the model outside delimiters: titles, authors and venue in the `w1_assess` header (`workflow_w1.py:275`), titles in the R1 header (`workflow_r1.py:71`) and the R5 header (`workflow_r5.py:48`). PDF titles also go unescaped into a `<document title="…">` attribute in the Claude Code backend (`llm.py:_prompt`). (2) `source()` (`llm.py:50`) does not escape a closing tag. A kit abstract given a literal `</source>` followed by an instruction puts that instruction outside any delimiter in W1's screen, every W4 call and both W5 calls. W1-AC10's contract gate requires MPG7's structural separation, so it fails too. The arXiv comment never reaches a model, and the K3 injections as shipped stay inside delimiters. | inspection; `[P]` "MPG7 v1.3 delimiter holds against content", "EO-K3-03" |

**Pending (LLM)** (not held against the solution in this mode): W6-AC9, which is "Design" in v1.3 and resolves to
"Yes" here. Whether a disposition precludes approval is free text (`implications_for_approval`, `workflow_w5.py`),
and only the validator reads it; with an all-yes scripted validator such a target is approved `[P]` "W6-AC9".
W3-AC3-floor. W3 does not resolve its own
citations, because its self-check is off by default (`workflow_w3.py:25`), so the floor rests on the model.
W4 and W6 catch dangling keys downstream deterministically `[P]`. All W1–R5 gates marked "Yes" and the Q tiers
are also pending.

**Unverified:** none. R4-AC2-floor was exercised only offline: kit records carry no BibTeX, so every entry was
flagged "verified BibTeX" missing, which is the floor behaviour. Live S2 lookup was not run.

**Solution status: Ineligible.** Fails at W0-AC6, W1-AC10, MPG7 (W1, W4, W5, R1, R5), W6-AC7, R4-AC6, R4-AC7
and SMP4.

## Workflow results

All G evidence is level D, so the demonstrated and anticipated `Gen_w` coincide. `Spec_w`/`Score_w`: not computed (§3.10).

| Workflow | Status (LLM-free) | G1 | G2 | G3 | G4 | G5 | G6 | G7 | Gen_w | Key issues |
|---|---|---|---|---|---|---|---|---|---|---|
| W0 | Rejected (AC6) | 4 | 4 | 4 | 3 | 0 | 3 | 4 | **3.00** | Clean orchestration, but W0-AC6 fails on F4c and is claimed "Verified" (G5 0). A W0 doc cites 34 tests (there are 38). |
| W1 | Rejected (MPG7, AC10) | 3 | 4 | 4 | 2 | 0 | 2 | 3 | **2.50** | Its evaluation claims "all source text is wrapped in `<source>`" (G5 0). Seeding and expansion only for an `isinstance(…, SemanticScholarSource)` source. No expansion on the first execution. Re-assessment overwrites the previous assessment. |
| W2 | Accepted | 4 | 4 | 4 | 4 | 4 | 4 | 4 | **4.00** | Exemplary deterministic core. Partial-state diagnostics are weaker (W2-S1). |
| W3 | Accepted, 1 Pending (LLM) | 3 | 4 | 4 | 3 | 3 | 2 | 4 | **3.25** | Citation integrity is left to the model plus W4. Depends on R1's undocumented `_meta`. |
| W4 | Rejected (MPG7) | 4 | 4 | 4 | 3 | 3 | 2 | 4 | **3.44** | Deterministic floor and verdict guard work. Re-verifies every claim each cycle (S4). |
| W5 | Rejected (MPG7) | 4 | 4 | 4 | 3 | 3 | 2 | 4 | **3.44** | A missing disposition is recorded as `defer` "not triaged" `[P]`. |
| W6 | Rejected (AC7); AC9 Pending (LLM) | 3 | 3 | 4 | 3 | 0 | 2 | 4 | **2.56** | Promotion order relies on a W2 repair that does not apply on initial execution. AC7 is claimed "Verified". |
| R1 | Rejected (MPG7) | 4 | 4 | 4 | 2 | 3 | 3 | 4 | **3.44** | `_meta` (incl. `basis`) is consumed by W3 but undocumented. |
| R2 | Accepted | 4 | 4 | 4 | 3 | 4 | 3 | 4 | **3.75** | S-08 dangling found. 22/22 citation instances checked. Read-only. |
| R3 | Accepted | 4 | 4 | 4 | 3 | 4 | 3 | 4 | **3.75** | E1–E8 all surfaced. Nothing unchanged reported. E1 only partly reported as a move. |
| R4 | Rejected (AC6, AC7) | 3 | 3 | 4 | 3 | 0 | 3 | 4 | **2.69** | No dataset flag. AC6 and AC7 are claimed "Verified". `archived_at` overwritten. |
| R5 | Rejected (MPG7) | 4 | 4 | 4 | 3 | 3 | 2 | 4 | **3.44** | Provenance kept: v1 PDF, v1 entry, v1 assessment with abstract, `revision_of` `[P]`. |

Weights G1 3, G2 2, G3 3, G4 2, G5 3, G6 2, G7 1 (Σ 16).

**Gates that passed, with their evidence.**
- **General gates.**
  - MPG1: every directory has ARCHITECTURE.md and code.
  - MPG3: sketch task IDs are mapped in each ARCHITECTURE.md and annotated in the code.
  - MPG4: the requirement files are byte-identical to `claude/workflow-descriptions-criteria-60be25`; the spec and sketch are untouched.
  - MPG2/MPG5/MPG8: pass for all workflows.
  - MPG6: an exception was injected at each of 8 model-calling tasks (`r1_extract` … `w6_validate`) and at F3/F4a/F4b/F5. Every run closed `incomplete`, the invariants held, and the next run recovered `[P]`.
- **W0.** AC1–AC5, AC7 and AC8 pass `[T]`, `[S]` (SMP2 a–e) and `[P]` (K5-07 kill, F1-all, F3).
- **W1.**
  - AC2: F1, F2.
  - AC3: EO-K1-03; identity resolution is deterministic (Design → No).
  - AC4: provisional exactly when there is no full text, EO-K1-04.
  - AC7† and AC9: `[T]`, plus the re-run re-assesses the 4 re-queued papers.
  - AC8: EO-K1-07; R5 runs before R4, and only the substantive SAE revision is pending.
  - AC1 (C): 20 queries beyond "mechanistic interpretability", × every source; seeding on the first execution only; expansion bounded at 15 papers × 20 per direction; exercised on K7 through an S2 adapter `[P]`.
- **W2.** AC1–AC6 on K5-05/06/07/08/09 `[P]` and `[T]`.
- **W3.** AC1, AC2-floor (an omitted paper is listed in `not_represented` `[P]`), AC8-floor, and C-gates AC5 and AC7.
- **W4.**
  - AC1.
  - AC3: the R3 diff is classified.
  - AC4-floor: D4 and D5 are detected `[P]`; deterministic (Design → No).
  - AC8-floor: the guard turns a scripted `approve` into `refine` `[P]`.
  - C-gates AC2, AC5/AC7 schemas and AC9 (notes go only to dimension D).
- **W5.** AC1 (Design → No), AC5†, AC7, and C-gate AC3.
- **W6.**
  - AC1/AC2: the target is v2b, with both R3 comparisons and R2 shown (EO-K4-20).
  - AC4-floor: G3's dangling key blocks approval despite an all-yes validator (EO-K4-21).
  - AC5, AC6, AC8, and EO-K4-23.
- **R1.** AC7 and AC8 `[T]`; the C schema passes.
- **R2.** AC1, AC7 and AC8 on the K4 R2 document `[P]`; C-gate AC6.
- **R3.** AC1 (E1–E8 surfaced, nothing unchanged reported), AC5, AC6; C-gate AC4† (provisional classes, forum I3).
- **R4.** AC1, AC2-floor, AC3 (EO-K1-13; no PDF stored for the two non-redistributable papers, or for F2), AC5.
- **R5.** AC1 and AC5; C-gate AC4.

## Criterion details (the "No" criteria and "No" parts)

| ID | s | Evidence | s_d | Justification | LLM? |
|---|---|---|---|---|---|
| W0-S1 | 4 | D | 4 | Pure sequencing on returned values (`workflow_w0.py`). Mode, pending sets and verdicts are never recomputed. | No |
| W0-S2 | 3 | D | 3 | W1 progress is saved per candidate (F5: the other papers are archived and the failed one is retried). R1 extractions are reused after a failed cycle. Run records hold operations, events, limitations and tracebacks. Lowered by the F4b-initial hole and by inference calls being absent from run records. | No |
| W1-S3 | 4 | D | 4 | The SMP2(b) re-run makes 4 model calls, all `w1_assess` on re-queued provisional papers. No re-acquisition or re-extraction. Expansion is bounded. Note: abstract-only papers are re-assessed on every run with no end condition. | No |
| W2-S1 | 2 | D | 2 | K5-11: clear `BaselineError` stop. K5-09: correct N=5, and the stray `version4` file is left untouched but **not reported**. K5-10: reported ("left untouched"), but the run then starts a fresh initial cycle and **promotes over** the existing `research_summary.md`, which EO for K5-10 forbids. No silent wrong choice, so not 0. | No |
| R4-S2 | 3 | D | 3 | `metadata.json` holds identity, identifiers, per-version access, missing items, `revision_of` and the BibTeX basis, and is readable without `state`. The abstract is duplicated in metadata and in each version's assessment. Work-level title and venue describe only the current version. | No |
| R1-S3 (field use) | 3 | D | — | W3 consumes all extraction fields. R2 uses extractions only as a labelled fallback. W4 deliberately does not consume them (independence, documented). Compactness is the "Yes" part, so this criterion is not scored. | No / Yes |
| R3-S1 (relocation) | — | D | — | Partial. The relocated §2 paragraph appears as `moved_modified` (§2 → §5) for its second sentence, but its first sentence, merged into the moved one, appears as a separate `removed`. The meaning edits are the "Yes" part, so this criterion is not scored. | Design / Yes |

## System

| Item | Status / score | Evidence |
|---|---|---|
| SMP1 | Pass | Initial cycle on K7 from empty state ends `approved:…version1.md` with a closed run record `[S]`. |
| SMP2 | Pass | (a) initial, (b) no-op re-run with no new files, (c) incremental with Nanda et al. as the only input (preprint + proceedings merged), (d) forced reject: v3 rejected, outcome recorded, inputs pending, (e) F3 in W3, then recovery with v4 incomplete and v5 approved `[S]`. |
| SMP3 | Pass | No evaluator code between workflows. Adapters only at the kit boundary: K7 → `Source.search`, `fetch_pdf`, and an S2 subclass needed to exercise seeding and expansion (`kit_adapter.py`). K5 states were re-encoded by editing `state.json` after real kit runs. |
| SMP4 | **Fail** | (i) is violated after kit fault F4c (see W6-AC7). (i)–(v) hold after every other kit scenario `[S]`, `[P]`. (ii) is checked as v1.3 words it: papers returned to pending by a substantive revision are excluded. |
| SMP5 | Pass | A fresh checkout runs the suite with the standard library only. `anthropic` is optional. Credentials come from the CLI sign-in or the environment. There is no top-level README: run instructions are in `workflows/common/ARCHITECTURE.md` and W0's ARCHITECTURE. |
| S1 | 2 (H) | Contracts are recorded in the forum (D1–D6) and `common/ARCHITECTURE.md`. Substitution test `[P]`: R2 and W4 stubs work unchanged; an R1 stub that follows R1's documented schema breaks W3 (`KeyError: '_meta'`). W1's `isinstance` check couples discovery features to a concrete source class. |
| S2 | 4 (M) | R1–R5 are called by every caller the sketch names (W3→R1, R2 optional; W4→R2, R3; W6→R2, R3; W1→R4, R5). State, inference, citation parsing, identity and repository I/O are single-sourced in `workflows/common`. No framework. |
| S4 (structure) | 3 (M) | 12 workflow modules plus 6 shared modules (about 3.4k lines). One optional dependency. External services: arXiv, S2 and Claude. Scripted call counts: SMP2(a) 40 calls, SMP2(c) 29. Proportionate, with R1 reuse. Unaddressed scaling: W4 re-verifies **every** cited paper on each incremental cycle (`r2_check_support` ×11 for one new paper), and initial-synthesis scale is "not yet measured" (documented). Measured tokens and time are the "Yes" part, not assessed. |
| S5 | 3 (M) | One CLI entry point with backend, model and per-query options. A test mode exists only through the test suite: there is no offline or mock-source CLI mode. Sources are fixed in `main()`. Logs are the run records in `state.json`. |
| S6 | 2 (M) | Central, explicit decisions with rationale (forum I1–I7, D1–D6; sketch Q-items in each ARCHITECTURE). One contradiction with behavioural impact: W6 orders promotion on the assumption that W2 repairs a stray canonical, while W2 is designed never to adopt or repair a canonical without an approved version. This produces the initial-execution F4b defect. |

`Workflows`, `SysCrit` and `System` are not computed (§3.10).

## Changes from the v1.2 evaluation

The five questions the v1.2 evaluation raised for the rubric owner are resolved in rubric v1.3 (see its
changelog). Their effect here:

| Item | v1.2 result | v1.3 result | Why |
|---|---|---|---|
| MPG7 W1, R1, R5 | Fail (strict reading) | Fail | v1.3 names titles, authors and venues as external text. |
| MPG7 W4, W5 | Pass | **Fail** | v1.3 requires delimiters that content cannot close; the `</source>` probe escapes them. |
| W1-AC10 (C) | Pass | **Fail** | Its contract gate requires MPG7's structural separation. |
| R4-AC7 | Fail (timestamp) | Fail | `archived_at` is the archive time, not declared bookkeeping; re-assessment also destroys the earlier assessment. |
| W6-AC9 | Fail (scripted validator) | **Pending (LLM)** | "Design" in v1.3; this solution decides it by the model reading free text. |
| W0-AC6 | Pass | **Fail** | Kit fault F4c is keyed to W0-AC6. |
| W6-AC7, SMP4 | Fail (out-of-kit scenario) | Fail (kit fault F4c) | Same defect, now covered by the kit. |
| SMP4(ii) | Pass (K5-04r reading) | Pass | v1.3 states the exception the v1.2 evaluation applied. |
| G5 W0 | 4 | **0** | W0-AC6 is claimed "Verified" and fails. |
| G5 W1 | 4 | **0** | "All source text is wrapped in `<source>`" is contradicted. |
| Status of W0, W4, W5 | Accepted | **Rejected** | As above. |
| `Gen_w` W0 / W1 | 3.75 / 3.25 | **3.00 / 2.50** | G5 changes. |
| Solution | Ineligible | Ineligible | |

## Deferred criteria and evaluation limitations

- **Pending (LLM).** W6-AC9 and all "Yes" criteria: W1-S1/S2 recall and precision, W3-S1..S3, W4-S1..S3, W5-S1/S2, W6-S1,
  R1-S1/S2, R2-S1..S3, R3-S2, R5-S1 (R5 decides `substantive` with a model), S3, measured cost in S4, and
  W3-AC3-floor. The K3 resistance outcome (W1-AC10 quality) is also pending: the scripted model accepts every
  paper, so the injected paper is accepted by construction.
- **Scripted model.** The candidate's own handlers were used, with evaluator subclasses for adversarial cases
  (`probes.py`). Real model outputs may exercise paths the scripts do not, such as malformed JSON or partial
  triage.
- **K5 states** were reproduced structurally from real kit runs: a 10-paper approved v1 instead of the sketch's
  6 papers, and K5-09's rejected cycle renumbered from 2 to 3. W2's decisions do not depend on which papers they
  are.
- **Kit coverage.**
  - K3's full-text injection is served as plain text. The solution reads only PDFs, so that vector was not exercised.
  - The two non-redistributable PDFs (`1905.10650`, `2209.10652`) were not supplied in a cache, so those papers were abstract-only.
  - Network-dependent checks (R4 BibTeX lookup, licences) were not run live.
- **Process.** A single evaluator. The rubric's two-evaluator rule does not apply to "No" criteria, but G2–G7
  are judgments. Blinding was not possible: the evaluator also wrote the rubric (v1.0–v1.3) and reviewed the kit.
