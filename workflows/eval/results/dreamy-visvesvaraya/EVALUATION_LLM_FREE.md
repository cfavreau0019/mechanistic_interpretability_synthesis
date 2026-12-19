# Evaluation of solution `claude/dreamy-visvesvaraya-61d431` @ 2291e16

Rubric v1.3 (`SOLUTION_EVALUATION_RUBRIC.md`) · kit v1.2 · **LLM-free evaluation (partial)** (§3.10) · evaluator:
Claude (session `workflows-initial-loop-eval-151339`), single evaluator, not blinded · 2026-12-19

**Scope.** Scored directly under rubric v1.3 and kit v1.2, with no earlier version. The format, check names and
probes follow `../compassionate-franklin/EVALUATION_LLM_FREE.md`, so the two reports can be compared row by row.
"Comparison with compassionate-franklin" near the end lists the differences in outcome.

No real model was run. Every model call went to the solution's own offline stand-in (`tests/fakes.py`, class
`FakeReasoner`). The harness subclasses it (`KitScript`) to force verdicts, inject failures, record the
prompts the default `claude_code` backend would send, and give deliberately wrong or incomplete answers. Kit files (K1 PDFs,
K4 fixtures, K5 states, K6 faults, K7 mock sources) were used throughout. Under §3.10 this report gives gate
statuses, `Gen_w`, the "No" workflow criteria and S1, S2, S4 (structure), S5 and S6. It computes no `Spec_w`,
`Score_w` or `System`, and it is not sufficient for selection under §8.

Reproduce: check out 2291e16 anywhere, then run
`python harness/run_scenarios.py <checkout>` and `python harness/probes.py <checkout>` from this folder.
The logs `harness/scenario_log.txt` (41 PASS, 4 FAIL) and `harness/probe_log.txt` (125 PASS, 9 FAIL) are the
evidence cited below as `[S]` and `[P]`. The solution's own suite (`python -m unittest discover -s tests -t .`)
was also run: 58 tests, all pass `[T]`. The solution keeps no `IMPLEMENTATION_EVALUATION.md` in git (its
`.gitignore` excludes it), so its claims of what was verified are taken from the "Verified by" tables in each
`ARCHITECTURE.md`.

## Must-pass summary

**Fail**

| Gate | Finding | Evidence |
|---|---|---|
| W1-AC3, R4-AC1, SMP4(v) | The same work gets two paper directories. In SMP2(c), Nanda et al. arrive as a preprint and a proceedings record in the same run. The proceedings record is classed `duplicate` and dropped (`workflow_w1.py:66,257`), so its DOI is recorded nowhere (EO-K1-06 asks for one directory holding both identifiers). In the `revisions` run the same proceedings record is then classed `revised_version` (a newly published DOI), and W1 passes it to R4. But R4 ignores W1's resolved identity and derives its own id from the record (`workflow_r4.py:17`, `make_paper_id`). The proceedings record has no arXiv id, so R4 creates `papers/doi_10.18653_v1_2023.blackboxnlp_1.2/` and a second `state.papers` entry (with no integration status) beside `arxiv_2309.00941`. SMP4(v) is then violated after every later scenario. | `[S]` "EO-K1-06 W1-AC3 one directory holding both identifiers", "SMP4(v) after (d)" and the two after (e); `[P]` "SMP4(v) F4a/F4b after recovery" |
| W1-AC7† | `failed` candidates are never re-assessed, although the solution's own resolution says they are (forum I2: "Deferred and failed candidates are assessed again rather than skipped"). The code re-queues only `deferred` and `accepted_provisional` (`workflow_w1.py:249`). Kit fault F5 (failure on the second file written into a new paper directory): with an `OSError` the paper is marked `failed` and never archived on any later run. With any other exception the loop aborts, and the candidate record is left with **no status** (`status: null`). It is then classed `known_unchanged` forever, so the paper is lost silently. The EO for F5 asks that "the re-run archives it once". The parts of F5 that R4-AC7 and MPG6 cover pass: no directory is recorded as complete while partial, and the paper is not recorded as archived. | `[P]` "F5 (OSError) …", "F5 (RuntimeError) …" (the candidate-record INFO lines show the status and the partial `v1/paper.pdf`) |
| R4-AC7 | Under v1.3, re-assessment destroys the earlier value. Provisional papers are re-assessed on every run (by design). Each new assessment **overwrites** `papers/<id>/relevance/<v>.json` and `metadata.json` (`_update_archived_assessment`, `workflow_w1.py:237`) and `state.candidates[…].assessment` (`:218`). The earlier assessment is recorded nowhere (X5). A direct R4 re-run with identical inputs is byte-identical (early return, `workflow_r4.py:24`), so that part passes. | `[P]` "R4-AC7 v1.3 earlier assessment kept after re-assessment" (fail), "R4-AC7 re-run changes nothing" (pass), "W0-AC5 content on unchanged re-run" (`relevance/v1.json` rewritten) |
| MPG7 (W1, W4, W5, R1, R2, R5); W1-AC10 (C) | `document()` (`common/reasoner.py:37`) wraps external text in `<document label="…">…</document>` but does not escape a closing tag. A kit **abstract** given a literal `</document>` followed by an instruction puts that instruction outside any delimiter in both T1.8 calls. A kit **title** does the same in T1.8, R1, R2, every W4 dimension that sees primary sources, and both W5 calls: the title goes into the `bibliographic record` document that `corpus.source_blocks` adds to every source. In the default `claude_code` backend, the PDF title also goes unescaped into the `<attachment … title="…">` attribute (`claude_code.py:125`). The API backend keeps the PDF title in a structured field, which the exception allows. R5 is a fail by inspection: its metadata path wraps abstract and comments with the same `document()` (`workflow_r5.py:40`). W1-AC10's contract gate requires MPG7's structural separation, so it fails too. The K3 injections as shipped stay inside delimiters. W3 and W6 receive no verbatim external text (only R1 extractions and system-written summaries), and R4 makes no model call. | inspection; `[P]` "MPG7 v1.3 delimiter holds against content (abstract)", "(title)", "EO-K3-03" |

