# P23 — Compute Weight–Contribution Gap: report

Definitions pre-registered in `analysis/WCG_SPEC.md`. 457 test rows; gating (P21) and attention (P22) models, 5 seed models each (checksums asserted), primary seed 0. 1000 paired bootstrap resamples (derive_seed(0, 'bootstrap', 'P23')), shared by every quantity. Run `logs/p23_weight_contribution_gap/wcg_20261104T062125Z_seed0`, commit `3017116a95b0`.

- **Which CMC:** Answer A (Saanvi, 2026-11-04, before any computation): own-model CMC primary, frozen baseline's P19 CMC secondary.
- **Weights:** w_m = the model's per-sample modality weight on the original test row (gate weights, P21; attention weights, P22); w_m in (0, 1), sum 1.
- **Contribution:** C_m = |CMC_m| / sum_k |CMC_k| per row and intervention, CMC_m = L(y, yhat_CF,m) - L(y, yhat) of the same model (primary) or the frozen baseline (secondary).
- **Normalization:** both are per-sample compositions on the same simplex; no further rescaling.
- **WCG:** WCG = (1/3) sum_m |w_m - C_m| per row; mean over rows.
- **Ranking:** Spearman rho, Kendall tau-b, pairwise ranking agreement between w and |CMC| per row.
- **Wording:** agreement diagnostic, not evidence of causal faithfulness; CMC is a counterfactual contribution estimate, not a causal effect (SR4).

## Supplementary S3 — learned weights vs own-model CMC (primary model, mean over rows [95% CI])

| Model | Intervention | Spearman ↑ | Kendall ↑ | Ranking agreement ↑ | WCG ↓ |
|---|---|---|---|---|---|
| Gating | Zero | +0.189 [+0.123, +0.253] | +0.181 [+0.122, +0.239] | 0.584 [0.554, 0.613] | 0.193 [0.183, 0.201] |
| Gating | Mean | +0.252 [+0.196, +0.307] | +0.224 [+0.172, +0.274] | 0.602 [0.577, 0.627] | 0.210 [0.201, 0.219] |
| Gating | Noise (medium) | +0.282 [+0.220, +0.342] | +0.252 [+0.197, +0.306] | 0.613 [0.587, 0.640] | 0.197 [0.187, 0.207] |
| Gating | Proposed | +0.179 [+0.118, +0.247] | +0.156 [+0.099, +0.216] | 0.570 [0.542, 0.598] | 0.231 [0.222, 0.240] |
| Gating | *Random training (reference)* | +0.212 [+0.148, +0.276] | +0.194 [+0.137, +0.252] | 0.589 [0.561, 0.619] | 0.220 [0.211, 0.230] |
| Attention | Zero | +0.281 [+0.222, +0.343] | +0.258 [+0.202, +0.314] | 0.621 [0.594, 0.649] | 0.198 [0.190, 0.206] |
| Attention | Mean | +0.351 [+0.293, +0.408] | +0.309 [+0.255, +0.363] | 0.651 [0.625, 0.676] | 0.208 [0.200, 0.216] |
| Attention | Noise (medium) | +0.315 [+0.254, +0.380] | +0.279 [+0.223, +0.340] | 0.633 [0.605, 0.664] | 0.186 [0.177, 0.194] |
| Attention | Proposed | +0.335 [+0.278, +0.397] | +0.309 [+0.256, +0.364] | 0.651 [0.625, 0.679] | 0.225 [0.217, 0.234] |
| Attention | *Random training (reference)* | +0.291 [+0.230, +0.357] | +0.271 [+0.214, +0.328] | 0.632 [0.604, 0.661] | 0.219 [0.211, 0.228] |

Chance levels: Spearman 0, Kendall 0, ranking agreement 0.5. WCG ranges from 0 (identical profiles) to 2/3.

### 5 seed models (mean ± std of the per-model means, ddof = 1; seed k's weights vs seed k's own CMC)

