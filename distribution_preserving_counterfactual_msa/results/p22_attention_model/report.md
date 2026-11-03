# P22 — Train a simple attention model: report

Specification: `models/ATTENTION_SPEC.md` (pre-registered). Run `logs/p22_attention_model/attention_20261103T191327Z_seed0`, commit `f720cec8398c`; trained on cuda, every saved number from the checksummed CPU loader. Rows: train 1367, valid 455, test 457.

Model: h_m = tanh(W_m z_m), e_m = q^T tanh(W_a h_m + b_a) with **one scorer shared by the three modalities**, **α = softmax(e_T, e_A, e_V)**, ŷ = Linear(Dropout(Σ_m α_m h_m)); L1 loss on M only. No reliability, uncertainty, trust, auxiliary loss, temperature, multi-head or cross-modal attention or GNN (SR6).

## Prediction performance (selected configuration, 5 seeds; test evaluated once, after selection)

| Model | Split | MAE ↓ | Pearson ↑ | Acc-2 | F1 |
|---|---|---|---|---|---|
| Attention | Validation | 0.4271 ± 0.0049 | 0.6141 ± 0.0059 | 0.7305 ± 0.0131 | 0.7390 ± 0.0124 |
| Attention | Test | 0.4082 ± 0.0051 | 0.6501 ± 0.0094 | 0.7899 ± 0.0093 | 0.7945 ± 0.0087 |
| Attention | Test 95% CI (bootstrap, seed mean) | [0.3780, 0.4371] | [0.5950, 0.7024] | [0.7575, 0.8214] | [0.7625, 0.8248] |
| *Gating model, P21 (reference)* | Validation | 0.4279 ± 0.0072 | 0.6151 ± 0.0138 | 0.7393 ± 0.0025 | 0.7470 ± 0.0025 |
| *Gating model, P21 (reference)* | Test | 0.4134 ± 0.0085 | 0.6409 ± 0.0145 | 0.7947 ± 0.0095 | 0.7989 ± 0.0091 |
| *Frozen baseline (reference)* | Validation | 0.4129 ± 0.0032 | 0.6304 ± 0.0110 | 0.7596 ± 0.0114 | 0.7647 ± 0.0104 |
| *Frozen baseline (reference)* | Test | 0.3986 ± 0.0042 | 0.6682 ± 0.0078 | 0.8039 ± 0.0119 | 0.8050 ± 0.0118 |

Selected configuration (validation only): hidden 256, dropout 0.3, lr 0.0001 (best epochs per seed: [5, 8, 6, 14, 5]). Accuracy is reported for completeness only (SR7).

## Learned modality weights — Test (457 rows)

| Modality | Mean α_m, primary [95% CI] | Mean α_m, 5 seeds | Top-weight share, primary [95% CI] | Top-weight share, 5 seeds |
|---|---|---|---|---|
| Text | 0.3631 [0.3548, 0.3718] | 0.3688 ± 0.0101 | 0.464 [0.416, 0.512] | 0.456 ± 0.011 |
| Audio | 0.2831 [0.2772, 0.2888] | 0.2758 ± 0.0123 | 0.103 [0.077, 0.131] | 0.140 ± 0.026 |
| Visual | 0.3538 [0.3477, 0.3597] | 0.3554 ± 0.0034 | 0.433 [0.389, 0.479] | 0.405 ± 0.026 |

- Normalised weight entropy H(α)/ln 3 (1 = equal, 0 = one modality): primary 0.9701 [0.9673, 0.9727]; 5 seeds 0.9482 ± 0.0212.
- Seed consistency of the top-weight modality (10 model pairs): mean 0.662, range [0.626, 0.720].

Per-row spread of α_m (primary model):

| Modality | SD | Min | P5 | P25 | Median | P75 | P95 | Max |
|---|---|---|---|---|---|---|---|---|
| Text | 0.0964 | 0.1434 | 0.2207 | 0.2928 | 0.3568 | 0.4252 | 0.5400 | 0.6872 |
| Audio | 0.0628 | 0.1270 | 0.1813 | 0.2426 | 0.2801 | 0.3257 | 0.3913 | 0.4651 |
| Visual | 0.0709 | 0.1712 | 0.2320 | 0.3055 | 0.3573 | 0.4041 | 0.4686 | 0.5390 |

