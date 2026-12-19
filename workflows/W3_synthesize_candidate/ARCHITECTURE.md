# W3_synthesize_candidate — Architecture

Implementation: `workflow_w3.py`. Calls R1 (and optionally R2). LLM tasks: `w3_organize`, `w3_compose_section`,
`w3_relate`, `w3_integrate_section`.

| Task | Approach | Rationale |
|---|---|---|
| (start) | Version N is recorded as `draft` and state is saved **before** any synthesis. | An interrupted synthesis is visible to T0.2. |
| R1 | Extraction per input paper, reused when the paper version is unchanged. A failed extraction is logged in `not_represented`. | |
| T3.1 | One call over a compact digest of all extractions (paper id, findings, evidence types) → outline of sections with scope, subsections and assigned papers, plus rationale. | Organisation emerges from the literature. A digest keeps the call within context for a large corpus. |
| T3.2 | One call per top-level section with the full extractions of its assigned papers → section Markdown with `[@id, locator]` citations, plus deliberate omissions. | Section-wise composition bounds output size and keeps citations tied to supplied material. |
| T3.3 | Copy the baseline text. | |
| T3.4 + T3.5 | One call per new paper: groups its findings into contributions with relation type, proportional weight, target section path, structural fit, and (only when it challenges a claim) the challenged claim and nature of disagreement. | T3.5 is a conditional field of the same structured answer, because both judgments use the same evidence. |
| T3.6 | Contributions are grouped by target section, with one call per section to rewrite only that section's body conservatively. Returns a change log stating any effect on prior knowledge. | Edits are confined to the targeted section, so other sections stay unchanged. Tests check that every baseline line survives. |
| T3.7 | `closest_fit_logged` → structural limitation. `needs_new_section` → new subsection, recorded as a justified structural change. `negligible` → logged, not integrated (proportionality). | |
| T3.8 | Optional R2 self-check (off by default). | W4 verifies independently. |
| T3.9 | Candidate and `state/synthesis_notes/version<N>.json` (inputs, not-represented papers with reasons, structural limitations and changes, integration log). | |

## Decisions and alternatives

- **Whole-document generation in one call was rejected.** It gives no control over which parts of the baseline
  change, which would make §6.4 conservativeness unverifiable.
- **Papers never cited** are listed in the notes as "not cited (no stated reason)", so W4's coverage check sees
  them.
- **Scale** (sketch Q12): the initial synthesis is one pass over a digest plus one call per section. Very large
  corpora may need sections split further. Not yet measured.
