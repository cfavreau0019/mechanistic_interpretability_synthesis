# W2_establish_synthesis_baseline — Architecture

Contract: `WORKFLOW_DESCRIPTION.md`. Shared interfaces: `../common/ARCHITECTURE.md`.
Implementation: `workflow_w2.py`, entry point `establish_synthesis_baseline(ctx) -> Baseline(mode, baseline, input_set, n, restored_canonical)`.

## Approach

W2 is **pure, deterministic code** with no model and no network. Every decision follows from recorded state
(W2-Q simplicity).

```
T2.1 latest = state.latest_approved()                         # highest N with status approved → its approved_file
     approved file missing on disk → WorkflowError (cannot proceed safely)
T2.2 canonical exists and is byte-identical to the approved file?
T2.3 if not: atomically write the approved content to research_summary.md; log the operation (provenance, X5)
mode:
  no approved            → initial;     input = all accepted (incl. provisional) papers
  approved               → incremental; input = papers with integration_status = pending   (T2.4)
  input empty            → noop (no N allocated, no files)
T2.5 N = max(numbers in state.versions ∪ numbers found in summary/) + 1
input_set entries carry {paper_id, version}: the exact versions this cycle integrates
```

## Decisions

| Decision | Rationale |
|---|---|
| **`state` is authoritative** for which version is approved (sketch Q10). The canonical file is checked against it and restored from it. | W6 writes `state` before promoting the file, so `state` is never behind. Treating the file as authoritative would let a stray edit to `research_summary.md` redefine the approved science. |
| `pending` is the single source of "unintegrated". | W1 sets it for new papers and substantive revisions. W6 clears it only on approval. So inputs of rejected or incomplete cycles stay pending without extra bookkeeping (T2.4, W2-AC4). |
| N is computed from both `state` and the files on disk. | Guards against reuse even when `state` lost a record (W2-AC5). |
| Provisional papers are included in `input_set` (sketch Q4). | Excluding them would leave them unintegrated indefinitely if full text never becomes available. The provisional flag travels with their extraction (R1), and W4 sees it. Open for review in the forum. |

## Not handled (flagged)

- **Lost state** with summary files present: W2 treats it as an initial execution. It will not adopt an existing
  `research_summary.md` that has no approval record. That is conservative but loses continuity, and needs a
  recovery decision.
- **Repeated rejected cycles** (Q5): a rejected cycle's inputs stay pending, so the next run retries with a new N.
  The architecture does not block automatic retries. W0 records each attempt.

## Verification

| Criterion | Verified by |
|---|---|
| W2-AC1 … AC6 | `tests/test_w2_baseline.py` (decision table, approved-`b` resolution, restoration without a new version, exact input set, N never reused, no stray writes on noop) |
