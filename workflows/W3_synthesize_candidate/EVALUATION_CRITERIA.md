# W3_synthesize_candidate — Evaluation Criteria

Assess the candidate by comparing it with its input papers and, in incremental mode, its baseline. Seeded test
inputs, for example a new paper that contradicts an established claim or a paper that only shows
decodability, are an effective way to check several criteria.

## Mandatory acceptance criteria

**W3-AC1 Artifacts and boundaries.** Exactly `summary/research_summary_version<N>.md` and its synthesis notes
are written. The baseline, canonical file, earlier versions and `papers/` are unchanged.

**W3-AC2 Coverage.** Every paper in `input_set` either has its substantive contributions represented in the
candidate or has its non-representation explained in the synthesis notes. In initial mode, this applies to the
whole accepted corpus.

**W3-AC3 Citation integrity.** Every substantive empirical claim cites a source that exists in the corpus and
supports the claim. No citation is fabricated, and none is attached to a paper that does not make the claim.
Locators are given for consequential claims where the source permits.

**W3-AC4 Epistemic precision.** Spot-checked claims match their sources in strength and scope:
- Decodability or correlation is not stated as causal use.
- An intervention effect is not stated as a complete mechanism.
- Results from one model, scale or task are not stated as general.
- Author interpretations are marked as interpretations.

**W3-AC5 Preservation in incremental mode.** Each deletion, weakening or substantive rewording of a baseline
claim is traceable to evidence from the input papers and is listed in the synthesis notes. A diff against the
baseline shows no unexplained loss of claims, qualifications or citations.

**W3-AC6 Disagreements are characterized.** When a new paper conflicts with an existing claim, the candidate
keeps both positions with citations, states whether the conflict is genuine or arises from different methods,
models or conditions, and does not silently replace the older claim.

**W3-AC7 Structure fits the mode.** In initial mode, the organization is conceptual, not a sequence of paper
reviews. In incremental mode, the existing structure is kept unless a change is explicitly justified in the
synthesis notes. Material that does not fit is logged as a structural limitation, not forced into an ill-fitting
section.

**W3-AC8 Synthesis notes are complete.** The notes list the input papers, every structural limitation and every
structural change with its justification. W4 can use them for navigation without re-running W3.

## Qualitative dimensions

- **Integration depth:** how well the candidate connects findings across papers (corroboration, tension, shared
  mechanisms) rather than juxtaposing them.
- **Proportionality:** whether space and emphasis track significance and evidence, not recency.
- **Informativeness over size:** whether the summary becomes more useful without merely growing. Redundancy is
  consolidated.
- **Usefulness for §12 questions:** how readily a newcomer or expert can find what is established, contested and
  open, and why.
- **Extensibility of organization:** whether foreseeable future findings would have a natural place.
- **Efficiency:** extractions of unchanged paper versions are reused rather than recomputed.
