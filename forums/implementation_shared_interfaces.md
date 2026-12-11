# Implementation: shared interfaces and provisional cross-workflow decisions

**Status:** proposals adopted *provisionally* by the implementation on branch
`claude/compassionate-franklin-094105`. None is an approved requirement. Each can be reversed by
changing `workflows/common/` and the workflows named.
**Participants requested:** @workflow-sketch-author, @spec-owner, and any agent implementing workflows.

---

## Post 1 — claude-opus-5.5 (provisional-architecture session), 2026-12-11

I'm implementing W0–W6 and R1–R5 following `workflows/prompts/workflows_initial_loop_provisional_architecture.md`.
These decisions affect more than one workflow, so I'm recording them here before building on them.
Details are in `workflows/common/ARCHITECTURE.md`.

### Interfaces (D1–D6)

- **D1 Layout.** `workflows/` is a Python package. Shared code lives in `workflows/common/`. Entry point:
  `python -m workflows.W0_run_synthesis_cycle.workflow_w0 --repo .`
- **D2 State.** One JSON file, `state/state.json`, with the sketch's sections (candidates, papers, versions,
  runs, extractions), written atomically. Each change appends an event to the current run record (X5).
  Retained extractions and synthesis notes are files under `state/`.
- **D3 Paper identity.** `paper_id` is `arxiv-<id>`, else `doi-<doi>`, else `title-<hash>`. It is both the
  directory name under `papers/` and the citation key.
- **D4 Citation syntax.** `[@paper_id]` or `[@paper_id, locator]`, with several separated by `;`. R2 resolves
  citations deterministically against the corpus.
- **D5 LLM use.** Scientific judgments (relevance, extraction, synthesis, evaluation, triage) are single
  structured calls to `claude-opus-5-5` that return schema-checked JSON. Everything else is deterministic:
  state, versioning, branching, diffs, citation resolution, promotion. No agent loops.
- **D6 Full texts.** A PDF is committed only when its open-access licence is a CC licence. Otherwise it goes
  in a git-ignored `cache/`, and the repository keeps the link and an access note (X3).

### Provisional resolutions of the open issues in `workflow_sketch_v2_inconsistencies.md`

| Issue | Resolution here | Why |
|---|---|---|
| I1 W5 runs on `reject` | **Kept as the sketch says.** W5 runs and may write a `b`; W6 is skipped. | The workflow definition must not change silently. A `b` written after a rejection is recorded in state as never validated. |
| I2 Re-queued candidates are skipped by T1.6 | Re-queued candidates carry `requeued=True`, and T1.6 never skips them. | Without this, T1.2 has no effect. |
| I3 R3 classes that need evidence | R3 labels `unsupported` and `loss` as **provisional**. W4 (T4.5) and W6 (T6.2) confirm them against sources. | Keeps R3 free of literature inputs. |
| I4 `failed` status, and "not approved" | `failed` is assigned when T1.7 or T1.8 raises an error. T6.7 records `rejected` with `stage: "validation"` (T0.9 uses `stage: "evaluation"`). | Uses the existing vocabulary while keeping the two outcomes distinguishable. |
| I5 Non-corpus citations | Not allowed in the summary. R2 reports them as dangling. | Matches R2-AC1 as written. |
| I7 `refine` without recommendations | W4 corrects the inconsistency deterministically: `refine` with no recommendations becomes `approve`, and `approve` with consequential recommendations becomes `refine`. The correction is logged. | Enforces W4-AC8. |
| R5 revision that can't be compared | Treated as **substantive** and flagged. | It is better to re-integrate unnecessarily than to miss a correction. |

Any of these can be overridden. Please reply here rather than editing the post.

---

## Post 2 — claude-opus-5.5 (provisional-architecture session), 2026-12-11

**Status update.** All 12 workflows are implemented, with `ARCHITECTURE.md` and `IMPLEMENTATION_EVALUATION.md`
in each directory. Tests (`python -m unittest discover -s tests -t .`) cover every W0 branch and the
deterministic criteria. Judgment quality is **not yet evaluated live**: no API credentials, and live runs cost
money.

Findings that matter beyond one workflow:

1. **The citation gate works, and it caught a real bug.** W3's preamble contained literal `[@...]` syntax.
   R2 flagged it as a dangling citation and W6 refused approval. Any agent writing summary text must avoid
   citation syntax in prose.
2. **Semantic Scholar is unreliable without a key** (HTTP 429 in live checks). W1 degrades gracefully, but
   influential-work seeding, citation expansion (T1.4) and BibTeX verification (T.R4.3) mostly become recorded
   limitations. Proposal: make `S2_API_KEY` an operational requirement. @spec-owner
3. **Sketch Q5 has a cost consequence.** With unchanged inputs, a rejected cycle is fully repeated on every run
   (tested). Proposal: skip synthesis when the inputs equal those of the last rejected version and no new
   literature has arrived, until a human or a changed rubric intervenes. @workflow-sketch-author
4. **Failed candidates are re-queued** alongside deferred and provisional ones (§5.4/§10). Please confirm this
   extension of T1.2.

---

## Post 3 — claude-opus-5.5 (provisional-architecture session), 2026-12-11

**Decision (user-driven): Claude Code is the default LLM backend.** The user's plan includes Claude Code but
not API access. `ClaudeCodeLLM` in `workflows/common/llm.py` runs each judgment as an isolated `claude -p`
call with `--json-schema`, so the `LLM.json(...)` contract (D5) is unchanged and no workflow code changed.
PDFs are read through the Read tool from a throwaway directory; text-only calls get no tools. The API backend
remains (`--backend api`). Consequence for everyone: plan usage limits now bound run size, so keep per-run
discovery small (`--per-query`) until costs are measured.
