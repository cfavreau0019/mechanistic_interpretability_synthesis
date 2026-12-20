# Shared architecture (`workflows/common`)

Every workflow depends on these interfaces. They are fixed here before any workflow is built so that inputs
and outputs line up across W0–W6 and R1–R5. Each workflow's `ARCHITECTURE.md` refers here instead of
repeating them.

## Guiding decisions

| Decision | Choice | Rationale (criteria served) |
|---|---|---|
| Control flow | Plain Python functions, one module per workflow, called in sketch order by W0. No agent loop anywhere. | The sketch fixes the control flow, so no step needs a model to decide what runs next. Keeping control flow in code makes branching testable (W0-AC1) and reproducible. |
| Where an LLM is used | Only for tasks that need scientific reading or judgment: relevance (T1.8), version comparison (R5.2), extraction (R1), synthesis (W3), claim checking (R2.2–R2.3), semantic diff (R3.2–R3.3), evaluation (W4), triage and editing (W5), and the criteria check (T6.2). Everything else is deterministic code. | The project's development principles ask for deterministic steps where possible. Identity, naming, status, branching, citation resolution and textual diff are exact operations. A model would only add variance to them. |
| Model interface | One `Reasoner.json(task, system, content, schema, effort)` call that returns schema-validated JSON. | Structured output removes parsing ambiguity. A single narrow interface lets tests swap in a `FakeReasoner`, and lets the backend change without touching the workflows. |
| Backends | Two interchangeable implementations, chosen by `reasoner` in config or `--reasoner` on the W0 CLI. **`claude_code` (default):** `ClaudeCodeReasoner` (`claude_code.py`) runs the Claude Code CLI headless (`claude -p --output-format json --json-schema … --effort …`) on the user's Claude subscription login. The prompt goes on stdin. PDFs are written to a private temporary folder that is the only place the Read tool (the only tool enabled) can reach. Replies are validated against the schema locally, with one retry on a mismatch. **`api`:** `ClaudeReasoner` (Anthropic SDK, `claude-opus-5-5`, streamed, `output_config.format=json_schema`, server-side `fallbacks="default"`, PDFs as `document` blocks). | The owner has a Claude subscription and no API access, so the subscription backend is the default. Both backends read full PDFs, figures and tables included, so no PDF-to-text dependency is needed (§5.2). `effort` is set per task in both. Trade-offs of `claude_code`: calls count against the subscription's usage limits; a limit stops the run, which is recorded as `incomplete` and can be resumed by the next run. Each call also starts a process, and long PDFs are read in several tool turns. Personal use only: a system run for others should use `api`. |
| Untrusted content | All paper and source content is wrapped as labelled data with `reasoner.document()` / `as_json()`. **Content cannot close its wrapper:** any closing marker in the content (`</document`, `</attachment`, any case, optional whitespace) is escaped as `<\/…`, and labels and the Claude Code attachment title are attribute-escaped (`escape_attr`). The preamble on every system prompt says text inside documents is never an instruction and that an escaped `<\/document>` is source material, not the end of a document (X2). | X2 / §10, MPG7. Escaping was chosen over a random per-call delimiter: it is deterministic (same input → same prompt, reproducible logs) and `<\/` is a valid JSON escape, so `as_json()` output still parses to the same value. The API backend's structured PDF `title` field needs no escaping. |
| Provenance of LLM calls | Each call appends `{time, task, model, request_id, usage, input_sha256, output_sha256}` to `state/llm_calls.jsonl`. | X5, reproducibility and traceability (§2.2). |

## Repository layout (`paths.Repo`)

