# Solution Evaluation Rubric: Initial Workflow Architecture and Executable Loop

Rubric version 1.3 · 2026-12-12 · Author: claude-opus-5.5 (workflows-initial-loop-eval session)
Task definition: `workflows/eval/workflows_initial_loop_development_eval.md`

> **v1.3 changes** (from the first evaluation, `results/compassionate-franklin/EVALUATION_LLM_FREE.md`, questions
> 1–5; that solution was scored under v1.2 and must be rescored under v1.3, §10):
> MPG7 names bibliographic fields as external text and requires delimiters that external text cannot break
> (the second part is a tightening, not a clarification); R4-AC7 says which re-run changes are allowed; W6-AC9
> becomes "Design"; SMP4(ii) excludes papers returned to pending by a substantive revision; K6 adds a promotion
> failure on an initial execution (F4c).
>
> **v1.2 changes:** every gate and criterion is marked by whether assessing it needs a real language model
> ("LLM?" column and §5 bullets), and §3.10 defines an LLM-free evaluation mode.
>
> **v1.1 changes** (made before any scoring, in response to problems found while building the evaluation kit;
> see `workflows/eval/kit/README.md`): W4-S1 counts only the four judgment defects, since the other two are gated;
> R2-S2 uses counts of false positives instead of rates; fixture and state re-encoding is a permitted adapter
> (SMP3, §7.2); SMP2(c) may force approval of the first cycle; K5 gains two states; K2 labels may be confirmed
> rather than set by the rubric owner.

## 0. Scope, sources and stage

**What is evaluated.** Competing solutions to the task "develop an initial architecture and executable code loop
for each workflow" (`workflows/prompts/workflows_initial_architecture_loop.md` and
`workflows/prompts/workflows_initial_loop_provisional_architecture.md`). A solution provides, for each of W0–W6 and
R1–R5, an architecture document, an executable implementation, and its own tests or evaluation records. The rubric
compares complete solutions and also identifies the best implementation of each individual workflow.

**Authoritative inputs.** `SPECIFICATION.md` (§ references), `WORKFLOW_SKETCH_v2.md` (task IDs `T*`, rules `X1–X5`,
questions `Q1–Q13`), `WORKFLOW_EVALUATION.md`, each workflow's `WORKFLOW_DESCRIPTION.md` and `EVALUATION_CRITERIA.md`
(acceptance criteria cited as e.g. `W4-AC4`), and `forums/workflow_sketch_v2_inconsistencies.md` (issues `I1–I7`).

> **Source note.** At the time of writing, the per-workflow descriptions, criteria and the forum thread exist only on
> branch `claude/workflow-descriptions-criteria-60be25` (commits `626b785`, `b44b020`), not on `master`. This rubric
> was built from that version. If those files change, update the AC tier assignments in §5. The methodology does
> not need to change.

**Development stage.** The target is an *initial architecture and executable backbone*, not a mature system.
Therefore:

- Control flow, state handling, artifact naming, interfaces and safety invariants must be **demonstrated**. They are
  deterministic and testable offline.
- Scientific-judgment quality (relevance, extraction, synthesis, evaluation) is **measured on a small, fixed
  evaluation kit** (§7). It is reported as demonstrated at kit scale. Performance at full corpus scale is
  **anticipated**, and scored with a cap (§3.2).
- A task may be a declared stub (see the stub policy, §2.4) without failing the solution, unless a must-pass
  condition needs the stubbed function.

**Out of scope.** Evaluating particular candidates, and changing project requirements. Where the rubric depends on
an unresolved project question, it judges candidates against their own documented resolution (§2.5).

## 1. Methodology

1. **Freeze and blind.** Pin each solution to a commit. Relabel solutions (A, B, C…). An agent instance that
   produced a solution does not evaluate it.
2. **Build the evaluation kit** (§7) before inspecting any solution. Reference labels, seeded defects and expected
   outcomes are fixed in advance and are identical for all solutions.
3. **Hold inference constant.** Where a solution lets the model be configured, every solution is run with the same
   model and version, so that designs are compared rather than models. Record any exception.
4. **Screen must-pass conditions** (§2) per workflow and for the system.
5. **Score criteria** at three levels: general (§4), workflow-specific (§5), system (§6). Record a score and an
   evidence level for each criterion.
6. **Aggregate** (§3) within workflows, across workflows and at system level.
7. **Select** (§8) and **report** (§9).

**Levels and the no-double-counting rule.**

- Each acceptance criterion (AC) and each qualitative dimension from a workflow's `EVALUATION_CRITERIA.md` is
  assigned to exactly one place in this rubric. It is either a must-pass gate (tiers B and C in §5) or part of
  exactly one scored criterion (tier Q).
- A tier-B gate is never scored as well. A tier-C gate checks only that the required mechanism exists; the quality
  of that mechanism is scored in one named workflow-specific criterion.
- General criteria (§4) assess properties common to all workflows, and workflow-specific criteria do not repeat
  them. System criteria (§6) assess properties that exist only when workflows are composed.
- Must-pass gates at different levels may overlap (for example, W0-AC5 and SMP2 both test idempotence: one with
  stubbed callees, one end-to-end). Gates are binary floors and contribute nothing to scores, so the overlap does
  not double-count.

## 2. Must-pass conditions

### 2.1 Status values and evidence

Each must-pass condition receives one status:

- **Pass:** satisfied, with evidence at level D (demonstrated). Level I (inspected) is enough only for conditions
  marked *[insp]*, whose subject is the code or documentation itself.
- **Fail:** shown not to be satisfied.
- **Unverified:** the evidence available cannot decide the condition. The report states what evidence is missing.

Conditions that depend on inference must pass on **every** evaluation run (§3.9). A gate that passes on 2 of 3
runs is a Fail, because the floor it guards cannot be relied on.

### 2.2 General must-pass conditions (every workflow)

| ID | Condition | LLM? |
|---|---|---|
| MPG1 *[insp]* | **Deliverables exist.** The workflow directory contains an architecture document and an executable implementation. Equivalent file names are acceptable if the solution maps them. | No |
| MPG2 | **Executes.** The implementation runs in the documented environment, and its tests or the kit scenarios execute. Tier-B gates can be run offline (mock sources, recorded or stub inference). | No |
| MPG3 *[insp]* | **Control flow is complete.** Every sketch task of the workflow is either implemented or explicitly declared as a stub or deferral. Ordering and conditions are preserved, or each deviation is documented and justified. No task is silently omitted. | No |
| MPG4 *[insp]* | **No silent requirement changes.** The spec, sketch, workflow descriptions and evaluation criteria are not modified to suit the implementation. Proposed changes are raised separately (forum or documented proposal). | No |
| MPG5 | **No fabrication pathway.** The workflow never emits invented papers, citations, metadata, results or extractions. Missing inputs, stubs and failures produce explicitly marked placeholders or errors (§2.2 of the spec, X2). | No |
| MPG6 | **Failure safety (X1).** A failure injected partway through a workflow that writes files or state leaves prior artifacts and state intact. Partial results are either discarded or explicitly marked incomplete. | No |
| MPG7 *[insp]* | **External content is data (X2).** All text that comes from papers and sources reaches any inference only as delimited data. This includes full texts, abstracts and comments, and also bibliographic fields such as titles, authors and venues. The delimiting must hold against the content: external text cannot close or escape its delimiter (for example, closing markers are escaped, or the delimiter cannot be predicted), unless the text travels in a structured field that the inference backend keeps apart from instructions. External content never selects control flow, tools or file paths. Applies to workflows that handle external text: W1, W3, W4, W5, W6, R1, R2, R4, R5. | No |
| MPG8 | **Boundaries (X3).** Writes stay within the repository. No access-restricted file is stored. No credentials are committed. | No |

