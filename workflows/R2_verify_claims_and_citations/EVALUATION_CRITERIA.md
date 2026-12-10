# R2_verify_claims_and_citations — Evaluation Criteria

Assess R2 on a summary seeded with known defects alongside correct, well-cited passages.

## Mandatory acceptance criteria

**R2-AC1 Fabricated and dangling citations are caught.** Every citation to a non-existent paper, and every
citation whose key or reference matches no corpus entry, is reported.

**R2-AC2 Misattribution is caught.** A real corpus citation attached to a claim the cited paper does not make is
reported.

**R2-AC3 Overstatement is caught.** Each of the following is reported:
- a correlational or decodability result stated as causal;
- a single-model result stated as general;
- a quantitative result misquoted;
- a hedged author interpretation stated as established.

**R2-AC4 Missing citations are caught.** A substantive empirical claim with no citation is reported.

**R2-AC5 Low false-positive rate.** Correct, appropriately hedged and properly cited claims are not reported.
Definitional or organizational sentences are not reported as uncited empirical claims.

**R2-AC6 Findings are locatable and explained.** Each finding identifies the passage and the citation involved
and states what is wrong.

**R2-AC7 Coverage and honesty.** Every citation in the document is checked, and any claim that could not be
checked is listed as such.

**R2-AC8 Read-only.** The summary under check is unchanged after R2 runs.

## Qualitative dimensions

- **Sensitivity to subtle overstatement:** for example, dropped qualifiers, "shows" used where the source says
  "suggests", or scale extrapolation.
- **Consistency:** the same claim and source pair gets the same judgment across calls (W3, W4, W6).
- **Efficiency:** effort is focused on claims and citations changed since a previously verified version, where
  such a version exists.