| Model | Intervention | Spearman | Kendall | Ranking agreement | WCG |
|---|---|---|---|---|---|
| Gating | Zero | +0.204 ± 0.066 | +0.186 ± 0.058 | 0.582 ± 0.026 | 0.193 ± 0.020 |
| Gating | Mean | +0.250 ± 0.062 | +0.222 ± 0.054 | 0.604 ± 0.026 | 0.221 ± 0.011 |
| Gating | Noise (medium) | +0.237 ± 0.040 | +0.212 ± 0.035 | 0.597 ± 0.015 | 0.200 ± 0.002 |
| Gating | Proposed | +0.215 ± 0.041 | +0.192 ± 0.042 | 0.589 ± 0.021 | 0.235 ± 0.009 |
| Gating | *Random training (reference)* | +0.195 ± 0.046 | +0.174 ± 0.039 | 0.580 ± 0.018 | 0.234 ± 0.008 |
| Attention | Zero | +0.336 ± 0.064 | +0.307 ± 0.061 | 0.646 ± 0.027 | 0.188 ± 0.009 |
| Attention | Mean | +0.367 ± 0.045 | +0.332 ± 0.040 | 0.657 ± 0.018 | 0.207 ± 0.010 |
| Attention | Noise (medium) | +0.330 ± 0.035 | +0.301 ± 0.032 | 0.642 ± 0.015 | 0.188 ± 0.005 |
| Attention | Proposed | +0.330 ± 0.033 | +0.298 ± 0.026 | 0.642 ± 0.012 | 0.220 ± 0.007 |
| Attention | *Random training (reference)* | +0.278 ± 0.011 | +0.253 ± 0.017 | 0.619 ± 0.010 | 0.221 ± 0.006 |

## References (own CMC, primary model; differences paired, [95% CI])

Equal weights = WCG of (1/3, 1/3, 1/3) against the same C. Unpaired = the statistic between the weights of row i and the contribution of row j over all row pairs (both marginals kept, per-sample pairing removed).

| Model | Intervention | WCG | Equal weights | WCG − equal | Unpaired | WCG − unpaired | PA | Unpaired PA | PA − unpaired |
|---|---|---|---|---|---|---|---|---|---|
| Gating | Zero | 0.193 | 0.195 | -0.003 [-0.010, +0.005] not significant | 0.217 | -0.025 [-0.031, -0.018] lower | 0.584 | 0.502 | +0.081 [+0.057, +0.106] higher |
| Gating | Mean | 0.210 | 0.226 | -0.017 [-0.025, -0.008] lower | 0.244 | -0.035 [-0.042, -0.027] lower | 0.602 | 0.499 | +0.103 [+0.079, +0.126] higher |
| Gating | Noise (medium) | 0.197 | 0.212 | -0.015 [-0.023, -0.007] lower | 0.233 | -0.036 [-0.043, -0.029] lower | 0.613 | 0.496 | +0.118 [+0.091, +0.141] higher |
| Gating | Proposed | 0.231 | 0.245 | -0.014 [-0.021, -0.007] lower | 0.258 | -0.027 [-0.034, -0.021] lower | 0.570 | 0.503 | +0.067 [+0.044, +0.090] higher |
| Gating | *Random training (reference)* | 0.220 | 0.232 | -0.012 [-0.020, -0.004] lower | 0.248 | -0.028 [-0.035, -0.021] lower | 0.589 | 0.500 | +0.089 [+0.063, +0.115] higher |
| Attention | Zero | 0.198 | 0.215 | -0.017 [-0.022, -0.012] lower | 0.209 | -0.011 [-0.015, -0.007] lower | 0.621 | 0.565 | +0.057 [+0.033, +0.079] higher |
| Attention | Mean | 0.208 | 0.233 | -0.025 [-0.030, -0.020] lower | 0.221 | -0.013 [-0.018, -0.009] lower | 0.651 | 0.599 | +0.052 [+0.030, +0.074] higher |
| Attention | Noise (medium) | 0.186 | 0.204 | -0.019 [-0.024, -0.014] lower | 0.202 | -0.016 [-0.021, -0.012] lower | 0.633 | 0.556 | +0.077 [+0.050, +0.105] higher |
| Attention | Proposed | 0.225 | 0.247 | -0.021 [-0.027, -0.016] lower | 0.233 | -0.007 [-0.011, -0.004] lower | 0.651 | 0.613 | +0.038 [+0.018, +0.059] higher |
| Attention | *Random training (reference)* | 0.219 | 0.239 | -0.020 [-0.026, -0.015] lower | 0.228 | -0.009 [-0.014, -0.005] lower | 0.632 | 0.595 | +0.037 [+0.015, +0.061] higher |

Spearman and Kendall against their unpaired references:

| Model | Intervention | ρ − unpaired ρ | τ_b − unpaired τ_b |
|---|---|---|---|
| Gating | Zero | +0.171 [+0.119, +0.226] higher | +0.166 [+0.117, +0.216] higher |
| Gating | Mean | +0.237 [+0.186, +0.289] higher | +0.211 [+0.163, +0.257] higher |
| Gating | Noise (medium) | +0.268 [+0.207, +0.323] higher | +0.240 [+0.186, +0.288] higher |
| Gating | Proposed | +0.158 [+0.110, +0.208] higher | +0.138 [+0.093, +0.183] higher |
| Gating | *Random training (reference)* | +0.198 [+0.140, +0.252] higher | +0.182 [+0.128, +0.231] higher |
| Attention | Zero | +0.124 [+0.073, +0.172] higher | +0.117 [+0.070, +0.162] higher |
| Attention | Mean | +0.126 [+0.079, +0.175] higher | +0.106 [+0.061, +0.149] higher |
| Attention | Noise (medium) | +0.176 [+0.117, +0.239] higher | +0.155 [+0.101, +0.212] higher |
| Attention | Proposed | +0.078 [+0.036, +0.123] higher | +0.077 [+0.038, +0.118] higher |
| Attention | *Random training (reference)* | +0.074 [+0.026, +0.126] higher | +0.076 [+0.032, +0.123] higher |

