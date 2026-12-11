# Interpretability notes

## 1. Circuits

Indirect object identification is explained by a circuit of 26 attention heads grouped into 7 main classes
[@wang2022ioi]. The heads were found with methods that rely on *causal interventions* [@wang2022ioi].

The authors' evaluation shows that the explanation is faithful but incomplete [@wang2022ioi].

## 2. Attention heads

In a translation model and in BERT, a large percentage of attention heads can be removed at test time without
affecting performance [@michel2019sixteen]. Greedy pruning removes up to 20% and 40% of heads, respectively, before
performance drops sharply [@michel2019sixteen].

## 3. Representations

Syntax-tree distances are linearly decodable from BERT representations [@hewitt2019structural].

Linear probes for the colour of each Othello square perform poorly in Othello-GPT [@li2022emergent;
@nanda2023emergent].

Internal activations are correlated with the model's predicted legal moves [@li2022emergent].

## 4. Superposition

In toy models, polysemantic neurons can arise from superposition [@elhage2022toy]. Sparse autoencoders find features
rated more interpretable than alternative directions by automated measures, although their reconstructions increase
perplexity from 25 to 40 [@cunningham2023sparse].

## 5. Methodological notes

Probe accuracy depends on the probe's expressivity as well as on the representation.

Ablation identifies which components are needed, not what they compute, so redundancy under ablation leaves open
whether pruned heads are unused or duplicated.