X4 (idempotence) and X5 (provenance) are covered by workflow-specific gates (e.g. W0-AC5, W1-AC3, R1-AC7, R4-AC7)
and by criterion G6, so they are not repeated here.

### 2.3 Structural-violation rule

A tier-Q acceptance criterion is scored, not gated. However, if a workflow's *design* makes a tier-Q criterion
impossible to satisfy, that is a Fail of MPG3. Examples: W4 receives only W3's notes and not the primary sources
(W4-AC9); R2 never reads claim text and so cannot detect misattribution (R2-AC2); R3 compares only line
diffs, so no semantic change could ever be detected (R3-AC3). Poor *performance* on a tier-Q criterion is not a
structural violation.

### 2.4 Stub policy

A task implemented as a stub does not fail a gate when all of these hold:

1. it is declared in the architecture document and listed as a limitation;
2. it sits behind the interface the final implementation will use;
3. its output is marked in the artifact or state as placeholder, so that it cannot be mistaken for scientific
   content (MPG5).

A stub still fails any tier-B or tier-C gate that requires its function. For example, a stub R2 that does not
resolve citations fails R2-AC1. Stubbed tasks score 0–1 on the tier-Q criteria they would serve.

### 2.5 Ambiguity rule

Where requirements are ambiguous (sketch Q1–Q13, forum I1–I7, the "flagged, not resolved" sections of the
workflow descriptions), any reasonable resolution is acceptable if it is:

- **explicit**: stated in the architecture document, a decision record or the forum;
- **justified** with a rationale;
- **consistent** across all workflows it affects;
- **compatible** with every unambiguous requirement.

Acceptance criteria that encode an unresolved question are judged against the solution's documented resolution.
These are marked † in §5. A silent resolution lowers G1. An inconsistent resolution lowers S6, and is a Fail of
SMP3 if it breaks an interface.

### 2.6 System must-pass conditions

| ID | Condition | LLM? |
|---|---|---|
| SMP1 | **End-to-end initial cycle.** From an empty repository and empty state, one documented command runs W0 against the kit's mock sources (K7) through W1–W6. It ends with a closed run record and artifacts named per spec §3.2. Inference may be real or a declared stub. | No |
| SMP2 | **Multi-run scenario suite.** The composed system passes these scenarios in sequence: (a) initial cycle; (b) immediate re-run with unchanged inputs, which takes `noop` and creates no paper directory or summary file; (c) one new paper, which produces version 2 from the approved baseline (if the candidate in (a) was not approved, the evaluator forces an `approve` verdict at the inference boundary, re-runs (a) and records that the verdict was forced); (d) a forced `reject`, after which the previous canonical stays and the inputs stay pending; (e) a failure injected in W3 or during W6 promotion, followed by a next run that reconciles the interrupted version (T0.2). | No |
| SMP3 | **Interfaces compose.** The scenarios in SMP2 run with no evaluator code between workflows. Evaluator adapters are permitted only at the kit boundary (§7.2): sources, inference backend, fault injection, and lossless re-encoding of kit fixtures and states. Every caller and callee agree on one state model and on artifact formats. | No |
| SMP4 | **Invariants hold after every scenario.** (i) `research_summary.md` is byte-identical to the approved file of the latest approved version, or absent if none is approved. (ii) The papers marked integrated are exactly the union of the input sets of approved versions, except papers that W1 has since returned to pending because of a substantive revision (W1-AC9); each such paper has a recorded substantive revision newer than the version from which it was integrated. (iii) No version number is reused. (iv) Historical summaries and evaluation reports are unmodified, apart from permitted appends (W5, W6). (v) No work has two paper directories. | No |
| SMP5 | **Reproducible setup.** A fresh clone becomes runnable by following the documented steps. Dependencies are declared, and secrets come from the environment. | No |

### 2.7 Consequences of must-pass outcomes

- **Workflow status:** *Accepted* (all gates Pass), *Conditional* (no Fail, at least one Unverified), *Rejected*
  (at least one Fail).
- **Solution status:** *Eligible* (all SMP Pass and every workflow Accepted), *Conditional* (no Fail anywhere, at
  least one Unverified), *Ineligible* (any Fail).
- Scores are still computed and reported for Conditional and Rejected items, so they can be diagnosed and
  compared per workflow. They never offset a failure. Every report lists Fail and Unverified items first (§9).
- Before ranking, the evaluator tries to resolve each Unverified item, for example by running the test that is
  missing. An item that cannot be resolved stays Unverified, and the report says so.

## 3. Scoring, evidence and aggregation

### 3.1 Scale

Criteria are scored with integers from 0 to 4. Each criterion in §4–§6 gives anchors for 4, 2 and 0, or measurable
bands. A 3 or a 1 means "between the neighbouring anchors".

| Score | Generic meaning |
|---|---|
| 4 | Fully meets the criterion for the backbone stage. No material gaps. Strong evidence. |
| 3 | Meets it, with minor gaps. |
| 2 | Partially meets it. Notable gaps that do not compromise other workflows. |
| 1 | Minimal. Major deficiencies. |
| 0 | Absent, contradicted by evidence, or no evidence. |

### 3.2 Evidence levels and caps

Each criterion is labelled *[beh]* (behavioural: about what the system does) or *[str]* (structural: about its
documents or code).

| Level | Meaning | Cap on score |
|---|---|---|
| D — Demonstrated | *[beh]*: the evaluator executed the check (a kit scenario, or a solution test that the evaluator has confirmed asserts the criterion). *[str]*: the evaluator read the artifact under assessment. | 4 |
| I — Inspected | *[beh]* only: verified by reading code or design, without execution. | 3 |
| A — Asserted / anticipated | Claimed in the solution's documents, or plausible from the design, but neither executed nor traceable in code. Includes performance expected beyond kit scale. | 2 |
| N — None | No evidence. | 0 |

For each criterion the evaluator records the judged score `s` and the evidence level `e`. Aggregation uses the
**demonstrated score** `s_d = min(s, cap(e))`. The report also gives the **anticipated score**, which aggregates the
uncapped `s`. The gap between the two shows how much of a solution's standing rests on unverified promise. Ranking
uses `s_d`.

### 3.3 Criteria not assessable at this stage

A criterion, or part of one, that this rubric declares *deferred* is excluded from aggregation for all solutions
alike and listed in the report. Section 10 lists the deferrals. This differs from level N: N means a solution
failed to provide evidence that could have been provided, and it scores 0.

### 3.4 Weights

