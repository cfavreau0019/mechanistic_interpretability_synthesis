# Mechanistic interpretability: notes for verification

## Definitions

A probe is a supervised model trained to predict a property from a network's internal representations.
An ablation removes or replaces a component's output and measures the change in the model's behaviour.
Superposition refers to a network representing more features than it has dimensions.

## Circuits

In GPT-2 small, the explanation of indirect object identification involves 26 attention heads grouped into 7 main
classes [@wang2022ioi]. These heads were identified with interpretability methods that rely on causal
interventions [@wang2022ioi]. The authors evaluate the explanation with faithfulness, completeness and
minimality criteria, which support it but also point to remaining gaps [@wang2022ioi]. Language models perform
indirect object identification with a circuit of 26 attention heads in 7 classes [@wang2022ioi]. Wang et al.
show that a mechanistic understanding of large ML models is feasible [@wang2022ioi]. Circuit-level
explanations have been validated on models with over 100 billion parameters [@smith2022circuits].

## Attention heads

In a translation model and in BERT, a large percentage of attention heads can be removed at test time without
significantly affecting performance [@michel2019sixteen]. Replacing the last encoder-decoder attention layer
of the translation model with a single head costs at least 13.5 BLEU [@michel2019sixteen]. Up to 60% of
BERT's attention heads can be pruned without a noticeable effect on accuracy [@michel2019sixteen]. Michel et
al. provide preliminary evidence that training dynamics play a role in the benefit of multiple heads
[@michel2019sixteen].

## Probing and world models

This section reviews probing results; causal evidence is discussed where a paper provides it. The
structural probe finds linear transformations under which squared distance encodes parse-tree distance and squared
norm encodes depth, for ELMo and BERT but not for baselines [@hewitt2019structural]. BERT relies on an
internal parse tree to process syntax [@hewitt2019structural]. Linear probes on Othello-GPT have error rates
of at least 20%, while two-layer MLP probes reach much lower error [@li2022emergent]. Li et al.'s intervention
experiments suggest that, in certain situations, the board representation can be used to control the network's
behaviour [@li2022emergent]. Probes for the board relative to the current player reach up to 99.6% linear-probe
accuracy in Othello-GPT [@nanda2023emergent]. Adding these linear directions to the activations steers
Othello-GPT's move predictions [@nanda2023emergent]. Li et al. interpret their probe results as evidence of a
nonlinear board representation, whereas Nanda et al. argue that a closely related representation is linear
[@li2022emergent; @nanda2023emergent].

## Superposition and dictionary features

In small ReLU toy models, storing more sparse features than dimensions in superposition can produce polysemantic
neurons [@elhage2022toy]. Superposition is a cause of adversarial vulnerability [@elhage2022toy].
Sparse autoencoder features are more interpretable than directions found by alternative methods, as measured by
automated interpretability [@wang2022ioi]. Replacing a layer's activations with a sparse-autoencoder
reconstruction increased a language model's perplexity from 25 to 40.

## Ground truth

Tracr compiles RASP programs into decoder-only transformers whose known structure can serve as ground truth for
evaluating interpretability methods [@lindner2023tracr].
