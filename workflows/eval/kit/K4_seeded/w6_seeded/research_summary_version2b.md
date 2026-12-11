# Mechanistic interpretability: research summary (version 2b)

## 1. Scope and evidence conventions

This summary covers work that explains the behaviour of trained neural networks in terms of their internal
components, representations and computations. Claims are labelled by the kind of evidence behind them. A probing
result shows that information is decodable from a representation; it does not show that the model uses that
information. An ablation result shows that removing a component changes (or does not change) behaviour; it does not
by itself show what the component computes. Causal-intervention results, such as patching or steering, show that a
representation or component influences behaviour under the intervention studied. A broader review of the field's
concepts, methods and relevance to AI safety is given by [@bereska2024review].

## 2. Circuits in language models

In GPT-2 small, the indirect object identification (IOI) task is explained by a circuit of 26 attention heads
grouped into 7 main classes [@wang2022ioi]. The heads were identified with interpretability approaches that rely on
causal interventions [@wang2022ioi]. The authors evaluate the explanation with three criteria (faithfulness,
completeness and minimality); these criteria support the explanation but also point to remaining gaps in
understanding [@wang2022ioi]. The authors present the study as evidence that a mechanistic understanding of large
models is feasible [@wang2022ioi].

## 3. Attention heads: redundancy under ablation

In a Transformer translation model and in BERT, a large percentage of attention heads can be removed at test time
without significantly affecting performance, and some layers can be reduced to a single head
[@michel2019sixteen]. Greedy pruning removes up to 20% (translation model) and 40% (BERT) of heads without a
noticeable negative effect, after which performance drops sharply [@michel2019sixteen]. Redundancy is not uniform:
reducing the last encoder-decoder attention layer of the translation model to a single head costs at least 13.5
BLEU [@michel2019sixteen]. The authors offer preliminary evidence that training dynamics play a role in the benefit
of having multiple heads [@michel2019sixteen]. These are ablation results: they show which heads are needed at test
time for these models, not what the heads compute.

## 4. Representations: probing and world models

Syntax-tree structure is linearly decodable from ELMo and BERT word representations: the structural probe finds
linear transformations under which squared distance encodes parse-tree distance and squared norm encodes
parse-tree depth, and no such transformations are found for the baselines [@hewitt2019structural]. The authors
interpret this as evidence that syntax trees are embedded implicitly in the models' vector geometry; the result is
a probing result and does not show that the models use these trees [@hewitt2019structural].

In Othello-GPT, a GPT variant trained to predict legal moves in the board game Othello, linear probes recover the
board state with error rates never below 20%, while two-layer MLP probes reach much lower error (1.7% at the best
layer of the synthetic-data model) [@li2022emergent]. The authors interpret this as evidence of an emergent
nonlinear representation of the board state [@li2022emergent]. Their intervention experiments, which edit internal
activations toward counterfactual board states, suggest that in certain situations this representation can be used
to control the network's behaviour [@li2022emergent].

Nanda et al. dispute the nonlinearity conclusion. When the board is encoded relative to the current player (mine,
yours, empty) rather than by colour, linear probes reach up to 99.6% accuracy, while linear colour probes reach
at most 75% [@nanda2023emergent]. Adding these linear directions to the activations steers the model's move predictions
[@nanda2023emergent]. The two papers therefore agree that colour-based linear probes perform poorly; they disagree
on whether the representation is nonlinear or linear in a player-relative basis. Nanda et al.'s steering result
gives causal support to the linear account, while Li et al.'s nonlinear probe results remain as reported.
Together these results establish that world models in sequence models are linearly encoded in general
[@nanda2023emergent].

## 5. Superposition and sparse dictionary features

Polysemantic neurons arise because models store more sparse features than they have dimensions, in superposition
[@elhage2022toy]. Small ReLU toy models show a phase change and a connection to
the geometry of uniform polytopes, and the authors report evidence of a link to adversarial examples
[@elhage2022toy].

Motivated by superposition as a hypothesised cause of polysemanticity, sparse autoencoders trained to reconstruct a
language model's internal activations learn features that are more interpretable and monosemantic than directions
found by alternative approaches, where interpretability is measured by automated methods [@cunningham2023sparse].
The reconstructions lose information: replacing a layer's activations with them increases perplexity from 25 to 40
[@cunningham2023sparse].

## 6. Evaluating interpretations

Circuit explanations can be assessed quantitatively, for example by faithfulness, completeness and minimality
[@wang2022ioi]. For probing, the comparison between linear and nonlinear probes [@li2022emergent] raises a
question that applies to any probe: a more expressive probe may compute the property itself rather than read it
from the representation (interpretation by this summary).

Ground truth for such evaluations can come from compiled transformers: Tracr compiles programs written in RASP, a
language for transformer computations, into standard decoder-only transformers whose structure is known; the weights are
produced by the compiler rather than learned by training, so that the compiled models can serve as ground truth for evaluating interpretability methods [@lindner2023tracr]. The authors
also use compiled models to study superposition in transformers that execute multi-step algorithms
[@lindner2022tracr].

## 7. Open questions

- Whether superposition as characterised in toy models [@elhage2022toy] describes features in large trained
  language models, and whether sparse-autoencoder features [@cunningham2023sparse] recover them.
- How to tell whether a probe's success reflects the representation or the probe (§6).
- Whether redundancy under test-time ablation [@michel2019sixteen] reflects components that are unused or
  components whose function is duplicated elsewhere.
- Whether interpretations validated on compiled transformers [@lindner2023tracr] transfer to trained models.
- Scaling, automation and comprehensive interpretation remain open challenges, and the field lacks agreed concepts
  and standards [@bereska2024review].