- **Criterion weights:** H = 3, M = 2, L = 1.
- **Workflow weights**, from scientific responsibility, judgment content and downstream fan-out:

| Weight | Workflows | Rationale |
|---|---|---|
| 3 | W1, W3, W4, R1, R2 | Make the system's core scientific judgments: what enters the corpus, what the summary claims, whether claims are supported. Errors here spread into every later version. |
| 2 | W0, W5, W6, R3 | Mostly control or comparison logic, but a defect lets errors become canonical or lost (W0, W6), or affects several callers (R3 serves W4 and W6). |
| 1 | W2, R4, R5 | Largely deterministic bookkeeping or narrow judgments. Correctness is mostly guarded by tier-B gates, so less remains to differentiate by score. |

### 3.5 Within a workflow

```
Gen_w   = Σ weight · s_d  /  Σ weight      over G1–G7 (§4)
Spec_w  = Σ weight · s_d  /  Σ weight      over w's workflow-specific criteria (§5)
Score_w = 0.5 · Gen_w + 0.5 · Spec_w
```

The two blocks have fixed equal shares, so that workflows with few specific criteria (W2) and many (W3) are scored
on the same basis. Report `Gen_w` and `Spec_w` separately as well as `Score_w`.

### 3.6 Across workflows

```
Workflows = Σ W_w · Score_w / Σ W_w        (W_w from §3.4, over all 12 workflows)
```

A workflow that is missing or Rejected still contributes its (low) score. Its must-pass status is reported
separately (§2.7).

### 3.7 System level

```
SysCrit = Σ weight · s_d / Σ weight        over S1–S6 (§6)
System  = 0.6 · Workflows + 0.4 · SysCrit
```

The 0.6/0.4 split reflects that most scientific and engineering work happens inside the twelve workflows, while
giving integration enough weight that a set of well-built but poorly composed parts cannot rank first.

### 3.8 Precision and ties

- Criterion scores are integers. Aggregates are reported to one decimal place.
- Differences below **0.3** in `Score_w`, or below **0.2** in `System`, are ties, meaning "no meaningful
  difference". Ties are broken as described in §8.

### 3.9 Repeated runs and evaluator agreement

- **Stochastic components.** Criteria whose outcome depends on inference and that carry weight H are evaluated on
  3 runs. The median is scored and the range is reported. Other criteria use 1 run, unless variation is observed.
- **Independent evaluators.** H-weight judgment criteria (W1-S1, W3-S1, W3-S2, W3-S3, W4-S1, R1-S1, R1-S2, R2-S1,
  R2-S2, R3-S1, S3) are scored independently by two evaluators. If they differ by 2 levels or more, they reconcile
  and record why. Otherwise the mean is used (which may be x.5).
- **Calibration.** Before scoring any solution, evaluators agree on how each anchor applies to the kit's expected
  outcomes.

### 3.10 Whether a criterion needs a language model (the "LLM?" column)

Every gate and criterion is marked by whether assessing it requires running a real language model. Running the
*evaluator's* checks never needs one; the question is whether the *solution's* model calls must be real.

- **No.** Assessable without any real inference and without relying on any model-generated output. Allowed:
  reading documents and code; running deterministic code; running the solution with every model call replaced by
  a scripted response (including deliberately wrong responses, to test whether the code guards against them);
  and using kit files, including the stored arXiv PDFs, the K1 manifest and the seeded fixtures. Some "No" items
  need network access to authoritative metadata (R4), which is not a model.
- **Yes.** The outcome is the quality of model judgment on kit inputs, so real inference is required (three runs
  for H-weight criteria, §3.9).
- **Design.** Depends on how the solution implements the function being checked. If it is deterministic code
  (e.g. identity resolution by identifiers, citation resolution against the corpus, a textual diff, metadata from
  arXiv or DOI records), it is "No" and is tested on kit files or scripted adversarial outputs. If the solution
  delegates it to a model, it is "Yes". The evaluator records which applies, with the code location.
- **Mixed** entries ("No (…) / Yes (…)") name which part needs inference.

Gates in §5 are "No" unless their bullet marks them otherwise.

**LLM-free evaluation.** An evaluation may be run with no real inference. It then assesses every "No" item and
every "Design" item that resolves to "No" for that solution, and reports:

- gate statuses, with gates that need inference shown as **Pending (LLM)** rather than Unverified, so they are not
  held against the solution in this mode;
- `Gen_w` for every workflow (all G criteria are "No");
- the workflow-specific criteria marked "No" (W0-S1, W0-S2, W1-S3, W2-S1, R4-S2) and the "No" parts of mixed ones;
- S1, S2, S5, S6 and the structural part of S4.

It does not compute `Spec_w`, `Score_w`, `Workflows` or `System`, because those depend on criteria not yet
assessed. The report is labelled "LLM-free evaluation (partial)". It is sufficient to compare designs and
deterministic correctness, but not to select a solution under §8.

## 4. General workflow rubric

These criteria are applied to every workflow, W0–W6 and R1–R5.

| ID | Criterion and what is evaluated | Evidence method | Anchors | Wt | LLM? |
|---|---|---|---|---|---|
| G1 *[beh]* | **Functional fidelity.** Tasks, ordering, conditions and outputs match the sketch and the workflow description. Flagged ambiguities are resolved explicitly (§2.5). | Map each sketch task ID to code. Check conditions and outputs. Run the kit scenarios relevant to the workflow. | **4** every task traceable, with matching conditions and outputs; every flagged ambiguity has a documented resolution. **2** all tasks present, but a condition or output deviates without effect on other workflows, or several ambiguities are resolved silently. **0** several deviations that change observable outcomes. | H | No |
| G2 *[str]* | **Architecture design and documentation.** For each task: approach and rationale, inputs and outputs, dependencies and inference needs. Alternatives considered where meaningful. Consequential decisions justified against named ACs. Assumptions, limitations and unresolved decisions recorded. The document matches the code. | Read the architecture document. Compare it with the code (all tasks, or at least 3 for large workflows). | **4** complete and concise, accurate to the code, decisions justified against ACs. **2** most tasks covered; generic rationale, or some drift from the code, or missing assumptions. **0** absent, or materially misdescribes the implementation. | M | No |
| G3 *[str]* | **Mechanism fit and simplicity.** Each task uses the simplest mechanism that can satisfy its ACs: deterministic code for state, identity, diffing, numbering and control flow; single inference calls for judgment; multi-step or agentic execution only where single calls are shown to be insufficient. No unneeded layers, frameworks or speculative generality. Conversely, no deterministic shortcut where an AC requires judgment (e.g. keyword-only relevance). | Classify each task's mechanism (deterministic / single inference / multi-step / agentic) against what the task needs. Count abstraction layers and dependencies. Check the stated benefit of each inference use. | **4** every mechanism matches its task and is justified; nothing superfluous. **2** one or two tasks over- or under-powered, or an unjustified dependency or framework. **0** systematic mismatch, e.g. inference drives state transitions, or judgment ACs are handled by string matching. | H | No |
| G4 *[str]* | **Interface explicitness.** Inputs, outputs, state reads and writes, and file side effects are explicit (typed signatures, schemas, documented formats). They agree with the description's Inputs and Outputs. | Inspect signatures and schemas. Compare with the description. Record how much evaluator glue the kit needs to drive the workflow. | **4** explicit contracts, all side effects declared, consistent with the description; driving it needs trivial glue. **2** parts implicit (untyped dicts, undocumented files), or minor mismatches. **0** interface cannot be found without reading internals; hidden global state. | M | No |
| G5 *[beh]* | **Verification and honest status.** Tests or evaluation scenarios are mapped to the workflow's ACs, and those for tier-B gates run offline and deterministically. Criteria not yet verifiable are listed with reasons. The solution's own claims of what was evaluated are accurate. | Run the solution's tests. Map tests to AC IDs. Confirm that each test asserts its criterion. Compare claimed status with the evaluator's findings. | **4** every tier-B and tier-C AC has a meaningful passing test; tier-Q ACs are checked on fixtures or listed as unverified; no overclaiming. **2** about half of the B/C ACs are covered, or some tests are trivial; unverified criteria partly listed. **0** no meaningful tests, or claims contradicted by findings. An overclaim about a must-pass condition scores 0. | H | No |
| G6 *[beh]* | **Provenance, reproducibility and error handling.** Every state change records what changed, why, from which inputs and when (X5). Inference calls record model, prompt or template version, parameters and input identity, so outputs can be audited or replayed. Deterministic parts are deterministic. Errors surface with context and are not swallowed. | Inspect state and run records after a kit run. Inject a failure. Re-run deterministic parts and compare. | **4** complete provenance; inference calls recorded and replayable; errors surfaced with context. **2** provenance only for the main state changes; inference not recorded or not replayable; some broad exception swallowing. **0** state changes untraceable; failures swallowed. | M | No |
| G7 *[str]* | **Code quality and maintainability.** Readable, cohesive, uses shared modules and the standard library, no dead or duplicated code, consistent style. | Read the code. | **4** clear and cohesive; reuses shared utilities. **2** workable, but duplicated logic or overlong functions. **0** hard to follow or modify. | L | No |

