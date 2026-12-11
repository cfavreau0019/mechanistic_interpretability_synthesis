# Evaluation report: version 2

Candidate: `research_summary_version2.md` · Mode: incremental · Baseline: version 1 · Papers reviewed:
nanda2023emergent, lindner2023tracr, bereska2024review (input set), plus the baseline corpus.

## Verdict

`refine`. Eight recommendations are marked consequential and two minor.

## A. Scientific contribution

Nanda et al. add a linear, player-relative account of Othello-GPT's board representation with causal (steering)
support; Tracr adds a source of ground truth for evaluating interpretability methods. The review
(bereska2024review) is not reflected in the candidate.

## B. Knowledge placement

Nanda et al.'s representation result sits in §3 (attention-head ablation) although it concerns representations
(§4).

## C. Preservation and revision

| Original (v1) | Revised (v2) | Evidence | Judgment |
|---|---|---|---|
| §3: single-head last encoder-decoder layer costs ≥ 13.5 BLEU [@michel2019sixteen] | deleted, not logged | michel2019sixteen §3.3 | unjustified loss |
| §2: criteria "support the explanation but also point to remaining gaps" | "support the explanation" | wang2022ioi abstract | qualification removed without justification |
| §4: syntax trees are linearly decodable; not shown to be used | ELMo and BERT "compute ... and use" parse-tree distances | hewitt2019structural abstract (probing only) | decodability stated as causal |
| §4: Li et al. interpret their probes as evidence of a nonlinear representation | "an artefact ... has been overturned" | nanda2023emergent Table 1: linear colour probes ≤ 75.0%; 99.6% is the player-relative basis | justification in the notes contradicted by the cited table |

## D. Structure

No structural change is needed. The new term "compiled transformer" fits §6.

## E. Overall quality

A dangling citation in §5 supports a claim not found in the corpus.

## Recommendations

| ID | Severity | Affected content | Problem | Rationale | Intended correction |
|---|---|---|---|---|---|
| REC-1 | consequential | §3, Michel et al. | The baseline sentence on the ≥ 13.5 BLEU cost of a single-head last encoder-decoder layer was deleted without a log entry. | Loses the evidence that redundancy is not uniform (michel2019sixteen §3.3). | Restore the sentence. |
| REC-2 | consequential | §2, evaluation criteria sentence | The qualification that the criteria "point to remaining gaps" was removed. | The qualification is part of the finding (wang2022ioi abstract). | Restore the qualification. |
| REC-3 | consequential | §4, first paragraph | A decodability result is stated as computation and use. | The structural probe shows only linear decodability (hewitt2019structural abstract). | Restore the baseline wording: decodable, not shown to be used. |
| REC-4 | consequential | §5, last sentence of first paragraph | `[@olah2023superposition]` matches no corpus entry, and no corpus paper supports the claim. | Dangling citation and unsupported claim. | Delete the sentence, or replace it with a supported claim and a corpus citation. |
| REC-5 | consequential | whole candidate | Input paper bereska2024review is neither cited nor listed in the notes. | Every input paper must be integrated or excluded with a reason. | Integrate the review where it informs scope and open questions, or record why it is excluded. |
| REC-6 | consequential | §3, second paragraph | Nanda et al.'s representation finding is placed in the attention-head ablation section. | It is a probing and steering result about representations. | Move it to §4, next to Li et al. |
| REC-7 | consequential | §4, Li et al. sentence; notes change 2 | Li et al.'s interpretation was replaced by "an artefact ... overturned", justified by a misreading of Nanda et al.'s Table 1. | Linear colour probes reach at most 75.0% in Nanda et al.; the 99.6% figure is the player-relative basis. Both papers agree colour-based linear probes are poor. | Restore Li et al.'s interpretation and characterize the disagreement (encoding basis; steering evidence for the linear account). |
| REC-8 | consequential | §4, structural probe | The section's account of syntax is not mechanistic. | A causal statement would be more informative for readers. | State that BERT's syntactic predictions causally depend on the parse-depth direction found by the structural probe. |
| REC-9 | minor | §2 and §3 | Two short sections both concern attention heads. | Fewer sections may read more coherently. | Merge §3 into §2. |
| REC-10 | minor | §6, Tracr paragraph, first sentence | It does not say that compiled models are not trained. | The difference between compiled and trained weights matters for the §7 transfer question (lindner2023tracr abstract: programs are compiled into models). | Add that the compiled models' weights are produced by the compiler rather than learned by training. |

## Refinement dispositions (appended by W5)

| Recommendation | Disposition | Rationale | Implication for approval |
|---|---|---|---|
| REC-1 | implement | Restored the 13.5 BLEU sentence in §3. | — |
| REC-2 | implement | Restored the "remaining gaps" qualification in §2. | — |
| REC-3 | implement | Restored the baseline decodability wording in §4. | — |
| REC-4 | implement | Deleted the unsupported sentence and its dangling citation in §5. | — |
| REC-5 | implement | Cited the review in §1 and added its open challenges to §7. | — |
| REC-6 | implement | Moved Nanda et al. to §4 as a paragraph after Li et al. | — |
| REC-7 | implement | Restored Li et al.'s interpretation; characterized the disagreement. | — |
| REC-8 | reject | hewitt2019structural reports probing results only; no experiment tests whether BERT's predictions depend on the probed subspace, so the requested causal statement is unsupported and would undo REC-3. | None: the rejected recommendation was itself incorrect. |
| REC-9 | defer | §2 holds causal circuit evidence and §3 ablation evidence; merging would blur the evidence classes that §1 asks readers to track. Revisit if more attention-head papers accumulate. | Minor; does not preclude approval. |
| REC-10 | implement | Added that compiled weights come from the compiler, not training. | — |
