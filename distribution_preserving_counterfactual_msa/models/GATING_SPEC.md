# Simple gating model (P21): specification

Written on 2026-11-04 at the start of P21, before any gating model was trained, and committed and pushed in its own
commit before the results it governs. The architecture, grid, selection rule and saved outputs below are not changed
after any gating result is observed. P21 has no decision gate.

## What was already known

- The frozen concatenation baseline (P08/P09): plain [z_T ; z_A ; z_V] → Linear(64) → ReLU → Dropout(0.3) → Linear(1),
  test MAE 0.399 ± 0.004 over 5 seeds (`FROZEN.md`).
- P19's CMC and normalized contributions C_m of the **frozen baseline**, and P20's stability results. P21 does not read
  any CMC, intervention or P10–P20 output, and nothing about the gating model is chosen with them.
- No gating or attention model had been trained in this study.

## 1. Purpose and scope

Problem statement Experiment 12 needs one simple modality-gated model whose per-sample modality weights w_m can be
compared with normalized counterfactual contribution estimates (P23). P21 only trains the model and saves its weights.
It does not compare them with CMC (P23), does not run any intervention on the gating model, and does not replace the
frozen baseline: every intervention experiment keeps using the frozen baseline.

## 2. Architecture

A three-modality softmax extension of the Gated Multimodal Unit (Arevalo et al., 2017), with one scalar weight per
modality and sample:

| Part | Definition |
|---|---|
| Input | the frozen P03 z-scored pooled features z_T (768), z_A (33), z_V (706), exactly as the frozen baseline sees them |
| Modality encoder | h_m = tanh(W_m z_m + b_m) ∈ R^H, one linear layer per modality |
| Gate | g = W_g [z_T ; z_A ; z_V] + b_g ∈ R^3 (one linear layer on the concatenated input); **w = softmax(g)** |
| Fusion | h = w_T h_T + w_A h_A + w_V h_V |
| Head | Dropout(p) → Linear(H, 1) |
| Output | the prediction ŷ and the per-sample modality weights w = (w_T, w_A, w_V), w_m ∈ (0, 1), Σ_m w_m = 1 |

- The modality weights w_m are the gate's softmax outputs. Nothing else is called a weight.
- The gate depends on all three modalities jointly (one linear map of the concatenation). This is what separates it
  from P22's attention model, which scores each modality from its own representation.
- tanh bounds every encoded value to (−1, 1), so an encoder cannot scale up a modality's representation without
  limit to undo a small weight.
- Default PyTorch initialisation. The gate starts close to uniform weights.
- **Not included (Prompt 21, SR6, problem statement §11):** reliability estimation, uncertainty modelling, trust
  gates, auxiliary or regularisation losses (no entropy, sparsity or balance term on w), softmax temperature, GNNs,
  RAMWN/TG-RAMWN components, or any other adaptive module. If the gate concentrates on one modality, that is
  reported as a result and nothing is added to prevent it.

## 3. Training and selection (same protocol as the frozen baseline)

The protocol is identical to P05–P08 (`config.yaml → baseline`), and it uses the same training function
(`experiments/baseline_training.train_one`):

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
  `results/p21_gating_model/gating_record.json`. **They are never retrained after P21.** P22 and P23 load them through
  `models.gating.GatingModel.load`, which asserts every checksum.
- Every saved prediction and weight is computed by that loader: CPU, float32, input = raw pooled r_m → the frozen
  training-split z-score → gating model, exactly as `models.frozen.FrozenBaseline.predict_raw` does for the baseline.
- **Primary model: seed 0** (the study default). All 5 seed models are saved for seed-spread summaries.
- `weights.csv` holds, for every usable validation and test row and every seed model: id, split, seed, prediction,
  w_T, w_A, w_V. It holds no labels.

## 5. Checks the run asserts

1. Feature, normalisation and manifest checksums (the P03 loaders).
2. Every weight is in [0, 1] and each row's weights sum to 1 (|Σ − 1| ≤ 1e-6).
3. The CPU loader reproduces the predictions of the training device: max |difference| ≤ 1e-4 (the value is reported).
4. The loader's raw-input path equals the z-input path (max |difference| ≤ 1e-5).

## 6. Reported summaries (descriptive; no hypothesis is tested in P21)

On the test rows (headline) and the validation rows:

1. **Prediction performance:** MAE, Pearson, Acc-2 and F1 (MMSA convention), 5-seed mean ± std (ddof = 1), and the
   test 95% CI of the seed mean (1,000 bootstrap resamples), as for the baselines. The frozen baseline's values are
   shown next to them for reference only (SR7: accuracy is not the goal).
2. **Mean weight per modality:** primary model with a 95% percentile bootstrap CI, and the 5-seed mean ± std of the
   per-model means.
3. **Per-row spread of w_m** (primary model): standard deviation and the 5th, 25th, 50th, 75th and 95th percentiles.
4. **Top-weight share:** the fraction of rows on which each modality has the largest weight (primary model with CI;
   5-seed mean ± std).
5. **Weight concentration:** the normalised entropy H(w)/ln 3 per row (1 = equal weights, 0 = one modality only),
   averaged over rows (primary model with CI; 5-seed mean ± std).
6. **Seed consistency of the top-weight modality:** for each of the 10 pairs of seed models, the fraction of rows on
   which both give the largest weight to the same modality; mean, minimum and maximum over the pairs.

Bootstrap: 1,000 resamples of the rows of the split, RNG `derive_seed(0, "bootstrap", "P21")` for the performance CI
and `derive_seed(0, "bootstrap", "P21", "weights")` for the weight summaries, 95% percentile intervals.

## 7. Outputs

- `results/p21_gating_model/`: `results.json`, `report.md`, `grid_validation.csv`, `weights.csv`,
  `gating_record.json`, `checkpoints/seed<k>.pt`
- `figures/p21_gating_model/gating_weights.png`: the distribution of the test-row weights per modality (primary
  model) and the per-seed mean weights

## 8. Wording

A learned gate weight is the model's own allocation of its fused representation. It is not a causal effect and not
a counterfactual contribution estimate. P23 compares the two as an agreement diagnostic only (SR4).