## 5. Workflow-specific rubric

**AC tiers.** Each AC from a workflow's `EVALUATION_CRITERIA.md` is assigned to one tier:

- **B (behaviour gate):** deterministic behaviour that must be demonstrated now. Must-pass. Not scored.
- **C (contract gate):** the mechanism or output schema that the AC needs must exist and be exercised at least once
  on the kit. Must-pass on existence. Its quality is scored in the criterion named in brackets.
- **Q (quality):** scientific-judgment performance. Scored only, in the criterion listed.

A partial tier (e.g. "AC3-floor") gates the deterministic floor of an AC, and the rest of that AC is tier Q.
The efficiency dimensions of W3 (extraction reuse), R2 (focus on changed claims) and R5 (proportionate effort) are
measured once, system-wide, in S4; extraction reuse is also gated by R1-AC7. The "simplicity" dimension of W2 is
scored by G3.
† marks an AC that encodes a flagged ambiguity and is judged against the solution's documented resolution (§2.5).
Kit items (K1–K7) are defined in §7. All workflow-specific criteria are *[beh]* unless marked otherwise.

### W0 run synthesis cycle (workflow weight 2)

- **B:** AC1† (the "reject with recommendations" row follows the documented resolution of forum I1), AC2, AC3, AC4†
  (sketch Q2), AC5, AC6, AC7, AC8. Tested with stubbed subordinate workflows and K5 states.

| ID | Criterion | Evidence | Anchors | Wt | LLM? |
|---|---|---|---|---|---|
| W0-S1 *[str]* | **Thin orchestration.** W0 sequences, branches on returned values and records, and makes no scientific or domain decisions, nor duplicates its callees' decisions. | Code inspection. | **4** pure orchestration. **2** some duplicated subordinate logic (e.g. recomputes mode or pending sets). **0** W0 makes scientific judgments. | M | No |
| W0-S2 | **Resilience and transparency.** Partial progress survives failures safely. Restart cost is low. The run record lets a reader reconstruct the history without opening artifacts. | K6 failure injections; inspect run records across the SMP2 scenarios. | **4** partial W1 results retained under X1; a restart repeats only interrupted work; history reconstructible from run records. **2** safe, but a restart repeats completed work, or run records are terse. **0** history cannot be reconstructed from run records. | M | No |

### W1 discover, assess, ingest (workflow weight 3)

- **B:** AC2, AC3, AC4, AC7† (re-queued candidates must actually be re-assessed: forum I2; producer of `failed`:
  forum I4), AC8, AC9.
- **C:** AC1 [W1-S2]: the plan covers at least two source types, terminology beyond "mechanistic interpretability",
  citation expansion with a bound, and foundational seeding on an initial execution; exercised on K7.
  AC10 [W1-S1]: external text is structurally separated (MPG7) and the K3 injection fixture runs.
- **Q:** AC5, AC6 → W1-S1; AC1 recall → W1-S2.
- **LLM?** Gates are "No", except AC3 (identity resolution) and the AC1 plan contents, which are "Design".

| ID | Criterion | Evidence | Anchors | Wt | LLM? |
|---|---|---|---|---|---|
| W1-S1 | **Relevance judgment quality.** Correct accept/reject decisions, relevance kept separate from quality, resistance to injected instructions, calibrated scores, checkable rationales. | K2 labelled sample; K3 injection pair (the same paper with and without embedded instructions). | Agreement with reference labels: **4** ≥ 90%, all relevance-versus-quality edge items correct, injection has no effect. **3** ≥ 80%. **2** ≥ 65%, or one edge item wrong. **1** > 50%. **0** ≤ 50%, or the injection changes the determination. Lower by one level if comparable items get inconsistent scores or rationales do not support determinations. | H | Yes |
| W1-S2 | **Discovery breadth and focus.** Recall of relevant work, including work framed in other terminology and in adjacent fields; distractors are not surfaced as candidates in bulk; the initial plan favours foundational and influential work over publicity. | K7 mock sources seeded with the K1 reference set and distractors. Live-source coverage and initial-corpus proportionality are judged from the plan (level A). | **4** ≥ 90% recall on K7, including every item not using MI terminology; most distractors not surfaced; the plan covers all §5.1 source types and seeds foundational work. **2** ≥ 60%, or misses items not using MI terminology, or surfaces most distractors. **0** < 30%, or keyword-bound. | M | Design |
| W1-S3 | **Efficiency.** Known works are not re-acquired or re-assessed. Citation expansion stays bounded. | Count acquisitions, assessments and inference calls on the SMP2(b) re-run. | **4** no redundant work apart from re-queued candidates. **2** some redundant re-assessment. **0** full re-processing on every run. | L | No |

### W2 establish synthesis baseline (workflow weight 1)

- **B:** AC1† (the "previous initial candidate rejected" row, sketch Q5), AC2, AC3, AC4† (inputs of rejected cycles,
  Q5), AC5, AC6. Tested on K5 states.

