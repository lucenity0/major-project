# P21 — Train a simple gating model: report

Specification: `models/GATING_SPEC.md` (pre-registered). Run `logs/p21_gating_model/gating_20261103T185543Z_seed0`, commit `17b8f471d8b0`; trained on cuda, every saved number from the checksummed CPU loader. Rows: train 1367, valid 455, test 457.

Model: h_m = tanh(W_m z_m), **w = softmax(W_g [z_T ; z_A ; z_V])**, ŷ = Linear(Dropout(Σ_m w_m h_m)); L1 loss on M only. No reliability, uncertainty, trust, auxiliary loss, temperature or GNN (SR6).

## Prediction performance (selected configuration, 5 seeds; test evaluated once, after selection)

| Model | Split | MAE ↓ | Pearson ↑ | Acc-2 | F1 |
|---|---|---|---|---|---|
| Gating | Validation | 0.4279 ± 0.0072 | 0.6151 ± 0.0138 | 0.7393 ± 0.0025 | 0.7470 ± 0.0025 |
| Gating | Test | 0.4134 ± 0.0085 | 0.6409 ± 0.0145 | 0.7947 ± 0.0095 | 0.7989 ± 0.0091 |
| Gating | Test 95% CI (bootstrap, seed mean) | [0.3839, 0.4430] | [0.5822, 0.6935] | [0.7632, 0.8263] | [0.7676, 0.8296] |
| *Frozen baseline (reference)* | Validation | 0.4129 ± 0.0032 | 0.6304 ± 0.0110 | 0.7596 ± 0.0114 | 0.7647 ± 0.0104 |
| *Frozen baseline (reference)* | Test | 0.3986 ± 0.0042 | 0.6682 ± 0.0078 | 0.8039 ± 0.0119 | 0.8050 ± 0.0118 |

Selected configuration (validation only): hidden 128, dropout 0.3, lr 0.0001 (best epochs per seed: [23, 13, 14, 8, 16]). Accuracy is reported for completeness only (SR7).

## Learned modality weights — Test (457 rows)

| Modality | Mean w_m, primary [95% CI] | Mean w_m, 5 seeds | Top-weight share, primary [95% CI] | Top-weight share, 5 seeds |
|---|---|---|---|---|
| Text | 0.3370 [0.3257, 0.3482] | 0.3396 ± 0.0071 | 0.328 [0.287, 0.376] | 0.329 ± 0.016 |
| Audio | 0.3225 [0.3086, 0.3351] | 0.3201 ± 0.0125 | 0.324 [0.280, 0.368] | 0.318 ± 0.044 |
| Visual | 0.3405 [0.3277, 0.3539] | 0.3404 ± 0.0153 | 0.348 [0.304, 0.389] | 0.353 ± 0.047 |

- Normalised weight entropy H(w)/ln 3 (1 = equal, 0 = one modality): primary 0.9206 [0.9132, 0.9278]; 5 seeds 0.9164 ± 0.0134.
- Seed consistency of the top-weight modality (10 model pairs): mean 0.544, range [0.512, 0.575].

Per-row spread of w_m (primary model):

| Modality | SD | Min | P5 | P25 | Median | P75 | P95 | Max |
|---|---|---|---|---|---|---|---|---|
| Text | 0.1273 | 0.0693 | 0.1492 | 0.2443 | 0.3157 | 0.4257 | 0.5591 | 0.7145 |
| Audio | 0.1413 | 0.0505 | 0.1162 | 0.2130 | 0.3054 | 0.4067 | 0.5751 | 0.8192 |
| Visual | 0.1458 | 0.0027 | 0.1336 | 0.2385 | 0.3204 | 0.4276 | 0.5977 | 0.8311 |

## Learned modality weights — Validation (455 rows)

| Modality | Mean w_m, primary [95% CI] | Mean w_m, 5 seeds | Top-weight share, primary [95% CI] | Top-weight share, 5 seeds |
|---|---|---|---|---|
| Text | 0.3505 [0.3383, 0.3629] | 0.3483 ± 0.0080 | 0.378 [0.334, 0.426] | 0.363 ± 0.029 |
| Audio | 0.3166 [0.3037, 0.3285] | 0.3189 ± 0.0112 | 0.290 [0.248, 0.332] | 0.294 ± 0.015 |
| Visual | 0.3329 [0.3203, 0.3461] | 0.3328 ± 0.0137 | 0.332 [0.288, 0.371] | 0.343 ± 0.038 |

- Normalised weight entropy H(w)/ln 3 (1 = equal, 0 = one modality): primary 0.9222 [0.9148, 0.9295]; 5 seeds 0.9180 ± 0.0166.
- Seed consistency of the top-weight modality (10 model pairs): mean 0.511, range [0.473, 0.576].

## Checks (asserted)

- CPU loader vs training device (cuda): max |Δ prediction| 9.54e-07 (≤ 0.0001)
- raw-input path vs z-input path: max |Δ| 7.15e-07 (≤ 1e-05)
- every weight in [0, 1]; max |Σ_m w_m − 1| 1.19e-07 (≤ 1e-06)

## Grid (validation MAE, mean ± std over seeds)

| Config | Hidden | Dropout | LR | Val MAE |
|---:|---:|---:|---:|---|
| 0 | 64 | 0.0 | 0.001 | 0.4458 ± 0.0053 |
| 1 | 64 | 0.0 | 0.0001 | 0.4429 ± 0.0074 |
| 2 | 64 | 0.3 | 0.001 | 0.4496 ± 0.0074 |
| 3 | 64 | 0.3 | 0.0001 | 0.4375 ± 0.0075 |
| 4 | 128 | 0.0 | 0.001 | 0.4367 ± 0.0063 |
| 5 | 128 | 0.0 | 0.0001 | 0.4324 ± 0.0055 |
| 6 | 128 | 0.3 | 0.001 | 0.4439 ± 0.0032 |
| 7 | 128 | 0.3 | 0.0001 | 0.4279 ± 0.0072 **(selected)** |
| 8 | 256 | 0.0 | 0.001 | 0.4400 ± 0.0110 |
| 9 | 256 | 0.0 | 0.0001 | 0.4347 ± 0.0044 |
| 10 | 256 | 0.3 | 0.001 | 0.4461 ± 0.0062 |
| 11 | 256 | 0.3 | 0.0001 | 0.4324 ± 0.0057 |

Gate weights are the model's allocation of its fused representation. They are not counterfactual contribution estimates or causal effects; P23 compares them with normalized CMC as an agreement diagnostic only (SR4).

## Files

- `results.json`: grid, selection, metrics, CI, weight summaries, checks, checksums
- `weights.csv`: per validation/test row and seed model: prediction and w_text, w_audio, w_visual (ids only, no labels)
- `gating_record.json`: frozen record (model, checkpoints and preprocessing with SHA-256) read by `models.gating.GatingModel`
- `grid_validation.csv`: validation MAE of all 60 trainings
- `checkpoints/seed<k>.pt`: the 5 selected seed models
- `figures/p21_gating_model/gating_weights.png`: weight distribution and top-weight share
