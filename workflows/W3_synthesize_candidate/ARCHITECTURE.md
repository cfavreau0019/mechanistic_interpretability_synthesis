# W3_synthesize_candidate — Architecture

Contract: `WORKFLOW_DESCRIPTION.md`. Shared interfaces: `../common/ARCHITECTURE.md`.
Implementation: `workflow_w3.py`, entry point `synthesize_candidate(ctx, baseline: Baseline) -> notes`.

## Control flow

```
state.versions[N] = draft (input papers, baseline, run)            # visible to T0.2 if the run dies
R1 for each input paper (reuse by version); failures → notes.not_represented
initial:
  T3.1 one call over all paper digests → sections[{heading, scope, paper_ids}] + rationale
  T3.2 one call per section (outline + that section's digests) → section body + papers not represented
incremental:
  T3.3 split the baseline into '##' sections
  per input paper: T3.4 one call (baseline + digest) → contributions[{relation, weight, target_section, challenged_claim}]
                   T3.5 per challenging contribution: one call with both sides' extractions → nature + framing
  T3.7 contributions with no matching section → one placement call: existing section, or a new section with
       an explicit justification; the limitation is always logged
  T3.6 group contributions by section → one edit call per affected section (conservative-edit prompt)
       guard (code): baseline citation keys that vanished from a section without a removal/correction change → guard_flags
compose header; papers in input_set never cited → notes.not_represented (reason recorded)
T3.8 R2 with check_support=False (citation resolution only)
T3.9 write research_summary_version<N>.md + state/synthesis_notes/version<N>.json; state files
```

## Decisions

| Decision | Rationale against criteria |
|---|---|
| **The section is the unit of editing.** One edit call per affected section receives every contribution aimed at it. | Coherent edits that consolidate rather than append (W3-Q integration depth). Untouched sections are byte-identical, so the W4 diff shows only real changes (W3-AC1, W3-AC5). Cost grows with affected sections, not findings. |
| **Initial synthesis in two stages: outline, then one call per section.** | Partly answers Q12 (scale): no single call has to write the whole summary. The outline stage enforces a conceptual organization (W3-AC7) before any prose exists. |
| T3.4 and T3.5 are separate calls. | T3.5 needs the extraction of the *challenged* papers as well as the new one, to tell genuine contradiction from differences in method or conditions (W3-AC6). |
| **Deterministic citation-loss guard.** | A cheap, exact check behind W3-AC5. It does not block; it records `guard_flags` for W4 to examine. Blocking would be W3 judging itself, which W4 does independently. |
| Coverage computed in code. | "Represented" = cited at least once. Anything else is listed with a reason (W3-AC2). This also makes the proportionality-versus-coverage tension (W3 flagged ambiguity) visible instead of silent. |
| Synthesis notes live in `state/`, not `summary/`. | They are not a spec artifact (§3.2). W4 may read them for navigation only. |
| Every prompt carries the citation and epistemic rules (`CITATION_RULES`). | W3-AC3 and W3-AC4. The rules come from §2.2 and §6.2. |
| The candidate header is regenerated each cycle and says "Not canonical until approved". | A reader of a candidate cannot mistake it for the canonical summary (§6.5). |

*Alternatives considered:* (a) one call rewriting the whole document per cycle: simplest, but it rewrites
untouched text, making preservation harder to verify (W3-AC5); rejected. (b) An agentic loop that edits until
satisfied: needless complexity, and it blurs the line between synthesis and evaluation (§7.1); rejected.

## Limitations

- After a rejected *initial* cycle, the next initial synthesis starts afresh. The rejected draft is not reused
  (flagged ambiguity; this is the simple and safe choice).
- New sections from T3.7 are appended at the end of the document. Moving them into place is left to W5, where
  restructuring is allowed.
- Provisional (abstract-only) papers are synthesized with their `provisional` flag visible in the digest. Whether
  they should be excluded is sketch Q4.

## Verification

| Criterion | Verified by |
|---|---|
| W3-AC1, AC2, AC5 (guard), AC8 | `tests/test_w3_to_w6.py` (only version N files written, baseline untouched, uncited input reported, citation loss flagged, notes complete) |
| W3-AC3 (resolution part) | T3.8 self-check plus `tests/test_r_routines.py` |
| W3-AC3 (support), AC4, AC6, AC7 | Enforced by prompt and schema only. **Not yet verified:** needs a seeded literature set and a live model. |