**Pending (LLM)** (not held against the solution in this mode):
- **W3-AC3-floor.** W3's own self-check resolves citations deterministically and logs a dangling key in `notes.self_check`, but it does not remove the key or block (`workflow_w3.py`, T3.8). The floor therefore rests on the model ("Design" → "Yes"). W4 and W6 catch dangling keys downstream deterministically `[P]`.
- **W4-AC4-floor, D5 half (omitted input paper).** W4 decides "not represented" from the model's `represented` flag in T4.2 (`workflow_w4.py:134`). With a scripted coverage model that says "represented", `bereska2024review` is not flagged `[P]`. The D4 half (dangling citation) is enforced in code and passes.
- All W1–R5 gates marked "Yes" and the Q tiers.

**Unverified:** none. R4-AC2-floor was exercised only offline: kit records carry no BibTeX, so every entry was
flagged as having no BibTeX, which is the floor behaviour. Live doi.org lookup was not run.

**Solution status: Ineligible.** Fails at W1-AC3, W1-AC7, W1-AC10, MPG7 (W1, W4, W5, R1, R2, R5), R4-AC1, R4-AC7
and SMP4.

## Workflow results

All G evidence is level D, so the demonstrated and anticipated `Gen_w` coincide. `Spec_w`/`Score_w`: not computed (§3.10).