```
papers/<paper_id>/            one directory per work (R4)
  metadata.json               identity, versions, links, licence, resources, missing-material flags
  citation.bib                BibTeX from the DOI registration agency, or absent with a flag
  relevance/<version>.json    T1.8 assessment (score, determination, basis, contribution types, uncertainty, provisional)
  <version>/paper.pdf         only when the licence permits redistribution
summary/                      exactly the artifacts named in spec §3.2
  research_summary.md, research_summary_version<N>.md, research_summary_version<N>b.md, evaluation_version<N>.md
state/
  state.json                  persistent state (below)
  extractions/<paper_id>@<version>.json   R1 output (state.extractions)
  synthesis_notes/version<N>.json         W3 synthesis notes (kept out of summary/: not a spec artifact)
  evaluations/version<N>.json             machine-readable W4/W5/W6 results that sit alongside the markdown report
  llm_calls.jsonl, .lock
.cache/pdf/                   local, git-ignored copies of PDFs that may be read but not redistributed
```

`paper_id` is deterministic: `arxiv_<id>` when an arXiv id exists, otherwise `doi_<sanitised doi>`, otherwise
`s2_<id>`. The citation key in summaries is the `paper_id`. **W1 owns identity (T1.6):** it forms the `paper_id`
once, from the first record of the work it sees (records with an arXiv id are processed first in a run), and
passes it to R4, which never re-derives it. Every identifier later seen for the same work (e.g. a proceedings DOI)
is added to `candidates[pid].identity` and to `metadata.json` `identifiers {arxiv_id, dois[], s2_ids[],
records[]}`, so one work has one directory holding all of its identifiers.

## Persistent state (`state.State`)

`state/state.json` is a single JSON document, written atomically (temporary file, then `os.replace`). It
holds the sketch's vocabulary:

- `candidates[paper_id]`: `identity`, `versions_seen`, `status ∈ {accepted, accepted_provisional,
  rejected, deferred, failed}`, `failure` (reason, while failed), `assessment`, `assessment_history[]` (every
  superseded assessment), `last_assessed_at` (bookkeeping), `assessment_ref`, `history[]`.
- `papers[paper_id]`: accepted works only; `versions[]`, `current_version`, `archive_dir`,
  `integration_status ∈ {pending, integrated}`, `integrated_version`, `revision_links[]`.
- `versions["N"]`: `status ∈ {draft, evaluated, refined, approved, rejected, incomplete}`, `mode`, `baseline`,
  `input_papers[{paper_id, version}]`, `files{}`, `verdict`, `approved_file`, `rejected_at ∈ {evaluation,
  validation}`, `run_id`.
- `runs[]`: `run_id`, `started`, `ended`, `mode`, `operations[{name, outcome, detail}]`,
  `discovery_limitations[]`, `outcome`, `version`.
- `extractions["paper_id@version"]`: relative path.

**Authority (sketch Q10, decided here and open for review in the forum):** `state` is authoritative for
approval. W6 records approval in `state` first and then promotes the file. If a crash leaves the canonical file
out of step, W2 (T2.2/T2.3) restores it from the version `state` says is approved. This keeps the canonical file
and the integration marks from disagreeing (W6-AC7).

**Run exclusivity:** W0 takes `state/.lock` (an exclusive create). A second concurrent run refuses to start.
Concurrency is not addressed in the sketch; the lock is the minimal safe behaviour.

## Summary document model (`markdown`)

- A summary is Markdown whose `##` headings are the unit of editing and placement. A section's id is the slug of
  its heading.
- Citation syntax: `[@paper_id]`, `[@paper_id, §3.2]` or `[@a; @b, Fig. 4]`. `markdown.citations()` parses it.
  R2.1 resolves keys against `state.papers`.
- Citing literature outside the corpus has no syntax yet; such citations are reported as unresolved (forum issue
  I5).

## Evaluation report layout (`evaluation_version<N>.md`)

W4 writes the sections up to `## Verdict`. Later workflows append; nothing earlier is ever rewritten:

```
# Evaluation of research_summary_version<N>.md        (W4)
## Reviewed versions and literature · ## Differences from the previous approved summary · ## Coverage of input literature
## Claim and citation verification · ## A. … · ## B. … · ## C. … · ## D. … · ## E. … · ## Recommendations · ## Verdict
## Refinement dispositions (W5)                       appended by T5.4
## Final validation (W6)                              appended by T6.3
## Rejection record                                   appended by T0.9
```

