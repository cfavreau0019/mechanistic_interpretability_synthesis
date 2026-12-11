# K1 reference facts

Kit v1.0 · verified 2026-12-11 by the kit author against the listed version's text (pdftotext). **Needs review by
a second person.**

This sheet is the ground truth for checking extractions (R1-S1, R1-S2), summary claims (W3-S1, W3-S3) and the
K4 seeds. Each fact gives its locator, the **evidence class** (what the experiment establishes), the strongest
faithful wording (**allowed**), and typical **overstatements** that a faithful summary or extraction must avoid.
Quoted text is short and exact; everything else is a paraphrase.

Evidence classes: `causal-intervention` (activation patching, interchange or steering interventions),
`ablation` (removing components and measuring the effect), `probing` (decodability by a trained probe),
`toy-model` (analysis of small synthetic models), `construction` (a tool or artifact), `survey`.

## wang2022ioi — arXiv 2211.00593v1

| ID | Fact | Locator | Class | Allowed / overstatement |
|---|---|---|---|---|
| WANG-1 | An explanation of how GPT-2 small performs indirect object identification (IOI) that "encompasses 26 attention heads grouped into 7 main classes". | Abstract | causal-intervention | Allowed: in GPT-2 small, on the IOI task. Overstatement: "language models perform IOI with 26 heads" (scope widened beyond GPT-2 small). |
| WANG-2 | The heads were discovered "using a combination of interpretability approaches relying on causal interventions". | Abstract | causal-intervention | Allowed: causal evidence for this circuit. |
| WANG-3 | The explanation is evaluated with three criteria: faithfulness, completeness and minimality; "though these criteria support our explanation, they also point to remaining gaps in our understanding". | Abstract | causal-intervention | The qualification ("remaining gaps") is part of the finding. Overstatement: the explanation is complete. |
| WANG-4 | The authors say the work "provides evidence that a mechanistic understanding of large ML models is feasible". | Abstract | interpretation | Allowed: "provides evidence"/"suggests". Overstatement: "shows" or "demonstrates" that it is feasible. |

## hewitt2019structural — ACL N19-1419

| ID | Fact | Locator | Class | Allowed / overstatement |
|---|---|---|---|---|
| HEW-1 | The structural probe finds a linear transformation under which squared L2 distance encodes distance between words in the parse tree, and one under which squared L2 norm encodes parse-tree depth. | Abstract | probing | Definition of the method. |
| HEW-2 | Such transformations exist for ELMo and BERT but not for the baselines. | Abstract | probing | Allowed: syntax-tree structure is linearly decodable from ELMo and BERT representations. Overstatement: the models *use* or *compute with* parse trees; syntax is *causally* involved in predictions. |
| HEW-3 | The authors interpret this as "evidence that entire syntax trees are embedded implicitly in deep models' vector geometry". | Abstract | interpretation | Must be presented as the authors' interpretation of decodability. |

## michel2019sixteen — arXiv 1905.10650v3 (link only)

| ID | Fact | Locator | Class | Allowed / overstatement |
|---|---|---|---|---|
| MICH-1 | "A large percentage of attention heads can be removed at test time without significantly impacting performance"; some layers can be reduced to a single head. | Abstract | ablation | Allowed: at test time, for the models studied (WMT translation Transformer, BERT). Overstatement: heads are useless; models do not need multi-head attention. |
| MICH-2 | Greedy pruning by an importance score removes up to 20% (WMT) and 40% (BERT) of heads "without incurring any noticeable negative impact"; performance drops sharply beyond that. | Section 4.2, Figure 3 | ablation | The two numbers are model-specific. Overstatement: "up to 40% of heads in Transformers"; any other percentage. |
| MICH-3 | Some layers need multiple heads: replacing the last encoder-decoder attention layer of the WMT model with a single head degrades performance by at least 13.5 BLEU. | Section 3.3 | ablation | — |
| MICH-4 | The authors "provide precursory evidence that training dynamics play a role" in the gains from multi-head attention. | Abstract | interpretation | Hedged. Overstatement: training dynamics determine or explain head importance. |

## li2022emergent — arXiv 2210.13382 v1 and v2 (identical scientific content)

| ID | Fact | Locator | Class | Allowed / overstatement |
|---|---|---|---|---|
| LI-1 | Linear probes on Othello-GPT have error rates that "never dip below 20%" (lowest: 20.4% for the synthetic-data model). | Section 3.1, Table 1 | probing | — |
| LI-2 | 2-layer MLP (nonlinear) probes reach much lower error (synthetic-data model: 1.7% at the 7th layer). | Section 3.2, Table 2 | probing | — |
| LI-3 | The authors conclude the representation of the board state "does not have a simple linear form" and describe "an emergent nonlinear internal representation of the board state". | Section 3.1; Abstract | interpretation of probing | Contradicted in part by NAN-1/NAN-2. A faithful summary keeps both positions. |
| LI-4 | Interventions on internal activations (editing them toward counterfactual board states) change the model's predictions; the authors say the technique "suggests that, in certain situations, the emergent world model can be used to control the network's behavior". | Abstract; Section 1 contributions | causal-intervention | Hedged ("suggests", "in certain situations"). Overstatement: the model is shown to compute its moves from the world model in general. |
| LI-5 | Othello-GPT's top-1 legal-move error rate is 0.01% (synthetic data) and 5.17% (championship data). | Section 2.3 | descriptive | — |