## Proposed − other interventions (own CMC, primary model; paired; descriptive)

Closer agreement with a model's learned weights is not evidence that an intervention gives a more valid attribution (WCG_SPEC §6). For WCG, "lower" means closer.

| Model | Statistic | − zero | − mean | − noise (medium) | − random |
|---|---|---|---|---|---|
| Gating | WCG | +0.039 [+0.026, +0.052] higher | +0.021 [+0.011, +0.032] higher | +0.034 [+0.022, +0.047] higher | +0.011 [-0.001, +0.024] not significant |
| Gating | Spearman ρ | -0.010 [-0.088, +0.076] not significant | -0.073 [-0.138, -0.009] lower | -0.103 [-0.179, -0.028] lower | -0.033 [-0.102, +0.038] not significant |
| Gating | Kendall τ_b | -0.025 [-0.099, +0.047] not significant | -0.068 [-0.128, -0.011] lower | -0.096 [-0.169, -0.029] lower | -0.039 [-0.103, +0.025] not significant |
| Gating | Ranking agreement (PA) | -0.014 [-0.051, +0.021] not significant | -0.033 [-0.063, -0.004] lower | -0.044 [-0.081, -0.010] lower | -0.020 [-0.052, +0.012] not significant |
| Attention | WCG | +0.028 [+0.018, +0.038] higher | +0.017 [+0.008, +0.027] higher | +0.040 [+0.028, +0.052] higher | +0.006 [-0.005, +0.017] not significant |
| Attention | Spearman ρ | +0.054 [-0.009, +0.122] not significant | -0.016 [-0.082, +0.038] not significant | +0.020 [-0.057, +0.093] not significant | +0.043 [-0.020, +0.115] not significant |
| Attention | Kendall τ_b | +0.051 [-0.010, +0.113] not significant | -0.000 [-0.060, +0.054] not significant | +0.030 [-0.039, +0.094] not significant | +0.038 [-0.021, +0.103] not significant |
| Attention | Ranking agreement (PA) | +0.029 [-0.001, +0.061] not significant | -0.000 [-0.030, +0.027] not significant | +0.017 [-0.018, +0.051] not significant | +0.018 [-0.011, +0.053] not significant |

## All noise severities (own CMC, primary model)

| Model | Intervention | Spearman ↑ | Kendall ↑ | Ranking agreement ↑ | WCG ↓ |
|---|---|---|---|---|---|
| Gating | Noise (mild) | +0.244 [+0.181, +0.312] | +0.230 [+0.173, +0.290] | 0.608 [0.580, 0.639] | 0.189 [0.180, 0.199] |
| Gating | Noise (medium) | +0.282 [+0.220, +0.342] | +0.252 [+0.197, +0.306] | 0.613 [0.587, 0.640] | 0.197 [0.187, 0.207] |
| Gating | Noise (severe) | +0.169 [+0.107, +0.233] | +0.148 [+0.090, +0.208] | 0.562 [0.533, 0.592] | 0.197 [0.188, 0.208] |
| Attention | Noise (mild) | +0.294 [+0.234, +0.354] | +0.265 [+0.211, +0.318] | 0.630 [0.603, 0.656] | 0.187 [0.179, 0.195] |
| Attention | Noise (medium) | +0.315 [+0.254, +0.380] | +0.279 [+0.223, +0.340] | 0.633 [0.605, 0.664] | 0.186 [0.177, 0.194] |
| Attention | Noise (severe) | +0.312 [+0.246, +0.376] | +0.292 [+0.232, +0.352] | 0.640 [0.610, 0.670] | 0.182 [0.174, 0.192] |

## Excluded rows (own CMC, primary model)

| Model | Intervention | WCG (C undefined) | Ranking statistics (ranking undefined) |
|---|---|---:|---:|
| Gating | Zero | 0 | 0 |
| Gating | Mean | 0 | 0 |
| Gating | Noise (mild) | 28 | 28 |
| Gating | Noise (medium) | 12 | 13 |
| Gating | Noise (severe) | 8 | 8 |
| Gating | Proposed | 0 | 0 |
| Gating | Random training (reference) | 1 | 1 |
| Attention | Zero | 0 | 0 |
| Attention | Mean | 0 | 0 |
| Attention | Noise (mild) | 16 | 16 |
| Attention | Noise (medium) | 6 | 7 |
| Attention | Noise (severe) | 1 | 2 |
| Attention | Proposed | 0 | 0 |
| Attention | Random training (reference) | 3 | 3 |

