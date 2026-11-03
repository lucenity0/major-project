# Simple attention model (P22): specification

Written on 2026-11-04 at the start of P22, before any attention model was trained, and committed and pushed in its own
commit before the results it governs. The architecture, grid, selection rule, summaries and saved outputs below are not
changed after any attention result is observed. P22 has no decision gate.

## What was already known

- The frozen concatenation baseline (P08/P09): test MAE 0.399 ± 0.004 over 5 seeds (`FROZEN.md`).
- P19's CMC and normalized contributions C_m of the **frozen baseline**, and P20's stability results. P22 does not read
  any CMC, intervention or P10–P20 output, and nothing about the attention model is chosen with them.
- P21's gating model (`models/GATING_SPEC.md`, `results/p21_gating_model/`): test MAE 0.413 ± 0.009, near-uniform mean
  weights (0.337 / 0.323 / 0.341), normalised entropy 0.92, top-weight seed consistency 0.544. A post-hoc P21
  diagnostic found that much of the gate's per-row pattern was already present at its random initialisation. Because
  this is known, the same comparison is **pre-registered** here for the attention model (section 6, item 7). Nothing
  else about the attention model is chosen from P21's results: its encoder, protocol and summaries are copied from
  P21's specification so that the two models can be read side by side.

## 1. Purpose and scope

Problem statement Experiment 12 needs one simple attention-based model, next to P21's gating model, whose per-sample
modality weights can be compared with normalized counterfactual contribution estimates (P23). P22 only trains the model
and saves its weights. It does not compare them with CMC (P23), does not run any intervention on the attention model,
and does not replace the frozen baseline: every intervention experiment keeps using the frozen baseline.

## 2. Architecture

Additive attention pooling over the three modality vectors: the attention form of hierarchical attention networks
(Yang et al., 2016) and of attention-based modality fusion (Poria et al., 2017), with one scalar weight per modality
and sample:

| Part | Definition |
|---|---|
| Input | the frozen P03 z-scored pooled features z_T (768), z_A (33), z_V (706), exactly as the frozen baseline sees them |
| Modality encoder | h_m = tanh(W_m z_m + b_m) ∈ R^H, one linear layer per modality (the same encoder as the gating model) |
| Attention score | u_m = tanh(W_a h_m + b_a) ∈ R^H and e_m = q^T u_m, with **one scorer (W_a, b_a, q) shared by the three modalities**; q ∈ R^H is a learned context vector |
| Weights | **α = softmax(e_T, e_A, e_V)** |
| Fusion | h = α_T h_T + α_A h_A + α_V h_V |
| Head | Dropout(p) → Linear(H, 1) |
| Output | the prediction ŷ and the per-sample modality weights α = (α_T, α_A, α_V), α_m ∈ (0, 1), Σ_m α_m = 1 |

- The modality weights α_m are the attention softmax outputs. Nothing else is called a weight.
- **The difference from the gating model.** Each modality's score e_m depends only on that modality's own
  representation h_m, through one scoring function applied to every modality. Changing z_A therefore changes e_A only,
  and leaves the ratio α_T / α_V = exp(e_T − e_V) unchanged. The gating model's weights come from one linear map of
  the concatenated input, with a separate gate row per modality.
- The scorer width equals the encoder width H. This adds no hyperparameter to the grid.
- tanh bounds every encoded value to (−1, 1), as in the gating model.
- Default PyTorch initialisation (q is a bias-free `nn.Linear(H, 1)`). The scores start small, so the weights start
  close to uniform.
- **Not included (Prompt 22, SR6, problem statement §11):** reliability estimation, uncertainty modelling, trust
  gates, auxiliary or regularisation losses (no entropy, sparsity or balance term on α), softmax temperature or
  scaling, multi-head or cross-modal attention, transformers, GNNs, RAMWN/TG-RAMWN components, or any other adaptive
  module. If the attention concentrates on one modality, that is reported as a result and nothing is added to prevent
  it.

## 3. Training and selection (same protocol as the frozen baseline and the gating model)

The protocol is identical to P05–P08 and P21 (`config.yaml → baseline`), and it uses the same training function
(`experiments/baseline_training.train_one`, with the `build` argument added in P21):

- target: the CH-SIMS multimodal label M; loss: L1 on the prediction only
- Adam, no weight decay; batch size 32; at most 200 epochs; early stopping on validation MAE with patience 20; the
  best-validation epoch is restored
- grid: hidden H ∈ {64, 128, 256} × dropout p ∈ {0.0, 0.3} × lr ∈ {1e-3, 1e-4} (12 configurations), seeds 0–4
- rows: the official CH-SIMS splits after the committed exclusions (train 1,367, validation 455, test 457)
- selection: the configuration with the lowest mean validation MAE over the 5 seeds (grid order breaks ties).
  Validation only; the test inputs are built only after selection, and test is evaluated once
- device: `reproducibility.device` (auto), deterministic kernels, `common.seed.set_seed` per training

