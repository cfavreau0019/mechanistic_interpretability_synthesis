# R1_extract_paper_knowledge — Architecture

Contract: `WORKFLOW_DESCRIPTION.md`. Shared interfaces: `../common/ARCHITECTURE.md`.
Implementation: `workflow_r1.py`, entry point `extract_paper_knowledge(ctx, paper_id, version=None)`.

## Approach

```
extract_paper_knowledge(paper_id, version):
  if state.extractions has paper_id@version and the file exists: return it            # reuse (R1-AC7)
  blocks, basis = corpus.source_blocks(paper_id, version)        # PDF if obtainable, else abstract
  T.R1.1–T.R1.6  one structured LLM call (schema below)
  T.R1.7         write state/extractions/<paper_id>@<version>.json; record it in state.extractions
  if basis != full_text: extraction.provisional = true; every finding is marked as coming from the abstract
```

**One call covers T.R1.1–T.R1.6.** The six tasks are facets of a single reading of one paper. Separate calls would
re-read the PDF six times and could disagree with one another. The schema keeps each task's output separate,
so each task stays individually inspectable.

| Task | Schema field | Note |
|---|---|---|
| T.R1.1 | `research_context{questions, assumptions, models, datasets_tasks, methods}` | |
| T.R1.2 | `findings[].{statement, kind, quantitative, conditions, locator}` | Exact numbers with units; `conditions` is required (R1-AC2). |
| T.R1.3 | `findings[].evidence_types[]` (multi-label), `evidence_strength` | Multi-label because the classes overlap (`replicated` + `intervention`). This settles R1's flagged ambiguity at the design level. Adds `theoretical` for proofs. |
| T.R1.4 | `findings[].status ∈ {demonstrated, author_interpretation, speculation}` | |
| T.R1.5 | `limitations, negative_results, confounds_and_alternatives, generalization_bounds` | The prompt asks for the reader's own critical view as well as the authors' stated limitations (R1-AC6). |
| T.R1.6 | `relations[]` | Free-text `work`: not limited to the corpus. |

## Decisions

- **The model reads the PDF directly** (document block) rather than text extracted by a library, so tables and
  figures stay available for locators (R1-AC3). No PDF library is needed.
- **Provisional extractions** (no full text) are allowed but marked (`provisional: true`, `basis: metadata`).
  Whether they may feed synthesis is sketch Q4; W3 passes the flag through, and W4's coverage check sees it.
- **Failure:** no PDF and no abstract → `WorkflowError`. Nothing is inferred from the title alone (R1-AC8).
- Effort is `high`: extraction quality bounds the quality of synthesis and evaluation.

## Verification

| Criterion | Verified by |
|---|---|
| R1-AC7 | `tests/test_r_routines.py` (reuse for the same version; new extraction for a new version) |
| R1-AC8 | `tests/test_r_routines.py` (no content → error; abstract-only → provisional) |
| R1-AC1–AC6 | Schema enforces the fields; faithfulness and correct evidence classification are **not yet verified** (needs spot checks against real papers). |