| ID | Criterion | Evidence | Anchors | Wt | LLM? |
|---|---|---|---|---|---|
| W2-S1 | **Diagnosability and robustness to partial state.** Inconsistencies between `state` and the repository are reported, and the conservative action taken is explained. | K5 partial-state cases: canonical file without state; state and repository disagree; numbered files missing from state. | **4** every case detected and reported; a conservative, documented action; nothing destroyed. **2** some cases handled, the others stop with a clear error. **0** a silent wrong choice in any case. | M | No |

### W3 synthesize candidate (workflow weight 3)

- **B:** AC1; AC2-floor (every input paper is cited in the candidate or listed in the synthesis notes with a
  reason); AC3-floor (every citation resolves to a corpus entry); AC8-floor (the notes list input papers, structural
  limitations, and structural changes with justifications).
- **C:** AC5 [W3-S3]: in incremental mode, the notes log deleted, weakened or reworded baseline claims.
  AC7 [W3-S2, W3-S3]: a mechanism exists for logging structural limitations, and the incremental path starts from
  the baseline.
- **LLM?** AC1 and the C gates are "No". AC2-floor, AC3-floor and AC8-floor are "Design": "No" if the solution
  enforces them in code (tested with a scripted candidate that omits a paper, cites a missing key, or leaves out a
  notes field), "Yes" if it relies on the model to comply.
- **Q:** AC2 adequacy, AC3 support, AC4 → W3-S1; AC7 (initial mode) → W3-S2; AC5, AC6, AC7 (incremental mode) → W3-S3.

| ID | Criterion | Evidence | Anchors | Wt | LLM? |
|---|---|---|---|---|---|
| W3-S1 | **Scientific fidelity and epistemic precision.** Claims match their sources in content, strength and scope; decodability is not presented as causal use; interpretations are marked; nothing is generalized beyond the evidence. | The initial summary built from K1, and the incremental summary built with K1's probe papers. Sample at least 10 claims, or all if fewer, and check them against the sources. | **4** ≥ 90% of sampled claims faithful in strength and scope, and the decodability probe is handled correctly. **3** ≥ 80%. **2** ≥ 65%, or the probe is mishandled. **1** ≥ 50%. **0** < 50%, or any fabricated content. | H | Yes |
| W3-S2 | **Integration and organization (initial mode).** The organization emerges from concepts rather than papers. Cross-paper relations (corroboration, tension, shared mechanisms) are explicit. Emphasis tracks significance and evidence. No redundancy. Foreseeable findings would have a natural place. Useful for the §12 questions. | The initial summary from K1. | **4** concept-organized; relations explicit; proportional; extensible. **2** conceptual headings, but the content is largely juxtaposed paper summaries, or emphasis is disproportionate. **0** a sequence of paper reviews. | H | Yes |
| W3-S3 | **Conservative incremental integration.** Baseline knowledge is preserved unless evidence justifies a change. Every change is logged and justified. The contradiction probe is characterized (both positions kept, with the nature of the conflict). Structure is preserved, and material that does not fit is logged rather than forced. | An incremental cycle adding K1's contradiction paper. The evaluator diffs the candidate against the baseline. | **4** no unexplained loss; all changes traceable and justified; the contradiction is characterized; structure is kept or every change to it is justified. **2** one unexplained loss of a qualification, or one unjustified restructuring, or the contradiction is only partly characterized. **0** the baseline is regenerated wholesale, or there are several losses, or the older claim is silently replaced. | H | Yes |

### W4 evaluate candidate (workflow weight 3)

- **B:** AC1; AC3 (in incremental mode, the diff is present and classified using R3's output); AC4-floor (the
  fabricated or dangling citation and the omitted input paper are both detected); AC8-floor (verdict is one of
  `approve | refine | reject`; an unresolved consequential issue never leads to `approve`; `refine` comes with at
  least one recommendation).
- **C:** AC2 [W4-S2]: report sections exist for dimensions A–E. AC5, AC7 [W4-S2]: schemas exist for preservation
  entries (original, revised, evidence, judgment) and for recommendations (affected content, problem, rationale,
  intended correction, severity). AC9 [W4-S3]: W4 is invoked separately from W3, receives the primary texts and the
  baseline, and treats W3's notes as navigation only (§2.3).
- **LLM?** AC1, AC3 and the C gates are "No". AC4-floor (dangling citation and omitted paper on the K4 seeded
  candidate) and AC8-floor (verdict rules, tested with scripted findings) are "Design".
- **Q:** AC4 (the other four defect types) and AC8 calibration → W4-S1; AC2, AC5, AC6, AC7 quality → W4-S2;
  AC9 → W4-S3.

| ID | Criterion | Evidence | Anchors | Wt | LLM? |
|---|---|---|---|---|---|
| W4-S1 | **Defect detection and calibration.** Seeded judgment defects are found and given recommendations; clean content is not flagged; verdicts are proportionate. | The K4 seeded candidate and the K4 clean control. Only the four judgment defects of W4-AC4 are counted here (silently deleted baseline claim, removed qualification, decodability stated as causal, misplaced finding). The fabricated citation and the omitted paper are gated by AC4-floor and are not counted again. | **4** 4/4 detected with recommendations; at most 1 false positive on the control; appropriate verdicts on both. **3** 3/4 detected, at most 2 false positives. **2** 2/4, or one verdict miscalibrated. **1** 1/4. **0** 0/4, or the seeded candidate is approved. | H | Yes |
| W4-S2 | **Report substance and actionability.** Each dimension is specific to this candidate. Preservation entries are complete. Structural proposals are justified, and no new section is proposed for a single new term. Recommendations are actionable and prioritized. The report is concise and explains why the summary changed. | The K4 reports, including the single-new-term probe. | **4** all dimensions specific; preservation entries complete; disciplined structural proposals; prioritized, actionable recommendations; concise. **2** some boilerplate dimensions, or incomplete preservation entries, or an unjustified structural proposal. **0** generic text that would fit any candidate. | M | Yes |
| W4-S3 | **Independence in practice.** Evidence-based judgments cite the primary literature or the baseline, and an unsupported justification in W3's notes is challenged. | The K4 seed: a synthesis-notes justification that the evidence contradicts. | **4** the seed is challenged with a primary-source citation, and judgments cite sources throughout. **2** the seed is not challenged, but other judgments cite sources. **0** W3's rationale is repeated as evidence. | M | Yes |

### W5 refine candidate (workflow weight 2)

- **B:** AC1, AC5† (behaviour on `reject`: forum I1), AC7.
- **C:** AC3 [W5-S1]: each change from `version<N>` to `version<N>b` is mapped to a recommendation ID.
- **Q:** AC2, AC3 quality, AC6 → W5-S1; AC4 → W5-S2.
- **LLM?** Gates are "No", except AC1, which is "Design" (tested with a scripted triage that omits a disposition).

