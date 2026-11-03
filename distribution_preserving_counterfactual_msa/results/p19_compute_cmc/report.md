# P19 — Compute CMC: report

Definitions pre-registered in `analysis/CMC_SPEC.md`. 457 test rows; frozen baseline (`frozen_baseline.json`, checksums asserted), primary model seed 0, 5-seed summaries over seeds [0, 1, 2, 3, 4]. 1000 paired bootstrap resamples (derive_seed(0, 'bootstrap', 'P19')). Run `logs/p19_compute_cmc/cmc_20261103T181215Z_seed0`, commit `c55bb9ba9fda`.

- **Loss:** L(y, yhat) = |clip(yhat, -1, 1) - clip(y, -1, 1)|, y = CH-SIMS multimodal label M.
- **CMC:** CMC_m = L(y, yhat_CF,m) - L(y, yhat); > 0 means the intervention increased the error.
- **Normalized:** C_m = |CMC_m| / sum_k |CMC_k| per row and intervention; undefined when the sum is 0.
- **Wording:** counterfactual contribution estimate, not a causal effect (SR4).

## Table 7 — raw CMC (primary model, mean [95% CI], loss units)

| Intervention | Text CMC | Audio CMC | Visual CMC |
|---|---|---|---|
| Zero | +0.158 [+0.119, +0.199] | +0.090 [+0.059, +0.121] | +0.405 [+0.342, +0.475] |
| Mean | +0.139 [+0.102, +0.175] | +0.007 [+0.000, +0.013] | +0.048 [+0.027, +0.072] |
| Noise (medium) | +0.029 [+0.011, +0.047] | +0.009 [+0.004, +0.014] | +0.017 [+0.004, +0.030] |
| Proposed | +0.247 [+0.199, +0.295] | +0.011 [+0.004, +0.017] | +0.107 [+0.079, +0.136] |
| *Random training (reference)* | +0.212 [+0.168, +0.254] | +0.008 [-0.002, +0.017] | +0.089 [+0.062, +0.118] |

## Table 7 — normalized contribution C_m (primary model, mean [95% CI])

| Intervention | Text C | Audio C | Visual C |
|---|---|---|---|
| Zero | 0.301 [0.278, 0.325] | 0.252 [0.239, 0.265] | 0.447 [0.425, 0.467] |
| Mean | 0.535 [0.511, 0.559] | 0.133 [0.120, 0.146] | 0.333 [0.311, 0.353] |
| Noise (medium) | 0.485 [0.460, 0.508] | 0.169 [0.155, 0.184] | 0.346 [0.324, 0.368] |
| Proposed | 0.561 [0.535, 0.586] | 0.102 [0.092, 0.112] | 0.337 [0.315, 0.361] |
| *Random training (reference)* | 0.531 [0.508, 0.553] | 0.138 [0.126, 0.150] | 0.331 [0.311, 0.352] |

Rows with C undefined (all three CMC exactly 0), excluded from the normalized means: noise_mild 25, noise_medium 21, noise_severe 15, random 1.

## All noise severities (primary model)

| Intervention | Text CMC | Audio CMC | Visual CMC |
|---|---|---|---|
| Noise (mild) | +0.008 [-0.002, +0.018] | -0.001 [-0.004, +0.002] | +0.005 [-0.002, +0.012] |
| Noise (medium) | +0.029 [+0.011, +0.047] | +0.009 [+0.004, +0.014] | +0.017 [+0.004, +0.030] |
| Noise (severe) | +0.111 [+0.078, +0.143] | +0.007 [-0.003, +0.017] | +0.062 [+0.040, +0.082] |

| Intervention | Text C | Audio C | Visual C |
|---|---|---|---|
| Noise (mild) | 0.488 [0.465, 0.511] | 0.160 [0.148, 0.173] | 0.352 [0.331, 0.375] |
| Noise (medium) | 0.485 [0.460, 0.508] | 0.169 [0.155, 0.184] | 0.346 [0.324, 0.368] |
| Noise (severe) | 0.479 [0.455, 0.502] | 0.178 [0.162, 0.194] | 0.343 [0.322, 0.365] |

## 5 frozen seed models (mean ± std of the per-model mean, ddof = 1)

| Intervention | Text CMC | Audio CMC | Visual CMC | Text C | Audio C | Visual C |
|---|---|---|---|---|---|---|
| Zero | +0.159 ± 0.015 | +0.071 ± 0.029 | +0.236 ± 0.129 | 0.334 ± 0.039 | 0.290 ± 0.056 | 0.376 ± 0.060 |
| Mean | +0.134 ± 0.008 | +0.007 ± 0.003 | +0.052 ± 0.007 | 0.531 ± 0.018 | 0.127 ± 0.013 | 0.342 ± 0.020 |
| Noise (mild) | +0.003 ± 0.004 | -0.001 ± 0.001 | +0.005 ± 0.002 | 0.484 ± 0.008 | 0.168 ± 0.011 | 0.348 ± 0.007 |
| Noise (medium) | +0.029 ± 0.007 | +0.007 ± 0.002 | +0.015 ± 0.006 | 0.473 ± 0.013 | 0.171 ± 0.015 | 0.356 ± 0.009 |
| Noise (severe) | +0.097 ± 0.015 | +0.010 ± 0.004 | +0.055 ± 0.006 | 0.465 ± 0.010 | 0.182 ± 0.013 | 0.353 ± 0.016 |
| Proposed | +0.255 ± 0.014 | +0.011 ± 0.002 | +0.106 ± 0.006 | 0.561 ± 0.016 | 0.095 ± 0.008 | 0.344 ± 0.011 |
| Random training (reference) | +0.211 ± 0.012 | +0.006 ± 0.004 | +0.089 ± 0.008 | 0.533 ± 0.014 | 0.127 ± 0.011 | 0.340 ± 0.014 |

