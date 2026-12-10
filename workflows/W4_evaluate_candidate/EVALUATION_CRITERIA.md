# W4_evaluate_candidate — Evaluation Criteria

The strongest test of W4 is a seeded candidate: a summary into which known defects have been planted. A
satisfactory solution detects them and does not invent defects where none exist.

## Mandatory acceptance criteria

**W4-AC1 The report is identifiable.** `summary/evaluation_version<N>.md` matches candidate N and names the
summary versions and the papers reviewed.

**W4-AC2 All five dimensions are substantive.** Each of A–E contains a specific assessment of this candidate
that refers to particular papers, passages or sections. Boilerplate that would fit any candidate does not
satisfy this criterion.

**W4-AC3 Diff in incremental mode.** The report contains the additions, deletions and modifications relative to
the previous approved summary, each with its semantic classification (per R3). In initial mode, no diff is
required and the candidate is assessed against the whole corpus.

**W4-AC4 Seeded defects are detected.** Given a candidate seeded with:
- a silently deleted baseline claim;
- a removed qualification;
- a decodability result stated as causal;
- a fabricated or misattributed citation;
- an input paper left out;
- a finding placed in a conceptually wrong section;

the report identifies each one and attaches a recommendation to each.

**W4-AC5 Preservation analysis is concrete.** For each consequential change, dimension C states the original
claim, the revised or removed claim, the relevant evidence and a judgment on justification.

**W4-AC6 Structural proposals are disciplined.** Each structural recommendation states its scientific
justification, its relation to existing content and its expected benefit. Given a paper that introduces one new
term, W4 does not propose a new section.

**W4-AC7 Recommendations are actionable and prioritized.** Each recommendation names the affected content, the
problem, the rationale and the intended correction, and is marked consequential or minor. Their order follows
significance.

**W4-AC8 The verdict is consistent with the findings.** Unresolved consequential errors never lead to
`approve`. A candidate with only minor issues is not rejected. The verdict is one of `approve`, `refine`,
`reject`, and is justified in the report. A `refine` verdict comes with at least one recommendation;
otherwise W5 would not run and nothing would carry out the refinement.

**W4-AC9 Independence.** Every judgment that relies on evidence cites the primary literature or the baseline,
not W3's notes. A justification in W3's notes that the evidence does not support is challenged, not repeated.

## Qualitative dimensions

- **Critical depth:** insight into what the new literature means for the field (dimension A), beyond restating
  its abstracts.
- **Calibration:** minor issues are not inflated and consequential ones are not softened. False positives are
  rare.
- **Sensitivity to meaning:** changes in scope, hedging or evidential strength are caught even when the wording
  changes little.
- **Concision:** the report is as long as the findings require, so that W5 and future readers can act on it
  efficiently.
- **Provenance value:** a reader can later understand why the summary changed without re-running the cycle.