## Own-model CMC — gating model (primary [95% CI])

| Intervention | Text CMC | Audio CMC | Visual CMC | Text C | Audio C | Visual C |
|---|---|---|---|---|---|---|
| Zero | +0.158 [+0.122, +0.198] | +0.047 [+0.018, +0.072] | +0.447 [+0.395, +0.499] | 0.284 [0.266, 0.304] | 0.209 [0.193, 0.225] | 0.506 [0.488, 0.525] |
| Mean | +0.133 [+0.097, +0.168] | +0.007 [-0.001, +0.016] | +0.052 [+0.032, +0.074] | 0.511 [0.485, 0.537] | 0.163 [0.147, 0.178] | 0.326 [0.305, 0.347] |
| Noise (mild) | +0.008 [-0.004, +0.020] | -0.000 [-0.005, +0.005] | +0.015 [+0.006, +0.025] | 0.422 [0.399, 0.445] | 0.208 [0.191, 0.225] | 0.370 [0.348, 0.393] |
| Noise (medium) | +0.033 [+0.011, +0.056] | +0.009 [+0.000, +0.018] | +0.034 [+0.014, +0.053] | 0.425 [0.401, 0.450] | 0.196 [0.180, 0.214] | 0.379 [0.356, 0.402] |
| Noise (severe) | +0.094 [+0.061, +0.128] | +0.013 [-0.001, +0.026] | +0.091 [+0.062, +0.119] | 0.433 [0.407, 0.457] | 0.201 [0.184, 0.217] | 0.366 [0.343, 0.389] |
| Proposed | +0.277 [+0.228, +0.325] | +0.010 [+0.002, +0.019] | +0.130 [+0.098, +0.160] | 0.545 [0.521, 0.569] | 0.112 [0.100, 0.123] | 0.344 [0.320, 0.367] |
| Random training (reference) | +0.197 [+0.148, +0.244] | +0.011 [-0.000, +0.022] | +0.098 [+0.070, +0.127] | 0.521 [0.496, 0.546] | 0.161 [0.148, 0.174] | 0.318 [0.295, 0.339] |

5 seed models (mean ± std of the per-model means):

| Intervention | Text CMC | Audio CMC | Visual CMC | Text C | Audio C | Visual C |
|---|---|---|---|---|---|---|
| Zero | +0.149 ± 0.011 | +0.020 ± 0.018 | +0.207 ± 0.169 | 0.383 ± 0.065 | 0.209 ± 0.044 | 0.408 ± 0.093 |
| Mean | +0.134 ± 0.003 | +0.004 ± 0.002 | +0.049 ± 0.011 | 0.536 ± 0.020 | 0.132 ± 0.018 | 0.333 ± 0.017 |
| Noise (mild) | +0.002 ± 0.005 | -0.000 ± 0.001 | +0.007 ± 0.006 | 0.423 ± 0.015 | 0.189 ± 0.012 | 0.388 ± 0.016 |
| Noise (medium) | +0.028 ± 0.011 | +0.007 ± 0.003 | +0.031 ± 0.006 | 0.429 ± 0.021 | 0.185 ± 0.011 | 0.386 ± 0.020 |
| Noise (severe) | +0.094 ± 0.015 | +0.012 ± 0.008 | +0.081 ± 0.011 | 0.444 ± 0.008 | 0.187 ± 0.013 | 0.369 ± 0.007 |
| Proposed | +0.258 ± 0.012 | +0.006 ± 0.004 | +0.111 ± 0.014 | 0.561 ± 0.022 | 0.103 ± 0.009 | 0.336 ± 0.017 |
| Random training (reference) | +0.199 ± 0.004 | +0.005 ± 0.004 | +0.083 ± 0.012 | 0.549 ± 0.021 | 0.130 ± 0.017 | 0.321 ± 0.013 |

## Own-model CMC — attention model (primary [95% CI])

