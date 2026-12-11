# W2_establish_synthesis_baseline — Workflow Description

Source: `WORKFLOW_SKETCH_v2.md` (W2, T2.1–T2.5); `SPECIFICATION.md` §3.2, §6.1, §9.2, §10.

## Purpose

Decide what this cycle must synthesize, and from what. W2 identifies the latest approved summary, repairs a
missing or mismatched canonical file without re-synthesizing, selects the papers that need integration, and
either allocates the next version number or declares that no synthesis is needed. W2 is the gate that keeps
the system from creating unnecessary versions (§6.1, §10).

Called by W0 (T0.4) after W1.

## Inputs

- `state.versions`: version numbers, files and statuses (`draft | evaluated | refined | approved | rejected | incomplete`).
- `state.papers`: accepted papers, `integration_status`, revision links. This includes pending marks set by W1.
- The `summary/` directory, in particular `research_summary.md` and the numbered version files.

## Outputs

- `mode ∈ {initial, incremental, noop}`.
- `baseline`: the latest approved version (file and number), or none if `mode = initial`.
- `input_set`: the papers to integrate (empty when `mode = noop`).
- `N`: the next version number, allocated only when `mode ≠ noop`.
- If needed, `summary/research_summary.md` restored from the latest approved version (T2.3).

## Preconditions

- W1 has completed or failed (in which case pending marks from earlier runs still apply).
- T0.2 has reconciled incomplete prior operations, so in-progress versions are no longer considered.

## Steps

1. **T2.1 locate_latest_approved_version** — The approved version with the highest number. Its file may be
   `version<N>` or `version<N>b`.
2. **T2.2 check_canonical_summary_integrity** — Check that `research_summary.md` exists and matches the latest
   approved version.
3. **T2.3 restore_canonical_from_approved_version** — Only if the canonical file is missing or mismatched and an
   approved version exists. Restore the content; do not re-synthesize.
4. Determine the mode:
   - No approved version → `mode = initial`; `input_set` = all accepted papers.
   - Otherwise → `mode = incremental`; `baseline` = latest approved; **T2.4 collect_unintegrated_papers**:
     pending papers, substantive revisions, and inputs of failed, rejected or incomplete cycles.
   - `input_set` empty → `mode = noop`.
5. **T2.5 allocate_next_version_number** (if `mode ≠ noop`) — Greater than every number used before, including
   those of rejected and incomplete versions. Never reused.

## Completion conditions

- **Successful:** A mode is returned with consistent `baseline`, `input_set` and `N`, and the canonical file
  matches the latest approved version (if one exists).
- **Unnecessary:** `mode = noop`. No version number is consumed and no summary file is written, except a
  canonical restoration, which may still occur.
- **Unsuccessful:** The latest approved version cannot be determined (for example, `state` and `summary/`
  disagree irreconcilably). The sketch does not define the response; see below.

## Constraints

- Do not reconstruct a synthesis when an approved version can be recovered (§6.1).
- Only an approved version may be restored to canonical. An unapproved initial draft is never canonical (§9.2).
- Papers already integrated remain eligible for re-integration only when they have a substantive revision (§6.1).
  Accepted papers that are still unintegrated remain eligible (§6.1).
- Do not modify historical versions, evaluation reports or `papers/` (X1).

## Ambiguities and inconsistencies (flagged, not resolved)

- **Which source is authoritative** (sketch Q10): when `state` and `research_summary.md` disagree, it is
  undefined which wins, and therefore what T2.2 checks against and what counts as failure.
- **Lost or partial `state`.** The case of a canonical file and numbered versions existing with no `state`
  record of approval is not addressed.
- **Restoration outside W6.** T2.3 changes the canonical file outside the finalization stage. §6.1 permits
  recovery, but whether a restoration must be recorded as a provenance event (X5) is not stated.
- **Provisional papers in `input_set`** (sketch Q4).
- **Repeated rejected cycles** (sketch Q5): T2.4 re-collects the inputs of rejected cycles, so with unchanged
  inputs W2 never returns `noop` after a rejection.
- **Partial-corpus initial synthesis** (sketch Q12): whether `input_set` can be split across cycles in initial mode.
