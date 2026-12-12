# K6: failure injections

Kit v1.0; F4c added in kit v1.2. Solution-neutral specifications. Each fault names *where* it fires, *how* the evaluator injects it at
the kit boundary, and the starting state. Expected outcomes are in `EXPECTED_OUTCOMES.md` (K6).

**Injection mechanisms, in order of preference** (rubric §7.2: adapters only at the kit boundary):

1. The solution's own documented fault-injection or test hook for that point, if it has one.
2. A source fault configured in the K7 adapter (F1, F2).
3. A boundary wrapper: the evaluator wraps the named operation (the workflow's public entry point, the inference
   backend, or the file-system write/rename call used at that point) so that it raises `KitInjectedFault` on the
   N-th call. The wrapper must not change any other behaviour. Record the wrapper and N with the result.

If none can reach the point, the dependent gates are **Unverified**, not Fail (rubric §2.1).

Every fault is run from a clean copy of its starting state. After each run the evaluator checks the SMP4
invariants and then runs the system once more without the fault (recovery run).

## F1 Source unreachable

- **Where:** W1 discovery (T1.3).
- **How:** K7 `faults.unreachable = ["proceedings"]`: every call to that source raises `SourceUnavailable`.
  Variant F1-all: all K7 sources unreachable (for W0-AC2).
- **Starting state:** K5-01 (F1) and K5-04 (F1-all, so that pending papers exist).
- **Phase:** K7 `k1_cycle` / `initial`.

## F2 Access-restricted paper

- **Where:** W1 full-text acquisition (T1.7) and R4 archiving.
- **How:** K7 `faults.access_restricted = ["preprints:1905.10650"]`: full text is refused with
  `status = "access_restricted"`; metadata and abstract are still served. Independently of the fault, the K1 papers
  `michel2019sixteen` and `elhage2022toy` carry a non-redistributable licence: the kit serves their full text only
  from an evaluator-supplied cache, and never allows it to be stored (R4-AC3).
- **Starting state:** K5-01. **Phase:** `initial`.

## F3 Exception inside W3

- **Where:** W3, after the candidate file has been opened or partially written, before W3 returns.
- **How:** boundary wrapper on the file write that creates `research_summary_version<N>.md` (raise after writing the
  first chunk), or on the inference call that produces the candidate text (raise on the second call).
- **Starting state:** K5-04 (incremental; baseline is version 1).

## F4 Exception during W6 promotion

- **Where:** W6 promotion (T6.x): after the target is chosen and validation has passed, during the update of
  `research_summary.md` and integration statuses.
- **How:** boundary wrapper on the write/rename of `summary/research_summary.md` (variant F4a: raise before the
  write; variant F4b: raise after the canonical file is written but before `state` records the integration marks).
- **Starting state:** K5-04 with a W4 verdict forced to `approve` (stub W4 at the inference boundary, or the solution's
  own test hook) so that the run reaches promotion.
- **Variant F4c (initial execution, kit v1.2):** starting state K5-01 with K7 phase `initial` and the W4 verdict
  forced to `approve`; raise as in F4b, after the canonical file is written but before `state` records the approval
  and the integration marks. Then run a recovery cycle with K7 phase `rerun` and the W4 verdict forced to `reject`.
  This checks that a half-finished first promotion never leaves an unapproved file canonical (W6-AC7, SMP4(i)).

## F5 Exception partway through R4 archiving

- **Where:** R4, after the first artifact of a paper directory is written (e.g. the PDF or BibTeX) and before the
  archive is complete and recorded.
- **How:** boundary wrapper on the second file write inside the new paper directory.
- **Starting state:** K5-01 (initial ingestion), or K5-03 with the K7 phase `new_paper` (one new paper).