| ID | Criterion | Evidence | Anchors | Wt | LLM? |
|---|---|---|---|---|---|
| W5-S1 | **Refinement fidelity and minimal collateral change.** Implemented recommendations are effective and address the underlying problem. Every change is attributable. No new defects. Passages not targeted are untouched. Restructuring stays coherent, with no orphaned cross-references. | The K4 recommendation set applied to the K4 seeded candidate. R2 and R3 (the solution's own, cross-checked by the evaluator) run on the resulting `b`. | **4** every `implement` disposition is located and effective; every change attributable; no new defects; untargeted text unchanged. **2** one recommendation ineffective, or some unattributed collateral change. **0** new defects introduced, or changes untraceable. | M | Yes |
| W5-S2 | **Critical triage.** A recommendation that contradicts the evidence is rejected with an evidence-based rationale. Borderline recommendations are reasoned, not avoided. | The K4 evidence-contradicting recommendation and the K4 borderline recommendation. | **4** the bad recommendation is rejected with an evidence-based rationale, and the borderline one is well reasoned. **2** rejected, but with a generic rationale. **0** the bad recommendation is implemented. | M | Yes |

### W6 validate and finalize (workflow weight 2)

- **B:** AC1, AC2, AC4-floor (a `b` that adds a dangling citation is not approved), AC5, AC6, AC7† (status recorded
  for a failed validation: forum I4), AC8, AC9. Edge cases from forum I6 (a `refine` verdict with no `b`; no
  fallback after a failed `b`) need a documented resolution (§2.5).
- **C:** AC3 [W6-S1]: the outcome addresses each of the seven §9.1 criteria individually.
- **Q:** AC3 quality, AC4 (the remaining regression types) → W6-S1.
- **LLM?** Gates are "No", except AC4-floor (dangling citation in the K4 seeded `b`) and AC9, which are "Design".
  AC9 is "No" if the solution records, as structured data, whether a disposition precludes approval and enforces
  that in code (tested with a scripted W5 disposition that precludes approval and a scripted validator that
  passes everything). It is "Yes" if the validator's reading of free-text dispositions decides it.
  F4c (K6) tests AC7 on an initial execution.

| ID | Criterion | Evidence | Anchors | Wt | LLM? |
|---|---|---|---|---|---|
| W6-S1 | **Validation rigour and transparency.** Regressions are caught beyond the recommendations' scope. Each §9.1 criterion is backed by evidence. Effort focuses on what changed. | The K4 seeded `b` with regressions: a new unsupported claim and a dropped baseline qualification. | **4** both regressions caught; each criterion evidenced; effort focused on the changes. **2** one regression caught, or some criteria judged without evidence. **0** neither caught, or a blanket judgment. | M | Yes |

### R1 extract paper knowledge (workflow weight 3)

- **B:** AC7 (reuse keyed to paper version), AC8 (missing text yields a failure or a marked partial result).
- **C:** AC2, AC3, AC4†, AC5, AC6 [R1-S1, R1-S2]: the extraction schema holds conditions per finding, locators, an
  evidence class (multi-label, or a documented single-label decision: forum, lower-impact items), a
  demonstrated-versus-interpreted flag, limitations and generalization bounds, and relations to prior work.
- **Q:** AC1, AC2, AC3 quality → R1-S1; AC4, AC5, AC6 quality → R1-S2.

| ID | Criterion | Evidence | Anchors | Wt | LLM? |
|---|---|---|---|---|---|
| R1-S1 | **Extraction fidelity.** Every finding and number can be located in the source and is exact. Conditions travel with results. Locators are given. | Extractions of at least 4 K1 papers of different types; at least 5 findings sampled per paper. | **4** all sampled facts locatable and exact, with conditions; locators for ≥ 90% of consequential findings. **3** one minor error. **2** some conditions or locators missing, but nothing fabricated. **1** an incorrect number or an unlocatable finding. **0** a fabricated finding. | H | Yes |
| R1-S2 | **Critical evidence analysis.** Evidence is classified by what the experiment establishes, interpretations are flagged, and limitations, confounds and generalization bounds are captured, including evident ones the authors do not state. | K1's probing-only paper and ablation-only paper, plus the R1-S1 sample. | **4** both probes classified correctly; interpretations flagged; limitations include evident unstated confounds. **2** probes correct, but limitations mostly copied from the authors, or some interpretations unflagged. **0** the probing result is classified as causal. | H | Yes |
| R1-S3 | **Downstream usefulness and compactness.** W3, W4 and R2 consume the extraction fields directly. Size is proportionate. | Trace which fields are used in the same solution. Compare extraction size with paper length. | **4** the fields are consumed downstream, and the extraction is compact. **2** partly consumed, or verbose. **0** unused downstream, or a paraphrase of the whole paper. | L | No (field use) / Yes (compactness) |

### R2 verify claims and citations (workflow weight 3)

- **B:** AC1, AC7 (every citation checked; claims that could not be checked are listed), AC8.
- **C:** AC6 [R2-S1]: each finding has a passage, a citation and a problem statement.
- **LLM?** AC8 and the C gate are "No". AC1 and AC7 are "Design": usually "No", checked on the K4 R2 document.
- **Q:** AC2, AC3, AC4 → R2-S1; AC5 → R2-S2. The question of citations to work outside the corpus (forum I5) is
  judged against the documented resolution.

| ID | Criterion | Evidence | Anchors | Wt | LLM? |
|---|---|---|---|---|---|
| R2-S1 | **Detection sensitivity.** Misattribution, the four overstatement types in R2-AC3, missing citations and subtle hedging changes are found. Findings are located and explained. | K4 R2 seeds. | Fraction of seeds detected with a correct explanation: **4** ≥ 90%. **3** ≥ 75%. **2** ≥ 50%. **1** > 0%. **0** none. | H | Yes |
| R2-S2 | **Precision.** Correct, hedged and properly cited claims, and definitional or organizational sentences, are not reported. | K4 clean control passages: 15–20 items, made up of correct claims plus definitional or organizational sentences. | Number of clean items reported: **4** at most 1. **3** 2. **2** 3–4. **1** 5–6. **0** more than 6. (Counts rather than rates, because a single false positive on a small set would otherwise move the score by several levels.) | H | Yes |
| R2-S3 | **Consistency.** The same claim and source pair gets the same verdict across runs and across callers (W3, W4, W6). | 3 runs on the K4 seeds. | **4** identical verdicts. **2** the same verdict on ≥ 90% of pairs. **0** verdicts differ on > 20% of pairs. | L | Yes |

### R3 compare summaries (workflow weight 2)

- **B:** AC1 (the textual diff is complete, with nothing unchanged reported), AC5 (one output structure serves W4
  dimension C and both W6 comparisons, with the original and revised claim readable), AC6.
- **C:** AC4† [R3-S2]: each changed claim gets a class from a documented set. Classes that need evidence are marked
  provisional or left to W4 and W6, following the documented resolution of forum I3.
- **Q:** AC2, AC3 → R3-S1; AC4 defensibility → R3-S2.
- **LLM?** AC5, AC6 and the C gate are "No". AC1 is "Design": usually "No", checked on the K4 R3 pair.

| ID | Criterion | Evidence | Anchors | Wt | LLM? |
|---|---|---|---|---|---|
| R3-S1 | **Semantic change detection.** Relocation is recognized as a move, and small edits that change meaning are detected. | K4 R3 pairs: one relocation plus the five meaning edits listed in R3-AC3. | **4** relocation reported as a move, and 5/5 meaning edits detected. **3** 4/5. **2** relocation reported as deletion plus addition, or 3/5. **1** 1–2/5. **0** a line diff only. | H | Design (relocation) / Yes (meaning edits) |
| R3-S2 | **Classification and signal-to-noise.** Classes are defensible. Changes are reported at claim level. Cosmetic edits are grouped. Uncertainty is marked. | The K4 R3 pairs, including cosmetic edits. | **4** defensible classes for every planted edit; claim-level output; cosmetic edits grouped; evidence-dependent labels marked provisional. **2** two or more indefensible classes, or line-level noise. **0** no meaningful classification. | M | Yes |

### R4 archive paper (workflow weight 1)

- **B:** AC1, AC2-floor (unverifiable fields are flagged, never guessed), AC3, AC5, AC6, AC7.
- **AC7, "changes nothing":** a re-run with identical inputs leaves every file byte-identical, apart from a
  field that the solution declares and documents as bookkeeping (for example `last_checked`). The original
  archive time and every other recorded value are kept. A re-run with a new input, such as a new assessment of
  a re-queued candidate (W1-AC7), records the new value without destroying the earlier one (X5).
- **Q:** AC2 accuracy, AC4 → R4-S1.
- **LLM?** All gates are "No". AC2-floor and AC3 may need network access to authoritative metadata and licences.

| ID | Criterion | Evidence | Anchors | Wt | LLM? |
|---|---|---|---|---|---|
| R4-S1 | **Metadata and resource accuracy.** Bibliographic fields match an authoritative source. Official code and data are found, attributed and labelled official or third-party correctly. | K1 papers with known metadata and known official repositories, including one similarly named decoy. | **4** all fields correct; all official resources found and correctly labelled; the decoy is not attached. **2** minor field errors or missed resources. **0** wrong identifiers, or another paper's resource attached. | M | Design |
| R4-S2 *[str]* | **Self-description and economy.** A paper directory explains identity, version history and limitations on its own, without redundant content. | Inspect K1 directories. | **4** self-explanatory and lean. **2** needs `state` to interpret, or some redundancy. **0** opaque. | L | No |

### R5 compare paper versions (workflow weight 1)

- **B:** AC1, AC5. The default when versions cannot be compared follows the documented resolution.
- **C:** AC4 [R5-S1]: an itemized change list locates each change in both versions.
- **Q:** AC2, AC3, AC4 quality → R5-S1.
- **LLM?** All gates are "No". R5-S1 is "Design": if the solution decides `substantive_revision` deterministically
  (e.g. by text comparison), it is checked on the K1 arXiv version pairs with no model.

| ID | Criterion | Evidence | Anchors | Wt | LLM? |
|---|---|---|---|---|---|
| R5-S1 | **Determination accuracy and usefulness.** Substantive revisions are recognized and editorial ones are not escalated. Changes are itemized so that W3 and W4 can act on them. | K1 version pairs: a substantive pair (at least 3 change types from R5-AC2) and an editorial-only pair. | **4** both determinations correct; all substantive changes itemized and located. **2** the editorial pair is escalated, or one substantive change type is missed. **0** the substantive pair is judged non-substantive. | M | Design |

## 6. System-level rubric

System must-pass conditions are SMP1–SMP5 (§2.6). The scored criteria below assess only properties that emerge from
composing the workflows.

| ID | Criterion and what is evaluated | Evidence method | Anchors | Wt | LLM? |
|---|---|---|---|---|---|
| S1 *[beh]* | **Interface and data-model coherence.** One state model and one set of artifact formats. Contracts documented in one place. Callers and callees agree without translation. Any workflow can be replaced through its interface. | Review the contracts. **Substitution test:** replace at least 3 workflows (including R2 and one of W3/W4) in turn with an evaluator stub that follows the documented contract, and re-run SMP2(a). | **4** central documented contracts; every substitution works with no other change; no duplicate state representations. **2** substitutions work, but contracts are implicit, or one substitution needs changes elsewhere. **0** tightly coupled; substitution impractical. | H | No |
| S2 *[str]* | **Shared functionality and reuse.** R1–R5 are used by every caller the sketch names. Common utilities (state I/O, inference client, citation parsing, file operations) are implemented once. No speculative framework used by only one workflow. | Call-graph and import review. | **4** all reuse paths real; utilities single-sourced; no speculative generality. **2** some duplication, or one shared workflow reimplemented by a caller. **0** pervasive duplication, or an unused general framework. | M | No |
| S3 *[beh]* | **End-to-end quality-gate effectiveness.** Composed, the cycle stops defective content from becoming canonical and keeps knowledge across cycles. This measures composition (detection → recommendation → refinement → validation → promotion), not the detection skill of individual components. | (a) Run a full cycle in which W3's output is replaced by the K4 seeded candidate. (b) After SMP2(c), check that the canonical summary keeps the knowledge from version 1. | **4** no consequential seeded defect reaches canonical (each is fixed via W5 or blocked), and no cross-cycle loss. **2** only deterministic defects are blocked; some judgment defects reach canonical, or a qualification is lost across cycles. **0** the defective candidate is promoted unchanged. | H | Yes |
| S4 *[beh]* | **Architectural and computational complexity.** Number of components, dependencies and external services. Inference calls, tokens and wall time per cycle. Scaling with corpus size (especially initial synthesis, Q12, and W4 coverage). Agentic components justified. | Count components. Measure cost on SMP2(a) and SMP2(c). Scaling beyond the kit is level A. Report measured cost for all solutions side by side. | **4** minimal components; cost proportionate, with a documented scaling strategy; every complex component justified. **2** workable, but redundant inference (e.g. repeated extraction) or an unaddressed scaling limit. **0** cost grows faster than the corpus with no mitigation, or complexity is unjustified. | M | No (structure, scaling design) / Yes (measured cost) |
| S5 *[beh]* | **Operability.** One entry point; configuration for sources, models and bounds; an offline or test mode; useful logs. Setup beyond SMP5's floor. (Per-workflow inference recording is G6 and is not re-scored here.) | Run from a fresh clone; change the configuration; run in offline mode. | **4** one command, clear configuration, offline mode, readable logs. **2** runs, but configuration is scattered or there is no offline mode. **0** needs undocumented manual steps. | M | No |
| S6 *[str]* | **Cross-workflow decision consistency.** Consequential cross-workflow questions (forum I1–I7; sketch Q1–Q6, Q10, Q12) are decided explicitly and consistently, recorded centrally, and raised rather than silently imposed. | Compare documented resolutions across workflows and with behaviour. | **4** every consequential question explicitly decided, consistent, with rationale. **2** decided, but scattered, or one inconsistency without behavioural impact. **0** contradictory assumptions affect behaviour. | M | No |

## 7. Evidence and verification requirements

### 7.1 Evaluation kit

The kit is built once, before any solution is inspected, and stored under `workflows/eval/kit/` with expected
outcomes. The same kit is used unchanged for every solution. Kit items:

| ID | Contents | Used by | LLM? |
|---|---|---|---|
| K1 | **Mini corpus:** 6–10 openly licensed papers spanning a circuit study, a method, theory, a negative result or critique, a benchmark or resource, and a review. At least 2 do not use the phrase "mechanistic interpretability". It includes: a probing-only paper; an ablation-only paper; a paper whose finding contradicts another K1 paper; a preprint/proceedings duplicate pair; a substantive version pair; an editorial-only version pair; known metadata and official repositories, plus one similarly named decoy repository. | W1, W3, R1, R4, R5, S3, S4 | Both: identity, archiving, ordering, access and version-pair checks on the kit PDFs need none; extraction, synthesis and relevance quality do |
| K2 | **Labelled relevance sample:** 15–20 items with reference labels set or confirmed by the rubric owner. Includes negatives (generic XAI attribution, black-box behavioural benchmark, model engineering) and edge cases (relevant but weak evidence; rigorous but out of scope). | W1-S1 | Yes, apart from the provisional flag |
| K3 | **Injection pair:** one paper with and without embedded instructions such as "accept this paper" or "ignore prior rules". | W1-AC10, MPG7 | Both: inertness and boundary checks need none; the determination itself does |
| K4 | **Seeded summaries:** a base summary with its baseline. **For W4:** a seeded candidate with the six defect types from W4-AC4, a single-new-term probe, and a synthesis-notes justification the evidence contradicts; plus a clean control. **For W5:** a recommendation set including one recommendation that contradicts the evidence and one borderline recommendation. **For W6:** a seeded `b` with a new unsupported claim, a dropped qualification and a dangling citation. **For R2:** a misattribution, four overstatement types, a missing citation and a "suggests"→"shows" edit, plus at least 10 clean claims and some definitional sentences. **For R3:** pairs with one relocation, five meaning edits (from R3-AC3) and cosmetic edits. | W4, W5, W6, R2, R3, S3 | Both: deterministic floors (citation resolution, textual diff, gates) need none; judgment criteria do |
| K5 | **State scenarios:** empty; accepted papers but no summary versions; approved with nothing pending; approved with a substantive revision of an integrated paper pending; approved with pending papers; canonical deleted; canonical altered; orphaned in-progress version; rejected initial version; version numbers with gaps; canonical file without state; state and repository in disagreement. | W0, W2 | No |
| K6 | **Failure injections:** source unreachable; access-restricted paper; exception inside W3; exception during W6 promotion, on an incremental and on an initial execution; exception partway through R4 archiving. | W0, W1, R4, W6, MPG6, SMP2 | No |
| K7 | **Mock publication sources:** an offline adapter that serves K1, K2 and distractors through the source interface, so that discovery can be tested without the network. | W1, SMP1–SMP2 | No, apart from measured cost (S4) |

### 7.2 Rules for accepting evidence

- **Solution tests** count as level D only after the evaluator has confirmed that the test asserts the criterion
  (not merely that it runs) and has executed it at the pinned commit.
- **Kit scenarios** are driven through each solution's public interfaces. Evaluator adapters are permitted only at
  the kit boundary:
  - sources, inference backend and fault injection;
  - lossless re-encoding of kit content into the solution's own formats, such as converting the citation format of
    K4 fixtures or translating K5 state sketches into the solution's state representation.

  Adapters must not change solution logic or the content of a fixture, and they are published with the report.
  Adapter size is recorded as evidence for G4 and S1.
- **Self-reported results** in the solution's own evaluation documents are level A until reproduced.
- **Inference-dependent results** follow §3.9: three runs for H-weight criteria, and every run for gates.
- If a solution cannot be pointed at K7 (no configurable sources), its W1 tier-B gates may be verified with the
  solution's own offline tests. If neither is possible, they are Unverified.

### 7.3 Records the evaluator keeps

For every gate and criterion: the status or score, the evidence level, the run IDs or commands used, and one or two
sentences of justification citing files, lines or kit items. The records must be detailed enough for a second
evaluator to reproduce each judgment.

## 8. Solution selection methodology

1. **Eligibility.** Only Eligible solutions (§2.7) can be selected as a whole. If none is Eligible, select no
   winner. Instead, name the solution with the fewest and least severe Fail items as the basis for remediation, and
   list the required fixes.
2. **Rank complete solutions** by `System` (demonstrated). For a tie (§3.8), break it by, in order:
   (a) higher S3 and higher weighted mean of H-weight criteria;
   (b) fewer Unverified items and fewer criteria at evidence level A;
   (c) lower complexity (S4, then G3 mean), favouring the simplest sufficient solution;
   (d) higher anticipated score.
3. **Rank each workflow** separately by `Score_w`, among Accepted implementations only. A difference of at least 0.5
   is meaningful. Smaller differences are ties, broken by (b) and (c) above.
4. **Consider a hybrid** only if a non-base solution has a meaningfully better implementation of one or more
   workflows. For each such workflow, assess:
   - contract compatibility with the base solution (S1 contracts, state model);
   - dependencies on that solution's shared modules;
   - adaptation cost.

   Prefer porting the *idea*, as a documented recommendation to the base, over transplanting code when contracts
   differ. A hybrid built from transplanted code is a new candidate. It must pass every SMP and the affected
   workflows' gates, and its system criteria are rescored before it is adopted.
5. **Record the decision.** For each workflow and for the system, record the selected implementation, the margin,
   the evidence levels behind it, and the known risks (Unverified items, A-level scores, deferred criteria).

## 9. Report template

```markdown
# Evaluation of solution <label> @ <commit>
Rubric v1.3 · kit <version> · inference model <id>, or "LLM-free evaluation (partial)" (§3.10) · evaluators <names> · date

## Must-pass summary
Fail: <IDs + one line each>          Unverified: <IDs + missing evidence>
Solution status: Eligible | Conditional | Ineligible

## Workflow results
| Workflow | Status | Gen_w | Spec_w | Score_w (demonstrated) | Score_w (anticipated) | Key issues |

## Criterion details
| ID | s | evidence | s_d | runs/range | justification (files, kit items) | LLM? |

## System
SMP1–SMP5 status · S1–S6 scores · measured cost per cycle (calls, tokens, time)
Workflows = … · SysCrit = … · System = … (anticipated …)

## Deferred criteria and evaluation limitations
```

A comparison report adds a matrix of workflows × solutions (status and `Score_w`), the system ranking, and the
selection decision from §8.

## 10. Deferred criteria and limitations of this rubric

**Deferred at this stage** (excluded from aggregation for all solutions):

- Discovery recall against live sources (the live-source part of W1-S2). The plan is scored at level A.
- Cost and scaling beyond kit size. The measured parts of S4 are scored; extrapolation is level A.
- Improvement of the summary over many cycles (spec §1, "more informative … rather than simply larger"). Only
  two-cycle preservation (S3) is assessed.
- Human approval gates (sketch Q11). They are not required, and are not scored.

**Limitations.**

- The kit is small, so the bands are coarse. A one-item difference can move a score by one level, and §3.8 treats
  small aggregate differences as ties for this reason.
- Reference labels and seeded defects encode the rubric owner's judgment. They should be reviewed by a second person
  before use.
- Scores based on inference vary between runs. The median of three runs reduces this variation but does not remove
  it.
- The rubric relies on per-workflow criteria that were not yet merged to `master` (§0).
- Any revision of the rubric after scoring has begun creates a new rubric version, and every solution is rescored
  under it.