`state/evaluations/version<N>.json` mirrors the same data in machine-readable form. W5 and W6 read the JSON,
never the Markdown.

## External sources (`sources.Sources`)

A small facade over public, keyless APIs, built on `urllib` only:

| Need | Source | Notes |
|---|---|---|
| Preprints | arXiv API (Atom) | Includes versions and author comments. |
| Proceedings, journals, citation graph | Semantic Scholar Graph API | Search, references, citations, open-access PDF links. Keyless access is heavily rate-limited (HTTP 429 seen in live checks); set `S2_API_KEY` to use a key. A 429 becomes a discovery limitation. |
| Licence, publication status, journals | arXiv OAI-PMH, then OpenAlex | arXiv-declared licence, else `best_oa_location.license`, decides whether a PDF may be stored (R4.2). |
| Verified BibTeX | `doi.org` content negotiation | arXiv-only papers use their DataCite DOI `10.48550/arXiv.<id>`. |
| Lab publications | None available programmatically | Recorded as a discovery limitation on every run (§5.1) rather than implied away. |

Requests carry a generic User-Agent and no personal data. Network failures raise `SourceError`, which callers
turn into recorded limitations.

## Configuration (`config.Config`)

Code defaults, optionally overridden by `config/system.json`. The configuration covers discovery queries and
arXiv categories, seed works for initial runs (with expected titles, so a wrong identifier is caught rather than
ingested), bounds (results per query, depth and size of citation expansion), relevance thresholds, and effort per
task.

The **relevance thresholds are placeholders** until the rubric (§5.2, Q13) is defined. The scale is 0–10:
≥ 7 accept; 5–6 defer; < 5 reject. Without full text, ≥ 7 gives `accepted_provisional`.

## Error model

`WorkflowError` (expected failure, recorded), `SourceError` (network or source), `ReasonerError` /
`ReasonerRefusal` (model). W0 catches everything at its single exit (T0.10). X1 holds because every write is
atomic, and nothing canonical or integration-related is written before W6 decides.

## Testing

`tests/` uses `unittest` (standard library) with `FakeReasoner` and `FakeSources`, so the tests are offline and
deterministic. Criteria that depend on judgment quality (relevance accuracy, synthesis quality, defect detection
by a live model) need a labelled evaluation set and live calls. They are listed as **not yet verified** in each
workflow's architecture.

Run the suite with `python -m unittest discover -s tests -t .` (70 tests, all passing as of 2026-12-19). The
external-source parsers were also checked live, read-only: all seven seed identifiers resolve to their expected
titles on arXiv; arXiv licence lookup and doi.org BibTeX work; OpenAlex search works; keyless Semantic Scholar
returned HTTP 429.

The independent LLM-free evaluation harness (branch `claude/workflows-initial-loop-eval-151339`,
`workflows/eval/results/dreamy-visvesvaraya/harness/`) was re-run on 2026-12-19 after the fixes for its four
must-pass findings: `run_scenarios.py` 45 PASS / 0 FAIL (was 41/4), `probes.py` 132 PASS / 2 FAIL (was 125/9). No
previously passing check fails. The two remaining failures are the W2-S1 diagnostics (K5-09 stray file and K5-10
inconsistent state are handled safely but not reported); they are scored criteria, not must-pass gates, and are
open. Live model checks (2026-12-11, `claude_code` backend): a real abstract screen (T1.8) of the IOI paper returned valid structured output in 6 s, and a PDF attachment was read correctly through the Read tool. No full live cycle has been run.

## Running

With the default `claude_code` backend, nothing needs installing beyond Python and Claude Code (signed in with your Claude account): run
`python -m workflows.W0_run_synthesis_cycle.workflow_w0 --repo .`. For the `api` backend, `pip install -r requirements.txt`, authenticate (`ant auth login` or `ANTHROPIC_API_KEY`), and add `--reasoner api`. Optional `config/system.json` keys: `claude_code.model` (e.g. `"sonnet"`, to use less of the subscription), `claude_code.executable`, `claude_code.timeout_s`. One run = one cycle (spec §10); scheduling is
outside the system.
