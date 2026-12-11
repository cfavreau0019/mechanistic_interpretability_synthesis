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