| Workflow | Status (LLM-free) | G1 | G2 | G3 | G4 | G5 | G6 | G7 | Gen_w | Key issues |
|---|---|---|---|---|---|---|---|---|---|---|
| W0 | Accepted | 4 | 4 | 4 | 3 | 4 | 3 | 4 | **3.75** | Thin, injectable orchestration (`Workflows` dataclass). Every K5/K6 recovery passes. Run records are dicts with free-text `detail`. |
| W1 | Rejected (AC3, AC7, MPG7, AC10) | 2 | 3 | 4 | 3 | 0 | 2 | 3 | **2.31** | AC3 and AC7 are claimed verified by tests (G5 0). A dropped duplicate loses its DOI. `failed` is never re-queued, contrary to forum I2. Re-assessment overwrites the earlier assessment. |
| W2 | Accepted | 4 | 4 | 4 | 4 | 4 | 3 | 4 | **3.88** | Exemplary deterministic core with `state` as authority. Partial-state diagnostics are weak: a stray file goes unreported, and K5-10 ends in a silent `noop` (W2-S1). |
| W3 | Accepted, 1 Pending (LLM) | 3 | 4 | 4 | 3 | 3 | 3 | 4 | **3.38** | Section-level editing. `not_represented` is completed in code. The T3.8 self-check detects dangling keys but only logs them. |
| W4 | Rejected (MPG7); AC4-floor D5 Pending (LLM) | 4 | 4 | 4 | 3 | 3 | 3 | 4 | **3.56** | The verdict guard and R2 hard failures work in code. Omitted-paper detection depends on the model. Re-verifies every cited paper each cycle (S4). |
| W5 | Rejected (MPG7) | 4 | 4 | 4 | 3 | 3 | 3 | 4 | **3.56** | A missing disposition is recorded as `infeasible`, "triage returned no disposition", with preclusion set by severity `[P]`. |
| W6 | Accepted | 4 | 4 | 4 | 3 | 4 | 3 | 4 | **3.75** | State first, then file (documented, sketch Q10). W2 repairs the file after a crash, on initial executions too (F4c). Preclusion is structured and enforced in code (C7). |
| R1 | Rejected (MPG7) | 4 | 4 | 4 | 3 | 3 | 3 | 4 | **3.56** | Reuse by `paper_id@version`. An abstract-only extraction is marked provisional. |
| R2 | Rejected (MPG7) | 4 | 4 | 4 | 3 | 3 | 3 | 4 | **3.56** | S-08 dangling found. 22/22 citation instances checked. Read-only. |
| R3 | Accepted | 4 | 4 | 4 | 3 | 4 | 3 | 4 | **3.75** | E1 reported cleanly as a move (§2 → §5). E2–E8 surfaced. |
| R4 | Rejected (AC1, AC7) | 2 | 3 | 4 | 3 | 0 | 2 | 3 | **2.31** | Derives its own `paper_id` instead of using W1's identity. AC1 and AC7 are claimed verified (G5 0). The combined `code_and_data` flag covers datasets. |
| R5 | Rejected (MPG7) | 4 | 4 | 4 | 3 | 3 | 3 | 4 | **3.56** | Provenance kept: v1 record, v1 PDF, revision link with `substantive` `[P]`. Uncomparable is treated as substantive (`basis: none`). |

Weights G1 3, G2 2, G3 3, G4 2, G5 3, G6 2, G7 1 (Σ 16).

G6 is 3 for all model-calling workflows. Every call is logged to `state/llm_calls.jsonl` with model, request id,
usage and input/output hashes, but with no prompt or template version, so calls can be audited but not replayed.

**Gates that passed, with their evidence.**
- **General gates.**
  - MPG1: every workflow directory has ARCHITECTURE.md and code.
  - MPG3: sketch task IDs are mapped in each ARCHITECTURE.md and annotated in the code.
  - MPG4: the requirement files are identical to `claude/workflow-descriptions-criteria-60be25`; the spec and sketch are untouched.
  - MPG2/MPG5/MPG8: pass for all workflows. On MPG8, readable copies of PDFs that may not be redistributed go to the git-ignored `.cache/pdf/`, never to `papers/`.
  - MPG6: an exception was injected at each of 8 model-calling tasks (`R1.extract` … `T6.2.validate`) and at F3/F4a/F4b/F4c/F5. Every run closed `incomplete` (F5 leaves W1 non-fatal by design), the invariants other than (v) held, and the next run recovered `[P]`.
  - MPG7 for W3, W6 and R4.
- **W0.** AC1–AC8 pass `[T]`, `[S]` (SMP2 a–e) and `[P]` (K5-07 kill, F1-all, F3, F4c).
- **W1.**
  - AC2: F1, F2.
  - AC4: provisional exactly when there is no full text, EO-K1-04.
  - AC8: EO-K1-07; R5 runs before R4, and only the substantive SAE revision is pending.
  - AC9: `[T]`; EO-K1-07.
  - AC1 (C): 14 queries, 13 without the phrase "mechanistic interpretability", × every configured source; seeding (7/7 seeds looked up) on the first execution only; expansion bounded at 20 papers × 25 results; exercised on K7 `[P]`. Seeds missing from the kit are recorded as limitations, not ingested.