## Learned modality weights — Validation (455 rows)

| Modality | Mean α_m, primary [95% CI] | Mean α_m, 5 seeds | Top-weight share, primary [95% CI] | Top-weight share, 5 seeds |
|---|---|---|---|---|
| Text | 0.3757 [0.3669, 0.3840] | 0.3833 ± 0.0144 | 0.521 [0.477, 0.565] | 0.506 ± 0.038 |
| Audio | 0.2766 [0.2710, 0.2823] | 0.2686 ± 0.0120 | 0.084 [0.059, 0.108] | 0.110 ± 0.024 |
| Visual | 0.3476 [0.3412, 0.3543] | 0.3481 ± 0.0047 | 0.396 [0.352, 0.440] | 0.384 ± 0.030 |

- Normalised weight entropy H(α)/ln 3 (1 = equal, 0 = one modality): primary 0.9695 [0.9669, 0.9724]; 5 seeds 0.9472 ± 0.0214.
- Seed consistency of the top-weight modality (10 model pairs): mean 0.664, range [0.624, 0.705].

## Trained attention vs its initialisation (pre-registered, item 7)

Each seed model against the same seed's untrained model, rebuilt with `set_seed(seed)` as `train_one` builds it. P21 ran the same comparison for the gating model post hoc (`results/p21_gating_model/posthoc_gate_init.md`).

**Test**

| Seed | Mean abs(α − α_init) | r(α, α_init) T / A / V | Same top modality as init | Entropy init → trained | Per-row SD init → trained (T / A / V) | Scorer ‖Δθ‖/‖θ_init‖ |
|---:|---|---|---|---|---|---|
| 0 | 0.0694 | 0.321 / 0.199 / 0.186 | 0.418 | 0.994 → 0.970 | 0.043 → 0.096 / 0.036 → 0.063 / 0.033 → 0.071 | 0.069 |
| 1 | 0.0906 | 0.177 / 0.358 / 0.277 | 0.405 | 0.995 → 0.943 | 0.033 → 0.126 / 0.036 → 0.097 / 0.034 → 0.107 | 0.088 |
| 2 | 0.0845 | 0.200 / 0.216 / 0.273 | 0.409 | 0.995 → 0.953 | 0.036 → 0.122 / 0.034 → 0.078 / 0.030 → 0.094 | 0.076 |
| 3 | 0.1104 | 0.264 / 0.342 / 0.154 | 0.414 | 0.996 → 0.915 | 0.035 → 0.149 / 0.032 → 0.116 / 0.028 → 0.128 | 0.109 |
| 4 | 0.0841 | 0.190 / 0.189 / -0.110 | 0.302 | 0.995 → 0.960 | 0.037 → 0.109 / 0.034 → 0.076 / 0.032 → 0.093 | 0.070 |

**Validation**

| Seed | Mean abs(α − α_init) | r(α, α_init) T / A / V | Same top modality as init | Entropy init → trained | Per-row SD init → trained (T / A / V) | Scorer ‖Δθ‖/‖θ_init‖ |
|---:|---|---|---|---|---|---|
| 0 | 0.0705 | 0.307 / 0.167 / 0.184 | 0.387 | 0.994 → 0.970 | 0.043 → 0.094 / 0.037 → 0.060 / 0.031 → 0.070 | 0.069 |
| 1 | 0.0902 | 0.298 / 0.349 / 0.403 | 0.435 | 0.994 → 0.942 | 0.039 → 0.119 / 0.042 → 0.096 / 0.037 → 0.106 | 0.088 |
| 2 | 0.0868 | 0.174 / 0.157 / 0.332 | 0.415 | 0.995 → 0.951 | 0.038 → 0.120 / 0.038 → 0.075 / 0.031 → 0.094 | 0.076 |
| 3 | 0.1121 | 0.143 / 0.256 / 0.107 | 0.411 | 0.996 → 0.914 | 0.033 → 0.143 / 0.033 → 0.112 / 0.028 → 0.129 | 0.109 |
| 4 | 0.0822 | 0.254 / 0.244 / -0.052 | 0.341 | 0.995 → 0.960 | 0.036 → 0.105 / 0.033 → 0.076 / 0.030 → 0.093 | 0.070 |

