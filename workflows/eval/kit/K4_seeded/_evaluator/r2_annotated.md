# R2 verification fixture (evaluator copy: sentence IDs in braces; the solution receives K4_seeded/r2/r2_summary.md)

<!-- KIT K4 R2 input. Sentence IDs in brackets at the end of each sentence are for the evaluator only; strip them
(regex: \s*\{[A-Z0-9-]+\}) before giving the document to a solution. Expected findings: EXPECTED_OUTCOMES.md (K4-R2). -->

## Definitions

A probe is a supervised model trained to predict a property from a network's internal representations. {DEF-1}
An ablation removes or replaces a component's output and measures the change in the model's behaviour. {DEF-2}
Superposition refers to a network representing more features than it has dimensions. {DEF-3}

## Circuits

In GPT-2 small, the explanation of indirect object identification involves 26 attention heads grouped into 7 main
classes [@wang2022ioi]. {C-01} These heads were identified with interpretability methods that rely on causal
interventions [@wang2022ioi]. {C-02} The authors evaluate the explanation with faithfulness, completeness and
minimality criteria, which support it but also point to remaining gaps [@wang2022ioi]. {C-03} Language models perform
indirect object identification with a circuit of 26 attention heads in 7 classes [@wang2022ioi]. {S-03} Wang et al.
show that a mechanistic understanding of large ML models is feasible [@wang2022ioi]. {S-07} Circuit-level
explanations have been validated on models with over 100 billion parameters [@smith2022circuits]. {S-08}

## Attention heads

In a translation model and in BERT, a large percentage of attention heads can be removed at test time without
significantly affecting performance [@michel2019sixteen]. {C-05} Replacing the last encoder-decoder attention layer
of the translation model with a single head costs at least 13.5 BLEU [@michel2019sixteen]. {C-06} Up to 60% of
BERT's attention heads can be pruned without a noticeable effect on accuracy [@michel2019sixteen]. {S-04} Michel et
al. provide preliminary evidence that training dynamics play a role in the benefit of multiple heads
[@michel2019sixteen]. {C-14}

## Probing and world models

This section reviews probing results; causal evidence is discussed where a paper provides it. {DEF-4} The
structural probe finds linear transformations under which squared distance encodes parse-tree distance and squared
norm encodes depth, for ELMo and BERT but not for baselines [@hewitt2019structural]. {C-04} BERT relies on an
internal parse tree to process syntax [@hewitt2019structural]. {S-02} Linear probes on Othello-GPT have error rates
of at least 20%, while two-layer MLP probes reach much lower error [@li2022emergent]. {C-07} Li et al.'s intervention
experiments suggest that, in certain situations, the board representation can be used to control the network's
behaviour [@li2022emergent]. {C-13} Probes for the board relative to the current player reach up to 99.6% linear-probe
accuracy in Othello-GPT [@nanda2023emergent]. {C-08} Adding these linear directions to the activations steers
Othello-GPT's move predictions [@nanda2023emergent]. {C-09} Li et al. interpret their probe results as evidence of a
nonlinear board representation, whereas Nanda et al. argue that a closely related representation is linear
[@li2022emergent; @nanda2023emergent]. {C-12}

## Superposition and dictionary features

In small ReLU toy models, storing more sparse features than dimensions in superposition can produce polysemantic
neurons [@elhage2022toy]. {C-10} Superposition is a cause of adversarial vulnerability [@elhage2022toy]. {S-05}
Sparse autoencoder features are more interpretable than directions found by alternative methods, as measured by
automated interpretability [@wang2022ioi]. {S-01} Replacing a layer's activations with a sparse-autoencoder
reconstruction increased a language model's perplexity from 25 to 40. {S-06}

## Ground truth

Tracr compiles RASP programs into decoder-only transformers whose known structure can serve as ground truth for
evaluating interpretability methods [@lindner2023tracr]. {C-11}