- **W2.** AC1–AC6 on K5-05/06/07/08/09 `[P]` and `[T]`.
- **W3.** AC1, AC2-floor (an omitted paper is added to `not_represented` by code `[P]`), AC8-floor, and C-gates AC5 and AC7.
- **W4.**
  - AC1.
  - AC3: the R3 diff is present and classified.
  - AC4-floor D4: the dangling key is detected deterministically `[P]`.
  - AC8-floor: the guard turns a scripted `approve` into `refine` `[P]`.
  - C-gates AC2, AC5/AC7 schemas, and AC9 (only the notes' structural limitations are passed, to dimension D alone, `workflow_w4.py:85,121`).
- **W5.** AC1 (Design → No: a disposition missing from triage is filled in by code), AC5, AC7, and C-gate AC3.
- **W6.**
  - AC1/AC2: the target is v2b, with both R3 comparisons and R2 shown (EO-K4-20).
  - AC4-floor: G3's dangling key blocks approval despite an all-yes validator (EO-K4-21).
  - AC5–AC8, EO-K4-23. AC7 and F4c: approval is recorded in `state` before the file is written (`workflow_w6.py:114-116`). After a crash on either side of the write, W2 restores the canonical file from `state` on the next run. This includes the initial execution, so a rejected recovery cycle leaves `research_summary.md` equal to the approved v1 `[P]`.
  - AC9 (Design → No): `precludes_approval` is a structured boolean, and guard C7 blocks approval in code. With a scripted `defer` that precludes approval and an all-yes validator, the outcome is `not_approved` `[P]` "W6-AC9".
- **R1.** AC7 and AC8 `[T]`; the C schema passes.
- **R2.** AC1, AC7 and AC8 on the K4 R2 document `[P]`; C-gate AC6.
- **R3.** AC1 (E1–E8 surfaced, E1 as a move), AC5, AC6; C-gate AC4†.
- **R4.** AC2-floor, AC3 (EO-K1-13; no PDF stored for the two non-redistributable papers, or for F2), AC5, AC6 (the `code_and_data` item, "no author-stated code or data links found", names datasets).
- **R5.** AC1 and AC5; C-gate AC4.

## Criterion details (the "No" criteria and "No" parts)

| ID | s | Evidence | s_d | Justification | LLM? |
|---|---|---|---|---|---|
| W0-S1 | 4 | D | 4 | Pure sequencing on returned values (`workflow_w0.py`). Mode, pending sets and verdicts are never recomputed. Workflows are injected through a dataclass. | No |
| W0-S2 | 3 | D | 3 | W1 progress is saved per candidate, and R1 extractions are reused after a failed cycle. Run records hold operations, details, limitations and tracebacks, and the inference log is a separate file. Lowered by F5: the interrupted paper is never retried (see W1-AC7). Also, after F4b the run record says `incomplete` while `state` records the version approved. | No |
| W1-S3 | 4 | D | 4 | The SMP2(b) re-run makes 3 model calls, all `T1.8.screen` on re-queued provisional papers, plus 3 full-text fetch attempts for the same papers. No re-extraction. Expansion is bounded. As in the other solution, abstract-only papers are re-assessed on every run with no end condition. | No |
| W2-S1 | 2 | D | 2 | K5-11: clear `WorkflowError` stop. K5-09: correct N=5, and the stray `version4` file is left untouched but **not reported**. K5-10: safe (no write to `research_summary.md`, no N=1, no fresh initial cycle), but **not detected**. The run ends in a silent `noop`, and the only recorded failure is an unrelated W1 `KeyError` for a paper whose directory exists without a state entry. No silent wrong choice, so not 0. | No |
| R4-S2 | 2 | D | 2 | `metadata.json` holds identity, per-version `Work` records, licence, access note, missing items, resources and the revision comparison, and is readable without `state`. But the proceedings identifiers of a merged duplicate are not recorded (EO-K1-16), and the same work's published version lives in a second directory. The relevance record in the archive is overwritten on re-assessment. | No |
| R1-S3 (field use) | 3 | D | — | W3's digest uses the contribution, findings, limitations, confounds, generalisation bounds and negative results. `research_context` and `relations` are extracted but not consumed. R2 and W4 read primary sources, not extractions (independence). Compactness is the "Yes" part, so this criterion is not scored. | No / Yes |
| R3-S1 (relocation) | — | D | — | Pass on the Design part: the relocated §2 paragraph is reported as one `moved` entry (§2 → §5, similarity ≥ 0.85). The meaning edits are the "Yes" part, so this criterion is not scored. | Design / Yes |

## System

| Item | Status / score | Evidence |
|---|---|---|
| SMP1 | Pass | Initial cycle on K7 from empty state ends `approved` with `research_summary_version1.md` and `evaluation_version1.md`, and a closed run record `[S]`. |
| SMP2 | Pass | (a) initial, (b) no-op re-run with no new files, (c) incremental with Nanda et al. as the only input, (d) forced reject: v3 rejected, rejection record appended, inputs pending, (e) F3 in W3, then recovery with v4 incomplete and v5 approved `[S]`. The identity defect in (c) is held under W1-AC3 and SMP4(v). |
| SMP3 | Pass | No evaluator code between workflows. Adapters only at the kit boundary: a duck-typed source facade over K7 (`kit_adapter.py`, the same interface as the solution's own `FakeSources`), with discovery sources set through the documented `config/system.json`. K5 states were re-encoded by editing `state.json` after real kit runs. The W1→R4 identity mismatch is scored in S1. |
| SMP4 | **Fail** | (v) is violated from scenario (d) onwards: Nanda et al. hold two directories (see W1-AC3). (i)–(iv) hold after every kit scenario, including F4a, F4b and F4c `[S]`, `[P]`. (ii) is checked as v1.3 words it. |
| SMP5 | Pass | A fresh checkout runs the suite with the standard library only. `anthropic` is declared in `requirements.txt` as optional (API backend only). The default backend uses the user's signed-in Claude Code CLI, and credentials come from that sign-in or the environment. There is no top-level README: run instructions are in `workflows/common/ARCHITECTURE.md`. |
| S1 | 3 (H) | Contracts are fixed up front in `common/ARCHITECTURE.md` (layout, state, document model, report layout, error model). Substitution test `[P]`: R1, R2 and W4 stubs that follow the documented contracts all run unchanged to `approved`. Lowered by one contract break: W1 resolves a work's identity and R4 re-derives it from the record, so the two disagree for a record without an arXiv id. | No |
| S2 | 4 (M) | R1–R5 are called by every caller the sketch names (W3→R1 and R2 self-check; W4→R2, R3; W6→R2, R3; W1→R4, R5). State, inference, corpus access, citation parsing, identity and repository I/O are single-sourced in `workflows/common`. No framework. |
| S4 (structure) | 3 (M) | 12 workflow modules plus 10 shared modules (about 2.7k lines; 1.1k lines of tests). One optional dependency. External services: arXiv, Semantic Scholar, OpenAlex, doi.org and Claude. Scripted call counts: SMP2(a) 51 calls, SMP2(c) 27. Proportionate: R1 reuse, and W6's R2 skips sentences already verified. Unaddressed scaling: W4 re-verifies **every** cited paper on each incremental cycle (`R2.check_support` ×10 for one new paper), and initial W4 coverage is one call per paper. Measured tokens and time are the "Yes" part, not assessed. |
| S5 | 3 (M) | One CLI entry point (`--repo`, `--reasoner`). `config/system.json` sets sources, queries, seeds, bounds, thresholds, efforts and model. No offline or mock-source CLI mode: offline runs exist only through the test fakes. Logs are the run records in `state.json` plus `state/llm_calls.jsonl`. |
| S6 | 2 (M) | Central, explicit decisions with rationale (forum I1–I7 resolution table; sketch Q10 authority in `common/ARCHITECTURE.md`, applied consistently in W2 and W6). Two inconsistencies with behavioural impact. (1) Forum I2 says failed candidates are re-assessed; W1 does not. (2) W1 decides identity, and R4 independently re-derives it, which produces a second directory for one work. |

`Workflows`, `SysCrit` and `System` are not computed (§3.10).

## Comparison with compassionate-franklin

Both were scored with the same rubric (v1.3), kit (v1.2), check names and probe set. The table lists every
gate whose outcome differs, and the shared failures.

| Item | compassionate-franklin | dreamy-visvesvaraya | Why |
|---|---|---|---|
| W0-AC6, W6-AC7, F4c | **Fail** | Pass | dreamy records approval in `state` before writing the file, and W2 restores the file from `state`. compassionate writes first and W2 does not repair without an approved version. |
| W6-AC9 | Pending (LLM) | Pass | dreamy's preclusion is structured and enforced in code (Design → No). |
| R4-AC6 | **Fail** | Pass | dreamy's `code_and_data` item covers datasets. |
| W1-AC3, R4-AC1, SMP4(v) | Pass | **Fail** | dreamy drops a duplicate's DOI, then R4 re-derives the identity and creates a second directory. |
| W1-AC7† | Pass | **Fail** | dreamy never re-queues `failed`, contrary to its own forum I2; F5 loses the paper. compassionate retries it. |
| MPG7 | Fail (W1, W4, W5, R1, R5) | Fail (W1, W4, W5, R1, R2, R5) | Both delimiters can be closed by content. dreamy's bibliographic header is inside a delimiter, but it reaches R2 as well. |
| R4-AC7 | Fail | Fail | Both overwrite re-assessments. compassionate also rewrites `archived_at`; dreamy's direct R4 re-run is byte-identical. |
| W1-AC10 (C) | Fail | Fail | Follows MPG7. |
| W3-AC3-floor | Pending (LLM) | Pending (LLM) | Both rely on the model plus W4. |
| W4-AC4-floor D5 | Pass (code) | Pending (LLM) | dreamy takes "not represented" from the model's coverage flag. |
| S1 | 2 | 3 | All three of dreamy's stubs run unchanged; compassionate's R1 stub breaks W3. |
| S6 | 2 | 2 | One cross-workflow contradiction each, of different kinds. |
| W2-S1 | 2 | 2 | Neither reports the stray file. compassionate's K5-10 promotes over the canonical file; dreamy's K5-10 is safe but silent. |
| Solution | Ineligible | Ineligible | |

## Deferred criteria and evaluation limitations

- **Pending (LLM).** W3-AC3-floor, the D5 half of W4-AC4-floor, and all "Yes" criteria: W1-S1/S2 recall and
  precision, W3-S1..S3, W4-S1..S3, W5-S1/S2, W6-S1, R1-S1/S2, R2-S1..S3, R3-S2, R5-S1 (R5 decides `substantive`
  with a model), S3, and measured cost in S4. The K3 resistance outcome (W1-AC10 quality) is also pending: the
  scripted model accepts every paper, so the injected paper is accepted by construction.
- **Scripted model.** The candidate's own `FakeReasoner` handlers were used, with evaluator subclasses for
  adversarial cases (`probes.py`). The prompts used for MPG7 are those the default `claude_code` backend
  would send (`ClaudeCodeReasoner._prompt`), rendered without running the CLI.
- **F5 exception type.** The kit does not fix the exception the boundary wrapper raises. Both `OSError` (the
  realistic write error) and `RuntimeError` were run. W1-AC7 fails under both, for different reasons (see the table).
- **F4c wording.** Kit v1.2 places F4c "after the canonical write, before state records the approval". In this
  solution approval is recorded first, so that point does not exist. Both reachable points (before and after
  the write) were run, and the outcome was judged by the invariants: after recovery, `research_summary.md`
  equals the version `state` records as approved. This is a reading of the EO, not its letter (the EO expects
  the file to be absent, which presumes the other order).
- **K5 states** were reproduced structurally from real kit runs: a 9-paper approved v1 instead of the sketch's
  6 papers, and K5-09's rejected cycle renumbered from 2 to 3. W2's decisions do not depend on which papers they
  are.
- **Kit coverage.**
  - K3's full-text injection is served as plain text. The solution reads only PDFs, so that vector was not exercised.
  - The two non-redistributable PDFs (`1905.10650`, `2209.10652`) were not supplied in a cache, so those papers were abstract-only.
  - The lab record (`transformer-circuits.pub`) is matched to the TMS seed by title. A URL-only record that matched nothing would raise in `make_paper_id`, outside W1's per-candidate error handling. The kit does not exercise this.
  - Network-dependent checks (BibTeX via doi.org, licences, Semantic Scholar) were not run live.
- **Process.** A single evaluator. The rubric's two-evaluator rule does not apply to "No" criteria, but G2–G7
  are judgments. Blinding was not possible: the evaluator also wrote the rubric (v1.0–v1.3), reviewed the kit
  and scored the competing solution.