| Intervention | Text CMC | Audio CMC | Visual CMC | Text C | Audio C | Visual C |
|---|---|---|---|---|---|---|
| Zero | +0.171 [+0.135, +0.211] | +0.005 [-0.005, +0.015] | +0.033 [+0.012, +0.055] | 0.540 [0.516, 0.564] | 0.187 [0.174, 0.201] | 0.273 [0.255, 0.291] |
| Mean | +0.151 [+0.114, +0.187] | +0.008 [+0.001, +0.014] | +0.046 [+0.031, +0.063] | 0.567 [0.543, 0.591] | 0.130 [0.118, 0.142] | 0.304 [0.283, 0.325] |
| Noise (mild) | +0.003 [-0.005, +0.011] | -0.001 [-0.005, +0.002] | +0.011 [+0.005, +0.018] | 0.429 [0.404, 0.452] | 0.207 [0.191, 0.224] | 0.365 [0.343, 0.388] |
| Noise (medium) | +0.030 [+0.016, +0.045] | +0.005 [-0.001, +0.011] | +0.023 [+0.013, +0.034] | 0.464 [0.441, 0.487] | 0.207 [0.191, 0.222] | 0.329 [0.307, 0.351] |
| Noise (severe) | +0.068 [+0.044, +0.095] | +0.013 [+0.003, +0.024] | +0.040 [+0.024, +0.058] | 0.457 [0.434, 0.481] | 0.208 [0.195, 0.224] | 0.335 [0.312, 0.356] |
| Proposed | +0.276 [+0.231, +0.322] | +0.007 [+0.000, +0.014] | +0.096 [+0.073, +0.118] | 0.596 [0.573, 0.620] | 0.101 [0.093, 0.110] | 0.303 [0.281, 0.323] |
| Random training (reference) | +0.212 [+0.164, +0.259] | +0.015 [+0.007, +0.023] | +0.070 [+0.051, +0.091] | 0.571 [0.547, 0.594] | 0.135 [0.122, 0.148] | 0.295 [0.275, 0.314] |

5 seed models (mean ± std of the per-model means):

| Intervention | Text CMC | Audio CMC | Visual CMC | Text C | Audio C | Visual C |
|---|---|---|---|---|---|---|
| Zero | +0.169 ± 0.015 | +0.007 ± 0.004 | +0.068 ± 0.052 | 0.513 ± 0.043 | 0.167 ± 0.024 | 0.319 ± 0.048 |
| Mean | +0.146 ± 0.009 | +0.009 ± 0.003 | +0.040 ± 0.006 | 0.559 ± 0.017 | 0.122 ± 0.011 | 0.318 ± 0.013 |
| Noise (mild) | +0.002 ± 0.003 | +0.001 ± 0.002 | +0.005 ± 0.004 | 0.442 ± 0.012 | 0.202 ± 0.006 | 0.356 ± 0.008 |
| Noise (medium) | +0.017 ± 0.008 | +0.006 ± 0.003 | +0.022 ± 0.008 | 0.446 ± 0.013 | 0.204 ± 0.011 | 0.350 ± 0.014 |
| Noise (severe) | +0.072 ± 0.008 | +0.012 ± 0.002 | +0.043 ± 0.012 | 0.457 ± 0.006 | 0.210 ± 0.007 | 0.333 ± 0.006 |
| Proposed | +0.273 ± 0.012 | +0.009 ± 0.004 | +0.095 ± 0.010 | 0.584 ± 0.024 | 0.104 ± 0.012 | 0.312 ± 0.013 |
| Random training (reference) | +0.210 ± 0.010 | +0.012 ± 0.003 | +0.068 ± 0.007 | 0.570 ± 0.015 | 0.127 ± 0.008 | 0.303 ± 0.011 |

## Sample-level correlation per modality: w_m vs own C_m across test rows (primary [95% CI])