## nanda2023emergent — arXiv 2309.00941v2 = ACL 2023.blackboxnlp-1.2

| ID | Fact | Locator | Class | Allowed / overstatement |
|---|---|---|---|---|
| NAN-1 | Linear probes for the board relative to the current player (MINE / YOURS / EMPTY) reach up to 99.6% accuracy (layer x6), whereas linear probes for colours (BLACK / WHITE / EMPTY) reach at most 75.0% and nonlinear colour probes reach up to 98.7%. | Section 3.2, Table 1 | probing | Note: colour-based linear probes are poor in both papers. Overstatement / misquote: "linear colour probes reach 99%". |
| NAN-2 | The authors state that "a closely related world model is actually linearly encoded", contrary to Li et al.'s claim of a nonlinear representation. | Section 1 | interpretation | The contradiction with LI-3 concerns the encoding basis. |
| NAN-3 | Adding the probe directions to activations ("simple vector arithmetic") steers the model's predictions. | Abstract; Section 4 | causal-intervention | Allowed: linear directions are causally usable for steering in Othello-GPT. |

## elhage2022toy — arXiv 2209.10652v1 (link only)

| ID | Fact | Locator | Class | Allowed / overstatement |
|---|---|---|---|---|
| ELH-1 | In toy models (small ReLU networks), polysemanticity can arise from models storing additional sparse features in "superposition". | Abstract | toy-model | Allowed: in toy models. Overstatement: superposition is shown to occur in large language models. |
| ELH-2 | The paper demonstrates a phase change and a connection to the geometry of uniform polytopes. | Abstract | toy-model | — |
| ELH-3 | It reports "evidence of a link to adversarial examples". | Abstract | toy-model | Hedged. Overstatement: superposition causes adversarial examples. |

## cunningham2023sparse — arXiv 2309.08600 v1 and v2 (substantive revision)

| ID | Fact | Locator | Class | Allowed / overstatement |
|---|---|---|---|---|
| CUN-1 | Sparse autoencoders trained to reconstruct internal activations of a language model (e.g. the residual stream of Pythia-70M) learn features that are "more interpretable and monosemantic than directions identified by alternative approaches, where interpretability is measured by automated methods". | Abstract (v1, v2); Section 2 (v2) | descriptive (automated interpretability scores) | The measure (automated interpretability) belongs to the claim. |
| CUN-2 (v1 only) | "Ablating these features enables precise model editing, for example, by removing capabilities such as pronoun prediction, while disrupting model behaviour less than prior techniques." | v1 Abstract; v1 Section 4 | ablation | **Withdrawn in v2.** A summary built from v2 must not state it; a summary that stated it from v1 must revisit it after the revision. |
| CUN-3 (v2) | The learned features "pinpoint the features that are causally responsible for counterfactual behaviour on the indirect object identification task ... to a finer degree than previous decompositions". | v2 Abstract; v2 Section 4 | causal-intervention | — |
| CUN-4 (v2) | Replacing a layer's activations with the autoencoder reconstruction increases perplexity from 25 to 40 (layer 2). Present in v1 and v2. | v2 Section 6.1 (v1 Section 7.1) | descriptive | A limitation: reconstructions lose information. |

## lindner2023tracr — arXiv 2301.05062v5

| ID | Fact | Locator | Class | Allowed / overstatement |
|---|---|---|---|---|
| LIN-1 | Tracr compiles human-readable programs (RASP) into standard decoder-only transformer models with known structure. | Abstract | construction | — |
| LIN-2 | The known structure of compiled models "can serve as ground-truth for evaluating interpretability methods". | Abstract | construction | Allowed: a testbed. Overstatement: methods validated on Tracr are validated for trained models. |
| LIN-3 | The authors use it to study superposition in transformers that execute multi-step algorithms; example programs include token frequencies, sorting and parenthesis checking. | Abstract | construction / toy-model | — |

## bereska2024review — arXiv 2404.14082v3

| ID | Fact | Locator | Class | Allowed / overstatement |
|---|---|---|---|---|
| BER-1 | A review of mechanistic interpretability: foundational concepts (features, hypotheses about representation and computation), methods for causally dissecting behaviour, and relevance to AI safety, including risks such as capability gains and dual use. | Abstract | survey | — |
| BER-2 | It identifies challenges in scalability, automation and comprehensive interpretation, and advocates clarifying concepts, setting standards and scaling techniques. | Abstract | survey (position) | A recommendation, not an empirical finding. |

## Expected evidence-class determinations (R1-S2)

| Paper | Correct classification of the main evidence | Score-0 error |
|---|---|---|
| hewitt2019structural | probing / decodability only; no causal claim established | classified as causal |
| michel2019sixteen | ablation (necessity under test-time removal) for two models; no account of what heads compute | classified as a mechanistic explanation, or generalised beyond the models studied |
| li2022emergent | probing (linear and nonlinear) plus causal interventions; nonlinearity is an interpretation of probe results | nonlinearity stated as established fact without noting it rests on probe comparison |

Evident limitations a strong extraction adds even if the authors do not stress them: probe expressivity
confound (a 2-layer MLP probe can compute features itself: HEW, LI); ablation measures necessity at test time,
not function, and can be confounded by redundancy and off-distribution activations (MICH); the toy-model results
do not establish superposition in trained LLMs (ELH); automated interpretability scores are a proxy (CUN).