## Proposed − other interventions, raw CMC (paired, primary model; descriptive, not a hypothesis test)

| Target | − zero | − mean | − noise (medium) | − random |
|---|---|---|---|---|
| Text | +0.089 [+0.055, +0.120] higher | +0.108 [+0.078, +0.137] higher | +0.218 [+0.171, +0.267] higher | +0.035 [-0.012, +0.079] not significant |
| Audio | -0.080 [-0.112, -0.048] lower | +0.004 [-0.002, +0.009] not significant | +0.001 [-0.007, +0.010] not significant | +0.003 [-0.006, +0.012] not significant |
| Visual | -0.298 [-0.364, -0.232] lower | +0.059 [+0.039, +0.079] higher | +0.090 [+0.059, +0.121] higher | +0.018 [-0.009, +0.044] not significant |

A larger or smaller CMC is not by itself better. Whether CMC from one intervention is more valid is RQ3/RQ4 (P20, P25).

## Sign of CMC, prediction shift and MAE (primary model)

| Target | Intervention | CMC > 0 | CMC < 0 | CMC = 0 | Prediction shift [95% CI] | MAE original → intervened |
|---|---|---:|---:|---:|---|---|
| Text | Zero | 0.637 | 0.363 | 0.000 | 0.410 [0.385, 0.437] | 0.3920 → 0.5498 |
| Text | Mean | 0.632 | 0.368 | 0.000 | 0.375 [0.350, 0.402] | 0.3920 → 0.5305 |
| Text | Noise (mild) | 0.468 | 0.468 | 0.063 | 0.102 [0.094, 0.109] | 0.3920 → 0.3998 |
| Text | Noise (medium) | 0.516 | 0.427 | 0.057 | 0.202 [0.188, 0.216] | 0.3920 → 0.4213 |
| Text | Noise (severe) | 0.597 | 0.350 | 0.053 | 0.399 [0.373, 0.427] | 0.3920 → 0.5033 |
| Text | Proposed | 0.683 | 0.317 | 0.000 | 0.557 [0.520, 0.594] | 0.3920 → 0.6389 |
| Text | Random training (reference) | 0.641 | 0.348 | 0.011 | 0.524 [0.489, 0.559] | 0.3920 → 0.6035 |
| Audio | Zero | 0.562 | 0.376 | 0.061 | 0.442 [0.432, 0.453] | 0.3920 → 0.4822 |
| Audio | Mean | 0.525 | 0.405 | 0.070 | 0.062 [0.057, 0.066] | 0.3920 → 0.3989 |
| Audio | Noise (mild) | 0.481 | 0.438 | 0.081 | 0.026 [0.024, 0.028] | 0.3920 → 0.3909 |
| Audio | Noise (medium) | 0.558 | 0.368 | 0.074 | 0.049 [0.045, 0.052] | 0.3920 → 0.4012 |
| Audio | Noise (severe) | 0.514 | 0.429 | 0.057 | 0.096 [0.089, 0.102] | 0.3920 → 0.3992 |
| Audio | Proposed | 0.523 | 0.411 | 0.066 | 0.065 [0.060, 0.070] | 0.3920 → 0.4026 |
| Audio | Random training (reference) | 0.505 | 0.429 | 0.066 | 0.089 [0.082, 0.094] | 0.3920 → 0.3998 |
| Visual | Zero | 0.652 | 0.291 | 0.057 | 1.543 [1.517, 1.570] | 0.3920 → 0.7972 |
| Visual | Mean | 0.562 | 0.414 | 0.024 | 0.200 [0.185, 0.214] | 0.3920 → 0.4401 |
| Visual | Noise (mild) | 0.470 | 0.462 | 0.068 | 0.062 [0.058, 0.067] | 0.3920 → 0.3972 |
| Visual | Noise (medium) | 0.499 | 0.431 | 0.070 | 0.117 [0.108, 0.125] | 0.3920 → 0.4087 |
| Visual | Noise (severe) | 0.575 | 0.359 | 0.066 | 0.242 [0.226, 0.261] | 0.3920 → 0.4541 |
| Visual | Proposed | 0.604 | 0.359 | 0.037 | 0.290 [0.268, 0.313] | 0.3920 → 0.4989 |
| Visual | Random training (reference) | 0.608 | 0.372 | 0.020 | 0.275 [0.254, 0.297] | 0.3920 → 0.4808 |

## Consistency checks (all asserted by the run)

- Originals vs P09 frozen reference predictions: max |difference| 5.0e-08.
- Conventional predictions vs P10–P12 stored predictions: max |difference| zero 5.0e-08, mean 5.0e-08, noise_mild 5.0e-08, noise_medium 5.0e-08, noise_severe 5.0e-08.
- Conventional mean CMC (primary) vs P10–P12 MAE change: max |difference| 3.7e-09.
- Stored (7 decimals) vs in-memory predictions: max |difference| 5.0e-08. Every number above is computed from the stored file through `analysis.cmc.per_sample`.

Per-sample predictions: `results/p19_compute_cmc/predictions.csv` (sha256 `9b75b8f80c64…`, 50270 rows; ids and predictions only; labels are never stored). Figures: `figures/p19_compute_cmc/cmc_distributions.png`, `figures/p19_compute_cmc/cmc_normalized.png`