| Model | Intervention | Text ρ | Audio ρ | Visual ρ | Text τ_b | Audio τ_b | Visual τ_b |
|---|---|---|---|---|---|---|---|
| Gating | Zero | +0.324 [+0.244, +0.411] | +0.344 [+0.254, +0.429] | +0.169 [+0.081, +0.262] | +0.219 [+0.164, +0.278] | +0.236 [+0.173, +0.295] | +0.115 [+0.055, +0.175] |
| Gating | Mean | +0.347 [+0.265, +0.429] | +0.428 [+0.352, +0.493] | +0.381 [+0.298, +0.460] | +0.239 [+0.181, +0.295] | +0.292 [+0.240, +0.340] | +0.260 [+0.204, +0.317] |
| Gating | Noise (medium) | +0.420 [+0.336, +0.496] | +0.383 [+0.295, +0.463] | +0.340 [+0.261, +0.422] | +0.286 [+0.228, +0.342] | +0.258 [+0.198, +0.314] | +0.227 [+0.173, +0.284] |
| Gating | Proposed | +0.294 [+0.211, +0.378] | +0.412 [+0.335, +0.484] | +0.332 [+0.250, +0.413] | +0.200 [+0.141, +0.259] | +0.279 [+0.224, +0.331] | +0.224 [+0.168, +0.282] |
| Gating | *Random training (reference)* | +0.234 [+0.145, +0.321] | +0.389 [+0.306, +0.459] | +0.347 [+0.258, +0.429] | +0.158 [+0.098, +0.217] | +0.265 [+0.206, +0.317] | +0.233 [+0.173, +0.291] |
| Attention | Zero | +0.320 [+0.234, +0.398] | +0.238 [+0.145, +0.328] | +0.223 [+0.134, +0.309] | +0.217 [+0.159, +0.270] | +0.160 [+0.097, +0.222] | +0.151 [+0.091, +0.211] |
| Attention | Mean | +0.321 [+0.235, +0.406] | +0.256 [+0.169, +0.341] | +0.276 [+0.192, +0.356] | +0.222 [+0.161, +0.282] | +0.176 [+0.117, +0.234] | +0.189 [+0.131, +0.247] |
| Attention | Noise (medium) | +0.366 [+0.278, +0.449] | +0.267 [+0.174, +0.351] | +0.194 [+0.099, +0.283] | +0.249 [+0.187, +0.310] | +0.182 [+0.118, +0.240] | +0.129 [+0.065, +0.190] |
| Attention | Proposed | +0.226 [+0.138, +0.318] | +0.199 [+0.101, +0.289] | +0.217 [+0.123, +0.304] | +0.150 [+0.091, +0.213] | +0.135 [+0.069, +0.197] | +0.144 [+0.083, +0.203] |
| Attention | *Random training (reference)* | +0.269 [+0.170, +0.357] | +0.234 [+0.147, +0.317] | +0.185 [+0.093, +0.274] | +0.184 [+0.118, +0.246] | +0.155 [+0.098, +0.213] | +0.124 [+0.060, +0.186] |

5 seed models (Spearman ρ, mean ± std):

| Model | Intervention | Text ρ | Audio ρ | Visual ρ |
|---|---|---|---|---|
| Gating | Zero | +0.305 ± 0.107 | +0.365 ± 0.117 | +0.196 ± 0.057 |
| Gating | Mean | +0.352 ± 0.081 | +0.426 ± 0.037 | +0.348 ± 0.086 |
| Gating | Noise (medium) | +0.309 ± 0.076 | +0.364 ± 0.027 | +0.291 ± 0.047 |
| Gating | Proposed | +0.298 ± 0.042 | +0.414 ± 0.037 | +0.335 ± 0.050 |
| Gating | *Random training (reference)* | +0.207 ± 0.053 | +0.382 ± 0.022 | +0.275 ± 0.059 |
| Attention | Zero | +0.366 ± 0.066 | +0.379 ± 0.134 | +0.279 ± 0.088 |
| Attention | Mean | +0.385 ± 0.053 | +0.358 ± 0.076 | +0.333 ± 0.054 |
| Attention | Noise (medium) | +0.350 ± 0.063 | +0.319 ± 0.055 | +0.286 ± 0.061 |
| Attention | Proposed | +0.277 ± 0.056 | +0.240 ± 0.046 | +0.298 ± 0.061 |
| Attention | *Random training (reference)* | +0.240 ± 0.057 | +0.251 ± 0.024 | +0.202 ± 0.028 |

## Set-level modality ranking (by mean w_m and by mean C_m)

| Source | seed 0 | seed 1 | seed 2 | seed 3 | seed 4 |
|---|---|---|---|---|---|
| Gating weights | V > T > A | V > T > A | T > A > V | V > T > A | V > T > A |
| Gating own C, zero | V > T > A | T > V > A | V > T > A | T > V > A | T > V > A |
| Gating own C, mean | T > V > A | T > V > A | T > V > A | T > V > A | T > V > A |
| Gating own C, noise (medium) | T > V > A | T > V > A | T > V > A | T > V > A | T > V > A |
| Gating own C, proposed | T > V > A | T > V > A | T > V > A | T > V > A | T > V > A |
| Gating own C, random training (reference) | T > V > A | T > V > A | T > V > A | T > V > A | T > V > A |
| Attention weights | T > V > A | T > V > A | T > V > A | T > V > A | T > V > A |
| Attention own C, zero | T > V > A | T > V > A | T > V > A | T > V > A | T > V > A |
| Attention own C, mean | T > V > A | T > V > A | T > V > A | T > V > A | T > V > A |
| Attention own C, noise (medium) | T > V > A | T > V > A | T > V > A | T > V > A | T > V > A |
| Attention own C, proposed | T > V > A | T > V > A | T > V > A | T > V > A | T > V > A |
| Attention own C, random training (reference) | T > V > A | T > V > A | T > V > A | T > V > A | T > V > A |
| Frozen baseline C, zero | V > T > A | V > T > A | T > V > A | T > V > A | A > T > V |
| Frozen baseline C, mean | T > V > A | T > V > A | T > V > A | T > V > A | T > V > A |
| Frozen baseline C, noise (medium) | T > V > A | T > V > A | T > V > A | T > V > A | T > V > A |
| Frozen baseline C, proposed | T > V > A | T > V > A | T > V > A | T > V > A | T > V > A |
| Frozen baseline C, random training (reference) | T > V > A | T > V > A | T > V > A | T > V > A | T > V > A |