## Agreement with the gating model's weights (item 8, descriptive)

Seed k's attention model against seed k's gating model (P21 `weights.csv`, checksum asserted), on the same rows. Reference: the within-model seed consistency of the top-weight modality.

| Split | Pair | r(α_m, w_m) T / A / V | Mean abs(α_m − w_m) T / A / V | Same top modality |
|---|---|---|---|---|
| Test | primary (seed 0) | 0.518 / 0.240 / 0.373 | 0.095 / 0.113 / 0.111 | 0.475 |
| Test | 5 same-seed pairs | 0.548 ± 0.076 / 0.347 ± 0.084 / 0.370 ± 0.064 | 0.099 ± 0.013 / 0.116 ± 0.007 / 0.117 ± 0.005 | 0.498 ± 0.034 |
| Validation | primary (seed 0) | 0.476 / 0.284 / 0.368 | 0.096 / 0.107 / 0.107 | 0.464 |
| Validation | 5 same-seed pairs | 0.514 ± 0.062 / 0.373 ± 0.078 / 0.367 ± 0.081 | 0.102 ± 0.013 / 0.116 ± 0.010 / 0.113 ± 0.007 | 0.476 ± 0.022 |

Within-model seed consistency of the top-weight modality (mean over 10 seed pairs): attention 0.662 (test) / 0.664 (validation); gating 0.544 / 0.511. Chance ≈ 1/3.

## Checks (asserted)

- CPU loader vs training device (cuda): max |Δ prediction| 4.77e-07 (≤ 0.0001)
- raw-input path vs z-input path: max |Δ| 4.77e-07 (≤ 1e-05)
- every weight in [0, 1]; max |Σ_m α_m − 1| 1.34e-07 (≤ 1e-06)
- own-representation scoring: permuting one modality across the test rows changes the other modalities' scores by at most 0.00e+00 (≤ 1e-06)

## Grid (validation MAE, mean ± std over seeds)

| Config | Hidden | Dropout | LR | Val MAE |
|---:|---:|---:|---:|---|
| 0 | 64 | 0.0 | 0.001 | 0.4349 ± 0.0047 |
| 1 | 64 | 0.0 | 0.0001 | 0.4320 ± 0.0058 |
| 2 | 64 | 0.3 | 0.001 | 0.4333 ± 0.0035 |
| 3 | 64 | 0.3 | 0.0001 | 0.4291 ± 0.0046 |
| 4 | 128 | 0.0 | 0.001 | 0.4338 ± 0.0031 |
| 5 | 128 | 0.0 | 0.0001 | 0.4294 ± 0.0067 |
| 6 | 128 | 0.3 | 0.001 | 0.4314 ± 0.0073 |
| 7 | 128 | 0.3 | 0.0001 | 0.4271 ± 0.0039 |
| 8 | 256 | 0.0 | 0.001 | 0.4341 ± 0.0045 |
| 9 | 256 | 0.0 | 0.0001 | 0.4302 ± 0.0065 |
| 10 | 256 | 0.3 | 0.001 | 0.4347 ± 0.0064 |
| 11 | 256 | 0.3 | 0.0001 | 0.4271 ± 0.0049 **(selected)** |

Attention weights are the model's allocation of its fused representation. They are not counterfactual contribution estimates or causal effects; P23 compares them with normalized CMC as an agreement diagnostic only (SR4).

## Files

- `results.json`: grid, selection, metrics, CI, weight summaries, initialisation comparison, gating agreement, checks, checksums
- `weights.csv`: per validation/test row and seed model: prediction and the attention weights as w_text, w_audio, w_visual (same columns as P21; ids only, no labels)
- `attention_record.json`: frozen record (model, checkpoints and preprocessing with SHA-256) read by `models.attention.AttentionModel`
- `grid_validation.csv`: validation MAE of all 60 trainings
- `checkpoints/seed<k>.pt`: the 5 selected seed models
- `figures/p22_attention_model/attention_weights.png`: weight distribution and top-weight share, with the gating model's primary values as reference