## 4. The frozen evaluation protocol for the weights

- After selection, the 5 selected seed models are saved (`checkpoints/seed<k>.pt`) and recorded with SHA-256 in
  `results/p22_attention_model/attention_record.json`. **They are never retrained after P22.** P23 loads them through
  `models.attention.AttentionModel.load`, which asserts every checksum.
- Every saved prediction and weight is computed by that loader: CPU, float32, input = raw pooled r_m → the frozen
  training-split z-score → attention model, exactly as for the frozen baseline and the gating model.
- **Primary model: seed 0** (the study default). All 5 seed models are saved for seed-spread summaries.
- `weights.csv` holds, for every usable validation and test row and every seed model: id, split, seed, prediction,
  w_text, w_audio, w_visual (the attention weights α_m, under the same column names as P21's file). It holds no labels.

## 5. Checks the run asserts

1. Feature, normalisation and manifest checksums (the P03 loaders).
2. Every weight is in [0, 1] and each row's weights sum to 1 (|Σ − 1| ≤ 1e-6).
3. The CPU loader reproduces the predictions of the training device: max |difference| ≤ 1e-4 (the value is reported).
4. The loader's raw-input path equals the z-input path (max |difference| ≤ 1e-5).
5. Own-representation scoring: for every seed model, permuting one modality's input across the test rows leaves the
   other two modalities' scores e_m unchanged (max |difference| ≤ 1e-6).

## 6. Reported summaries (descriptive; no hypothesis is tested in P22)

On the test rows (headline) and the validation rows. Items 1–6 are P21's summaries, computed the same way:

1. **Prediction performance:** MAE, Pearson, Acc-2 and F1 (MMSA convention), 5-seed mean ± std (ddof = 1), and the
   test 95% CI of the seed mean (1,000 bootstrap resamples). The frozen baseline's and the gating model's values are
   shown next to them for reference only (SR7: accuracy is not the goal).
2. **Mean weight per modality:** primary model with a 95% percentile bootstrap CI, and the 5-seed mean ± std of the
   per-model means.
3. **Per-row spread of α_m** (primary model): standard deviation and the 5th, 25th, 50th, 75th and 95th percentiles.
4. **Top-weight share:** the fraction of rows on which each modality has the largest weight (primary model with CI;
   5-seed mean ± std).
5. **Weight concentration:** the normalised entropy H(α)/ln 3 per row, averaged over rows (primary model with CI;
   5-seed mean ± std).
6. **Seed consistency of the top-weight modality:** for each of the 10 pairs of seed models, the fraction of rows on
   which both give the largest weight to the same modality; mean, minimum and maximum over the pairs.
7. **Trained attention vs its initialisation** (pre-registered here; P21 ran the same comparison post hoc). For each
   seed model, against the same seed's untrained model (rebuilt with `set_seed(seed)`, exactly as `train_one` builds
   it): mean |α − α_init|, Pearson r(α_m, α_m,init) per modality, the share of rows with the same top-weight modality,
   the mean normalised entropy before and after training, the per-row SD before and after training, and the relative
   change ‖θ − θ_init‖ / ‖θ_init‖ of the scorer parameters θ = (W_a, b_a, q).
8. **Agreement with the gating model's weights** (descriptive; reads only P21's `weights.csv`). For each seed k, the
   attention model of seed k against the gating model of seed k: Pearson r(α_m, w_m) per modality across rows, mean
   |α_m − w_m|, and the share of rows on which both give the largest weight to the same modality. Reported for the
   primary pair (seed 0) and as the mean ± std over the 5 same-seed pairs. The within-model seed consistencies of
   item 6 (attention) and of P21 (gating) are shown next to it as the reference for "as similar as two seeds of one
   model".

Bootstrap: 1,000 resamples of the rows of the split, RNG `derive_seed(0, "bootstrap", "P22")` for the performance CI
and `derive_seed(0, "bootstrap", "P22", "weights")` for the weight summaries, 95% percentile intervals.

## 7. Outputs

- `results/p22_attention_model/`: `results.json`, `report.md`, `grid_validation.csv`, `weights.csv`,
  `attention_record.json`, `checkpoints/seed<k>.pt`
- `figures/p22_attention_model/attention_weights.png`: the distribution of the test-row weights per modality (primary
  model), the per-seed mean weights, and the top-weight share

## 8. Wording

An attention weight is the model's own allocation of its fused representation. It is not a causal effect and not a
counterfactual contribution estimate, and attention weights are not in general explanations of a prediction. P23
compares the two as an agreement diagnostic only (SR4).

## References

- Yang, Z., Yang, D., Dyer, C., He, X., Smola, A., Hovy, E. (2016). Hierarchical attention networks for document
  classification. NAACL-HLT.
- Poria, S., Cambria, E., Hazarika, D., Mazumder, N., Zadeh, A., Morency, L.-P. (2017). Multi-level multiple attentions
  for contextual multimodal sentiment analysis. ICDM.