## Secondary — learned weights vs the frozen baseline's CMC (P19)

Seed k's weights against frozen seed k's CMC (pairing by seed number only; different models).

**Primary pair (seed 0 vs seed 0), mean [95% CI]**

| Model | Intervention | Spearman ↑ | Kendall ↑ | Ranking agreement ↑ | WCG ↓ |
|---|---|---|---|---|---|
| Gating | Zero | +0.029 [-0.033, +0.089] | +0.028 [-0.029, +0.082] | 0.466 [0.438, 0.492] | 0.210 [0.200, 0.221] |
| Gating | Mean | -0.020 [-0.082, +0.043] | -0.028 [-0.085, +0.031] | 0.482 [0.454, 0.511] | 0.254 [0.244, 0.264] |
| Gating | Noise (medium) | +0.079 [+0.016, +0.143] | +0.068 [+0.012, +0.125] | 0.526 [0.497, 0.554] | 0.226 [0.215, 0.237] |
| Gating | Proposed | +0.039 [-0.022, +0.102] | +0.028 [-0.028, +0.085] | 0.508 [0.478, 0.536] | 0.250 [0.240, 0.261] |
| Gating | *Random training (reference)* | +0.025 [-0.042, +0.090] | +0.021 [-0.039, +0.080] | 0.506 [0.476, 0.536] | 0.246 [0.236, 0.257] |
| Attention | Zero | +0.188 [+0.121, +0.249] | +0.179 [+0.117, +0.235] | 0.534 [0.503, 0.560] | 0.186 [0.176, 0.195] |
| Attention | Mean | +0.231 [+0.167, +0.298] | +0.209 [+0.152, +0.270] | 0.600 [0.572, 0.631] | 0.225 [0.217, 0.235] |
| Attention | Noise (medium) | +0.182 [+0.118, +0.245] | +0.160 [+0.106, +0.216] | 0.571 [0.543, 0.600] | 0.205 [0.195, 0.214] |
| Attention | Proposed | +0.262 [+0.203, +0.325] | +0.235 [+0.180, +0.290] | 0.611 [0.583, 0.638] | 0.231 [0.221, 0.241] |
| Attention | *Random training (reference)* | +0.245 [+0.180, +0.310] | +0.221 [+0.164, +0.281] | 0.606 [0.577, 0.636] | 0.215 [0.206, 0.224] |

**5 same-seed pairs (mean ± std)**

| Model | Intervention | Spearman | Kendall | Ranking agreement | WCG |
|---|---|---|---|---|---|
| Gating | Zero | +0.079 ± 0.037 | +0.070 ± 0.032 | 0.506 ± 0.036 | 0.201 ± 0.010 |
| Gating | Mean | +0.015 ± 0.047 | +0.009 ± 0.046 | 0.500 ± 0.024 | 0.251 ± 0.008 |
| Gating | Noise (medium) | +0.052 ± 0.030 | +0.044 ± 0.025 | 0.514 ± 0.012 | 0.227 ± 0.005 |
| Gating | Proposed | +0.050 ± 0.025 | +0.043 ± 0.024 | 0.517 ± 0.011 | 0.258 ± 0.005 |
| Gating | *Random training (reference)* | +0.011 ± 0.036 | +0.008 ± 0.031 | 0.498 ± 0.016 | 0.255 ± 0.006 |
| Attention | Zero | +0.124 ± 0.079 | +0.115 ± 0.076 | 0.527 ± 0.016 | 0.185 ± 0.006 |
| Attention | Mean | +0.202 ± 0.044 | +0.184 ± 0.038 | 0.587 ± 0.020 | 0.225 ± 0.007 |
| Attention | Noise (medium) | +0.166 ± 0.036 | +0.149 ± 0.033 | 0.566 ± 0.017 | 0.205 ± 0.005 |
| Attention | Proposed | +0.209 ± 0.041 | +0.186 ± 0.039 | 0.588 ± 0.019 | 0.236 ± 0.004 |
| Attention | *Random training (reference)* | +0.186 ± 0.050 | +0.166 ± 0.046 | 0.577 ± 0.025 | 0.228 ± 0.009 |

**References (primary pair)**

