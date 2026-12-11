# Shared architecture (`workflows/common/`)

These cross-workflow decisions are provisional. They were raised in
`forums/implementation_shared_interfaces.md` (D1–D6 and the resolutions of I1–I7) and can be reversed there.

## Principles applied

- **Deterministic by default.** Branching, state, versioning, identity, diffs, citation resolution, promotion
  and repository I/O are plain Python (standard library only). They are reproducible and testable without
  network access or an LLM.
- **One structured LLM call per scientific judgment.** Relevance, extraction, synthesis, semantic change
  classification, claim support, evaluation dimensions, triage and validation each go through `LLM.json(task,
  system, content, schema)`, which returns schema-conforming JSON. There are no agent loops and no free-text
  parsing.
- **Deterministic guards around judgments.** Examples: W4's verdict consistency guard, W6's hard gates,
  the R2 citation resolver, and W5's check that every implemented recommendation was actually applied.

## Modules

| Module | Responsibility | Used by |
|---|---|---|
| `state.py` | The sketch's `state` (candidates, papers, versions, runs, extractions) in `state/state.json`. Atomic writes. Every mutation through its helpers logs an event in the current run record (X5). | all |
| `repo.py` | Artifact paths and names (§3.2), version-number discovery, full-text lookup (repository copy or local cache). | all |
| `text.py` | Citation syntax `[@paper_id, locator]`, Markdown sections, sentence-level claims, an "empirical-looking" pre-filter. | W3–W6, R2, R3 |
| `identity.py` | `paper_id` (arXiv id → DOI → title hash) and cross-identifier matching. | W1, R4 |
| `sources.py` | arXiv API and Semantic Scholar Graph API clients (urllib). They return uniform candidate records. | W1, R4 |
| `llm.py` | Three interchangeable backends behind one `json(task, system, content, schema)` call: `ClaudeCodeLLM` (default; runs `claude -p` with `--json-schema`, so it uses the plan Claude Code is signed in with and needs no API access), `ClaudeLLM` (Anthropic SDK: structured outputs, streaming, server-side refusal fallback), and `ScriptedLLM` (deterministic stand-in for tests). All use `claude-opus-5-5`. Also schema helpers, `<source>` wrapping and shared scientific-standards text. | all judgment tasks |

## Repository layout produced

```
papers/<paper_id>/metadata.json         identity, versions, access, missing items, resources (written last)
papers/<paper_id>/citation.bib          only if verified against authoritative metadata
papers/<paper_id>/versions/<v>/         relevance_assessment.json, paper.pdf (only if CC-licensed)
summary/research_summary*.md            §3.2 names; evaluation_version<N>.md accumulates W4, W5, W6 sections
state/state.json                        persistent state; run records with event logs
state/extractions/<paper_id>__<v>.json  retained R1 extractions
state/synthesis_notes/version<N>.json   W3 notes (navigation aid for W4)
cache/                                  non-redistributable full texts (git-ignored)
```

## Consequential decisions and alternatives considered

1. **One JSON state file instead of a database.** The expected state size is thousands of records. A single
   atomically replaced file is the simplest option that keeps X1 and stays diff-able in git. If concurrent
   runs are ever needed, this needs a lock (concurrency is unaddressed by the spec; see W0).
2. **Claude reads PDFs directly** instead of local PDF-to-text extraction. The API backend sends them as
   document blocks; the Claude Code backend copies them into a throwaway directory and allows only the Read
   tool there. This avoids a dependency and keeps figures and tables available for locators. It costs more
   tokens per call.
3. **Claude Code as the default backend.** The user's plan includes Claude Code but not API access. Each
   call runs in an isolated, non-persistent session: `--restricted` (no code-running tools, user and project
   settings ignored), `--strict-mcp-config` (no MCP servers), no tools for text-only calls, and only Read for
   PDF calls. Trade-offs: plan usage limits (a call that hits one fails and W0 closes the run `incomplete`),
   no `max_tokens` control, and a few seconds of start-up per call. The API backend stays available with
   `--backend api`.
4. **Citation keys are corpus ids.** This makes R2.1 a deterministic lookup and the evidence trail
   mechanical. Literature outside the corpus cannot be cited (forum I5).
5. **Model choice.** `claude-opus-5-5` for every judgment, with effort tuned per task (low for screening,
   medium for checks, high for synthesis and evaluation). Smaller models were not tried: quality is the
   priority, and no evaluation yet shows a cheaper configuration holds quality.
6. **Prompts carry the spec's scientific standards** (`SCIENTIFIC_STANDARDS`) and label source material as
   data (`DATA_NOT_INSTRUCTIONS`, X2). All external text is wrapped in `<source>` tags.

## Evaluation approach (all workflows)

- **Deterministic criteria** (branching, file and state effects, idempotence, failure containment,
  version numbering, identity, licence handling, diff mapping, citation resolution, guards) are tested by
  `tests/` with `ScriptedLLM` and in-memory sources: `python -m unittest discover -s tests -t .`.
- **Judgment criteria** (relevance accuracy, extraction faithfulness, synthesis quality, defect detection,
  triage quality, validation rigour) require live LLM runs on labelled or seeded inputs. Their method is in
  each workflow's `IMPLEMENTATION_EVALUATION.md`. They have **not been run**: a full run uses plan
  usage (or API credit) and needs the user's go-ahead. Only the backend itself has been checked live.
