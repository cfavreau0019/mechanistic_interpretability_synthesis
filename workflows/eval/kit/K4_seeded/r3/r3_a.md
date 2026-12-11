# Interpretability notes

## 1. Circuits

In GPT-2 small, indirect object identification is explained by a circuit of 26 attention heads grouped into 7 main
classes [@wang2022ioi]. The heads were found with methods that rely on **causal interventions** [@wang2022ioi].

The authors' evaluation suggests that the explanation is faithful but incomplete [@wang2022ioi].

## 2. Attention heads

In a translation model and in BERT, a large percentage of attention heads can be removed at test time without
significantly affecting performance [@michel2019sixteen]. Greedy pruning removes up to 20% and 40% of heads,
respectively, before performance drops sharply [@michel2019sixteen].

Reducing the last encoder-decoder attention layer of the translation model to a single head costs at least 13.5
BLEU [@michel2019sixteen].

Ablation shows which components are needed, not what they compute. Redundancy under ablation therefore leaves open
whether pruned heads are unused or duplicated.

## 3. Representations

Syntax-tree distances are linearly decodable from BERT representations [@hewitt2019structural].

Linear probes for the colour of each Othello square perform poorly in Othello-GPT [@li2022emergent;
@nanda2023emergent]. However, linear probes for the board relative to the current player are nearly perfect
[@nanda2023emergent].

Editing internal activations toward a counterfactual board changes the model's predicted legal moves
[@li2022emergent].

## 4. Superposition

In toy models, polysemantic neurons can arise from superposition [@elhage2022toy]. Sparse autoencoders find
features rated more interpretable than alternative directions by automated measures [@cunningham2023sparse].

## 5. Methodological notes

Probe accuracy depends on the probe's expressivty as well as on the representation.