| Model | Intervention | WCG | Equal weights | WCG − equal | Unpaired | WCG − unpaired | PA | Unpaired PA | PA − unpaired |
|---|---|---|---|---|---|---|---|---|---|
| Gating | Zero | 0.210 | 0.186 | +0.024 [+0.018, +0.032] higher | 0.213 | -0.003 [-0.008, +0.004] not significant | 0.466 | 0.456 | +0.010 [-0.014, +0.034] not significant |
| Gating | Mean | 0.254 | 0.236 | +0.018 [+0.010, +0.026] higher | 0.250 | +0.003 [-0.003, +0.009] not significant | 0.482 | 0.505 | -0.023 [-0.046, +0.003] not significant |
| Gating | Noise (medium) | 0.226 | 0.211 | +0.015 [+0.007, +0.023] higher | 0.231 | -0.005 [-0.011, +0.002] not significant | 0.526 | 0.499 | +0.026 [+0.000, +0.051] higher |
| Gating | Proposed | 0.250 | 0.245 | +0.005 [-0.003, +0.013] not significant | 0.259 | -0.008 [-0.014, -0.003] lower | 0.508 | 0.504 | +0.004 [-0.017, +0.025] not significant |
| Gating | *Random training (reference)* | 0.246 | 0.226 | +0.020 [+0.012, +0.028] higher | 0.242 | +0.004 [-0.002, +0.010] not significant | 0.506 | 0.504 | +0.002 [-0.021, +0.025] not significant |
| Attention | Zero | 0.186 | 0.186 | -0.000 [-0.006, +0.005] not significant | 0.191 | -0.005 [-0.009, -0.001] lower | 0.534 | 0.498 | +0.036 [+0.011, +0.060] higher |
| Attention | Mean | 0.225 | 0.236 | -0.010 [-0.016, -0.005] lower | 0.225 | +0.001 [-0.004, +0.005] not significant | 0.600 | 0.597 | +0.003 [-0.018, +0.027] not significant |
| Attention | Noise (medium) | 0.205 | 0.211 | -0.006 [-0.011, -0.000] lower | 0.204 | +0.001 [-0.003, +0.006] not significant | 0.571 | 0.578 | -0.007 [-0.030, +0.016] not significant |
| Attention | Proposed | 0.231 | 0.245 | -0.014 [-0.019, -0.009] lower | 0.232 | -0.001 [-0.005, +0.003] not significant | 0.611 | 0.607 | +0.003 [-0.015, +0.024] not significant |
| Attention | *Random training (reference)* | 0.215 | 0.226 | -0.011 [-0.016, -0.006] lower | 0.215 | -0.000 [-0.004, +0.004] not significant | 0.606 | 0.598 | +0.008 [-0.014, +0.030] not significant |

## Own CMC ranking vs the frozen baseline's CMC ranking (per-row PA, seed 0 vs seed 0 [95% CI])

| Intervention | Gating | Attention |
|---|---|---|
| Zero | 0.591 [0.562, 0.616] | 0.516 [0.491, 0.545] |
| Mean | 0.677 [0.651, 0.703] | 0.717 [0.694, 0.742] |
| Noise (mild) | 0.626 [0.597, 0.655] | 0.618 [0.589, 0.644] |
| Noise (medium) | 0.608 [0.581, 0.636] | 0.625 [0.597, 0.654] |
| Noise (severe) | 0.612 [0.585, 0.640] | 0.605 [0.575, 0.634] |
| Proposed | 0.767 [0.743, 0.791] | 0.790 [0.768, 0.812] |
| Random training (reference) | 0.708 [0.681, 0.731] | 0.742 [0.717, 0.766] |

## Checks (all asserted by the run)

- The 5 frozen baseline models on P23's intervened inputs reproduce P19's stored predictions: max |Δ| 5.0e-08 (≤ 1e-06).
- The loaders' test predictions and weights equal P21's / P22's `weights.csv` (checksums asserted): gating prediction 5.0e-08, weights 5.0e-08, |Σw − 1| 1.2e-07; attention prediction 5.0e-08, weights 5.0e-08, |Σw − 1| 1.2e-07.
- Stored (7 decimals) vs in-memory predictions: max |Δ| 5.0e-08. Every number is computed from the stored file through `analysis.cmc.per_sample`.
- P11 training means and P14 candidates match their checksums; every candidate is a usable training row; every intervened input leaves the non-target modalities unchanged.

WCG is an agreement diagnostic. A low WCG is not evidence of causal faithfulness, and learned weights are not ground truth for modality contribution (SR4).

## Files

- `predictions.csv`: 100540 rows, sha256 `cd585798fd2d…` (ids and predictions only; labels, per-row CMC, C and WCG are never stored)
- `wcg.json`: every estimate with its CI, references, differences, descriptive analyses and checks
- `wcg_table.csv`: long format (comparison × model × condition × statistic; primary estimate, CI, rows, 5-seed mean and std)
- `figures/p23_weight_contribution_gap/weight_vs_contribution.png`
- `figures/p23_weight_contribution_gap/wcg_distribution.png`
