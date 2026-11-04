# P25 — Compare CMC with corruption sensitivity: report

Gate G5 criterion pre-registered in P24 (`analysis/GATE_CRITERIA.md`, section "G5 (P25)"). 457 test rows, 1371 pooled (row, modality) pairs. CMC from `results/p19_compute_cmc/predictions.csv` (sha256 `9b75b8f80c64…`), CS from `results/p24_controlled_corruption/predictions.csv` (sha256 `15df8013f174…`), both checked against their records. Frozen models [0, 1, 2, 3, 4] (primary 0). 1000 cluster-bootstrap resamples (derive_seed(0, 'bootstrap', 'P25')). Run `logs/p25_cmc_vs_corruption/behavioral_20261104T071355Z_seed0`, commit `7f90ad7668c0`.

- **CMC:** CMC_m(x; I) = L(y, yhat_CF,m) - L(y, yhat), from results/p19_compute_cmc/predictions.csv.
- **CS:** CS_m(x; s) = L(y, yhat_corr,m) - L(y, yhat), from results/p24_controlled_corruption/predictions.csv.
- **Loss:** L(y, yhat) = |clip(yhat, -1, 1) - clip(y, -1, 1)|, y the multimodal label M.
- **Pooled:** Spearman rho over the 3n (test row, modality) pairs; signed values; average ranks for ties.
- **Within modality:** the same over the n test rows of one modality.
- **Bootstrap:** cluster bootstrap by test row (a resampled row brings its three pairs), shared by every intervention, severity and statistic; 95% percentile intervals.
- **Wording:** behavioral validation (an agreement diagnostic), not causal proof (SR4).

## Table 9 — CMC–sensitivity Spearman (pooled; estimate [95% CI]; 5-seed mean ± std)

| Attribution method | Severity | CMC–Sensitivity Spearman ↑ | Kendall τ_b | 5 seeds (Spearman) |
|---|---|---|---|---|
| Zero | Mild | +0.065 [+0.015, +0.112] | +0.043 [+0.010, +0.075] | +0.075 ± 0.021 |
| Zero | Medium | +0.136 [+0.085, +0.188] | +0.092 [+0.057, +0.127] | +0.138 ± 0.017 |
| Zero | Severe | +0.151 [+0.099, +0.198] | +0.102 [+0.067, +0.135] | +0.145 ± 0.030 |
| Mean | Mild | +0.157 [+0.095, +0.217] | +0.110 [+0.066, +0.153] | +0.143 ± 0.012 |
| Mean | Medium | +0.227 [+0.166, +0.284] | +0.159 [+0.115, +0.199] | +0.214 ± 0.024 |
| Mean | Severe | +0.299 [+0.243, +0.360] | +0.212 [+0.171, +0.257] | +0.261 ± 0.036 |
| Noise (medium) | Mild | +0.087 [+0.026, +0.150] | +0.058 [+0.015, +0.105] | +0.063 ± 0.031 |
| Noise (medium) | Medium | +0.092 [+0.037, +0.150] | +0.063 [+0.025, +0.104] | +0.046 ± 0.044 |
| Noise (medium) | Severe | +0.098 [+0.039, +0.159] | +0.069 [+0.028, +0.113] | +0.051 ± 0.031 |
| Proposed | Mild | +0.112 [+0.050, +0.175] | +0.078 [+0.032, +0.124] | +0.119 ± 0.014 |
| Proposed | Medium | +0.201 [+0.144, +0.261] | +0.141 [+0.101, +0.185] | +0.197 ± 0.012 |
| Proposed | Severe | +0.235 [+0.178, +0.294] | +0.163 [+0.121, +0.207] | +0.218 ± 0.023 |
| *Random training (reference)* | Mild | +0.111 [+0.051, +0.166] | +0.075 [+0.034, +0.115] | +0.109 ± 0.026 |
| *Random training (reference)* | Medium | +0.182 [+0.128, +0.239] | +0.128 [+0.088, +0.169] | +0.174 ± 0.024 |
| *Random training (reference)* | Severe | +0.245 [+0.196, +0.302] | +0.173 [+0.137, +0.214] | +0.231 ± 0.018 |

## Gate G5

| Severity | (a) proposed ρ CI above 0 | (b) proposed − zero | proposed − mean | proposed − noise (medium) |
|---|---|---|---|---|
| Mild | +0.112 [+0.050, +0.175] yes | +0.047 [-0.015, +0.110] not significant | -0.045 [-0.093, +0.003] not significant | +0.025 [-0.060, +0.111] not significant |
| Medium | +0.201 [+0.144, +0.261] yes | +0.065 [+0.005, +0.124] higher | -0.026 [-0.073, +0.019] not significant | +0.109 [+0.029, +0.184] higher |
| Severe | +0.235 [+0.178, +0.294] yes | +0.084 [+0.021, +0.148] higher | -0.064 [-0.116, -0.015] lower | +0.138 [+0.053, +0.221] higher |

Guard (c), within-modality differences at the medium severity (proposed − I, Spearman ρ_m):

| Modality | − zero | − mean | − noise (medium) |
|---|---|---|---|
| Text | -0.003 [-0.075, +0.064] not significant | -0.023 [-0.087, +0.039] not significant | +0.175 [+0.050, +0.284] higher |
| Audio | +0.177 [+0.031, +0.330] higher | -0.048 [-0.132, +0.043] not significant | +0.145 [-0.000, +0.277] not significant |
| Visual | -0.084 [-0.199, +0.027] not significant | -0.065 [-0.140, +0.014] not significant | -0.090 [-0.216, +0.030] not significant |

**G5 outcome: FAIL.**

Descriptive, not changing G5: the same rule with Kendall τ_b gives FAIL. Rules (a) and (b) recomputed within each modality: Spearman ρ Text FAIL, Audio FAIL, Visual FAIL; Kendall τ_b Text FAIL, Audio FAIL, Visual FAIL.

## Proposed − other interventions, pooled (paired; Spearman / Kendall)

| Severity | Proposed − | Spearman | Kendall τ_b |
|---|---|---|---|
| Mild | Zero | +0.047 [-0.015, +0.110] not significant | +0.035 [-0.010, +0.082] not significant |
| Mild | Mean | -0.045 [-0.093, +0.003] not significant | -0.032 [-0.068, +0.002] not significant |
| Mild | Noise (medium) | +0.025 [-0.060, +0.111] not significant | +0.020 [-0.042, +0.080] not significant |
| Mild | Random training (reference) (descriptive) | +0.001 [-0.062, +0.064] not significant | +0.003 [-0.044, +0.048] not significant |
| Mild | Noise (mild) (descriptive) | +0.089 [-0.003, +0.180] not significant | +0.059 [-0.006, +0.125] not significant |
| Mild | Noise (severe) (descriptive) | +0.036 [-0.050, +0.118] not significant | +0.023 [-0.038, +0.085] not significant |
| Medium | Zero | +0.065 [+0.005, +0.124] higher | +0.050 [+0.008, +0.092] higher |
| Medium | Mean | -0.026 [-0.073, +0.019] not significant | -0.017 [-0.051, +0.015] not significant |
| Medium | Noise (medium) | +0.109 [+0.029, +0.184] higher | +0.078 [+0.020, +0.133] higher |
| Medium | Random training (reference) (descriptive) | +0.018 [-0.046, +0.084] not significant | +0.014 [-0.034, +0.061] not significant |
| Medium | Noise (mild) (descriptive) | +0.160 [+0.088, +0.237] higher | +0.112 [+0.059, +0.167] higher |
| Medium | Noise (severe) (descriptive) | +0.113 [+0.028, +0.194] higher | +0.082 [+0.022, +0.142] higher |
| Severe | Zero | +0.084 [+0.021, +0.148] higher | +0.061 [+0.018, +0.107] higher |
| Severe | Mean | -0.064 [-0.116, -0.015] lower | -0.049 [-0.087, -0.013] lower |
| Severe | Noise (medium) | +0.138 [+0.053, +0.221] higher | +0.094 [+0.032, +0.153] higher |
| Severe | Random training (reference) (descriptive) | -0.009 [-0.075, +0.053] not significant | -0.010 [-0.058, +0.034] not significant |
| Severe | Noise (mild) (descriptive) | +0.220 [+0.139, +0.298] higher | +0.151 [+0.092, +0.209] higher |
| Severe | Noise (severe) (descriptive) | +0.122 [+0.035, +0.204] higher | +0.085 [+0.023, +0.143] higher |

## Within-modality Spearman ρ, per modality (estimate [95% CI])

| Intervention | Severity | Text | Audio | Visual |
|---|---|---|---|---|
| Zero | Mild | +0.214 [+0.128, +0.302] | -0.037 [-0.135, +0.051] | -0.033 [-0.134, +0.065] |
| Zero | Medium | +0.333 [+0.252, +0.409] | -0.033 [-0.127, +0.049] | +0.048 [-0.052, +0.144] |
| Zero | Severe | +0.429 [+0.343, +0.507] | +0.028 [-0.070, +0.114] | +0.030 [-0.066, +0.117] |
| Mean | Mild | +0.227 [+0.139, +0.311] | +0.130 [+0.040, +0.222] | +0.043 [-0.050, +0.141] |
| Mean | Medium | +0.353 [+0.272, +0.428] | +0.192 [+0.091, +0.288] | +0.029 [-0.064, +0.123] |
| Mean | Severe | +0.450 [+0.368, +0.523] | +0.194 [+0.094, +0.289] | +0.103 [+0.012, +0.193] |
| Noise (mild) | Mild | -0.049 [-0.147, +0.041] | -0.016 [-0.109, +0.072] | +0.184 [+0.086, +0.272] |
| Noise (mild) | Medium | +0.025 [-0.070, +0.111] | -0.067 [-0.170, +0.033] | +0.133 [+0.037, +0.229] |
| Noise (mild) | Severe | -0.043 [-0.131, +0.046] | -0.036 [-0.136, +0.061] | +0.134 [+0.032, +0.237] |
| Noise (medium) | Mild | +0.189 [+0.101, +0.277] | -0.011 [-0.103, +0.087] | -0.030 [-0.123, +0.063] |
| Noise (medium) | Medium | +0.155 [+0.063, +0.247] | -0.001 [-0.094, +0.104] | +0.054 [-0.034, +0.151] |
| Noise (medium) | Severe | +0.133 [+0.035, +0.224] | -0.055 [-0.149, +0.044] | +0.096 [+0.008, +0.189] |
| Noise (severe) | Mild | +0.094 [+0.001, +0.179] | -0.065 [-0.157, +0.024] | +0.059 [-0.031, +0.152] |
| Noise (severe) | Medium | +0.183 [+0.085, +0.269] | -0.093 [-0.190, -0.003] | +0.029 [-0.063, +0.131] |
| Noise (severe) | Severe | +0.195 [+0.101, +0.285] | -0.053 [-0.152, +0.045] | +0.011 [-0.080, +0.108] |
| Proposed | Mild | +0.178 [+0.083, +0.263] | +0.120 [+0.024, +0.213] | -0.029 [-0.127, +0.072] |
| Proposed | Medium | +0.330 [+0.240, +0.409] | +0.144 [+0.043, +0.246] | -0.036 [-0.125, +0.055] |
| Proposed | Severe | +0.380 [+0.293, +0.463] | +0.081 [-0.018, +0.173] | +0.022 [-0.062, +0.114] |
| Random training (reference) | Mild | +0.187 [+0.098, +0.274] | +0.044 [-0.043, +0.139] | -0.009 [-0.109, +0.094] |
| Random training (reference) | Medium | +0.269 [+0.171, +0.353] | +0.135 [+0.039, +0.228] | +0.052 [-0.047, +0.164] |
| Random training (reference) | Severe | +0.321 [+0.229, +0.405] | +0.142 [+0.053, +0.239] | +0.156 [+0.058, +0.252] |

## Within-modality Kendall τ_b, per modality (estimate [95% CI])

| Intervention | Severity | Text | Audio | Visual |
|---|---|---|---|---|
| Zero | Mild | +0.143 [+0.087, +0.204] | -0.024 [-0.090, +0.036] | -0.022 [-0.092, +0.047] |
| Zero | Medium | +0.225 [+0.168, +0.280] | -0.021 [-0.084, +0.035] | +0.033 [-0.036, +0.101] |
| Zero | Severe | +0.298 [+0.237, +0.355] | +0.020 [-0.046, +0.080] | +0.019 [-0.046, +0.080] |
| Mean | Mild | +0.152 [+0.093, +0.209] | +0.089 [+0.028, +0.154] | +0.029 [-0.034, +0.095] |
| Mean | Medium | +0.236 [+0.181, +0.288] | +0.131 [+0.061, +0.199] | +0.020 [-0.041, +0.082] |
| Mean | Severe | +0.314 [+0.255, +0.370] | +0.131 [+0.063, +0.199] | +0.070 [+0.010, +0.129] |
| Noise (mild) | Mild | -0.034 [-0.104, +0.027] | -0.009 [-0.074, +0.052] | +0.129 [+0.061, +0.193] |
| Noise (mild) | Medium | +0.018 [-0.047, +0.077] | -0.045 [-0.116, +0.024] | +0.090 [+0.025, +0.157] |
| Noise (mild) | Severe | -0.030 [-0.088, +0.029] | -0.023 [-0.094, +0.044] | +0.095 [+0.024, +0.168] |
| Noise (medium) | Mild | +0.126 [+0.066, +0.186] | -0.009 [-0.073, +0.058] | -0.021 [-0.085, +0.044] |
| Noise (medium) | Medium | +0.106 [+0.044, +0.170] | -0.004 [-0.068, +0.066] | +0.037 [-0.026, +0.104] |
| Noise (medium) | Severe | +0.090 [+0.022, +0.152] | -0.035 [-0.101, +0.033] | +0.067 [+0.005, +0.132] |
| Noise (severe) | Mild | +0.065 [+0.001, +0.122] | -0.045 [-0.108, +0.015] | +0.042 [-0.020, +0.105] |
| Noise (severe) | Medium | +0.127 [+0.059, +0.186] | -0.063 [-0.129, -0.002] | +0.023 [-0.041, +0.093] |
| Noise (severe) | Severe | +0.133 [+0.067, +0.198] | -0.034 [-0.103, +0.034] | +0.009 [-0.052, +0.076] |
| Proposed | Mild | +0.122 [+0.057, +0.181] | +0.078 [+0.012, +0.143] | -0.019 [-0.087, +0.050] |
| Proposed | Medium | +0.225 [+0.163, +0.281] | +0.099 [+0.028, +0.173] | -0.023 [-0.084, +0.038] |
| Proposed | Severe | +0.263 [+0.203, +0.324] | +0.054 [-0.014, +0.120] | +0.015 [-0.042, +0.077] |
| Random training (reference) | Mild | +0.126 [+0.064, +0.185] | +0.028 [-0.032, +0.090] | -0.007 [-0.077, +0.064] |
| Random training (reference) | Medium | +0.185 [+0.117, +0.246] | +0.090 [+0.024, +0.155] | +0.035 [-0.032, +0.112] |
| Random training (reference) | Severe | +0.216 [+0.152, +0.277] | +0.096 [+0.032, +0.163] | +0.105 [+0.040, +0.171] |

## Within-modality differences, proposed − I (Spearman)

| Severity | Proposed − | Text | Audio | Visual |
|---|---|---|---|---|
| Mild | Zero | -0.036 [-0.111, +0.041] not significant | +0.158 [+0.008, +0.315] higher | +0.004 [-0.108, +0.122] not significant |
| Mild | Mean | -0.049 [-0.115, +0.020] not significant | -0.009 [-0.092, +0.074] not significant | -0.072 [-0.154, +0.004] not significant |
| Mild | Noise (medium) | -0.011 [-0.127, +0.106] not significant | +0.131 [-0.004, +0.255] not significant | +0.001 [-0.130, +0.131] not significant |
| Mild | Random training (reference) | -0.009 [-0.110, +0.089] not significant | +0.076 [-0.017, +0.168] not significant | -0.020 [-0.131, +0.079] not significant |
| Mild | Noise (mild) | +0.227 [+0.100, +0.363] higher | +0.137 [+0.005, +0.267] higher | -0.213 [-0.356, -0.071] lower |
| Mild | Noise (severe) | +0.084 [-0.041, +0.210] not significant | +0.186 [+0.050, +0.325] higher | -0.088 [-0.217, +0.036] not significant |
| Medium | Zero | -0.003 [-0.075, +0.064] not significant | +0.177 [+0.031, +0.330] higher | -0.084 [-0.199, +0.027] not significant |
| Medium | Mean | -0.023 [-0.087, +0.039] not significant | -0.048 [-0.132, +0.043] not significant | -0.065 [-0.140, +0.014] not significant |
| Medium | Noise (medium) | +0.175 [+0.050, +0.284] higher | +0.145 [-0.000, +0.277] not significant | -0.090 [-0.216, +0.030] not significant |
| Medium | Random training (reference) | +0.060 [-0.035, +0.152] not significant | +0.009 [-0.092, +0.109] not significant | -0.088 [-0.198, +0.012] not significant |
| Medium | Noise (mild) | +0.305 [+0.192, +0.423] higher | +0.211 [+0.079, +0.353] higher | -0.169 [-0.293, -0.032] lower |
| Medium | Noise (severe) | +0.146 [+0.018, +0.271] higher | +0.237 [+0.105, +0.379] higher | -0.065 [-0.196, +0.060] not significant |
| Severe | Zero | -0.049 [-0.116, +0.018] not significant | +0.053 [-0.094, +0.213] not significant | -0.007 [-0.121, +0.106] not significant |
| Severe | Mean | -0.071 [-0.138, -0.006] lower | -0.113 [-0.200, -0.026] lower | -0.081 [-0.160, -0.002] lower |
| Severe | Noise (medium) | +0.247 [+0.127, +0.363] higher | +0.136 [-0.006, +0.273] not significant | -0.074 [-0.195, +0.057] not significant |
| Severe | Random training (reference) | +0.059 [-0.034, +0.147] not significant | -0.062 [-0.161, +0.028] not significant | -0.133 [-0.238, -0.039] lower |
| Severe | Noise (mild) | +0.423 [+0.304, +0.547] higher | +0.117 [-0.024, +0.250] not significant | -0.112 [-0.245, +0.013] not significant |
| Severe | Noise (severe) | +0.184 [+0.056, +0.305] higher | +0.134 [-0.003, +0.280] not significant | +0.011 [-0.122, +0.134] not significant |

## All interventions, pooled Spearman (including noise mild and severe)

| Intervention | Mild | Medium | Severe |
|---|---|---|---|
| Zero | +0.065 [+0.015, +0.112] | +0.136 [+0.085, +0.188] | +0.151 [+0.099, +0.198] |
| Mean | +0.157 [+0.095, +0.217] | +0.227 [+0.166, +0.284] | +0.299 [+0.243, +0.360] |
| Noise (mild) | +0.024 [-0.042, +0.088] | +0.041 [-0.019, +0.094] | +0.015 [-0.043, +0.075] |
| Noise (medium) | +0.087 [+0.026, +0.150] | +0.092 [+0.037, +0.150] | +0.098 [+0.039, +0.159] |
| Noise (severe) | +0.077 [+0.020, +0.135] | +0.088 [+0.031, +0.147] | +0.113 [+0.057, +0.172] |
| Proposed | +0.112 [+0.050, +0.175] | +0.201 [+0.144, +0.261] | +0.235 [+0.178, +0.294] |
| Random training (reference) | +0.111 [+0.051, +0.166] | +0.182 [+0.128, +0.239] | +0.245 [+0.196, +0.302] |

## 5 frozen models (each with its own CMC and CS; mean ± std, ddof = 1)

| Intervention | Severity | Pooled ρ | Text ρ | Audio ρ | Visual ρ | Pooled τ_b |
|---|---|---|---|---|---|---|
| Zero | Mild | +0.075 ± 0.021 | +0.198 ± 0.046 | -0.025 ± 0.034 | -0.010 ± 0.021 | +0.050 ± 0.014 |
| Zero | Medium | +0.138 ± 0.017 | +0.289 ± 0.059 | +0.021 ± 0.046 | +0.048 ± 0.013 | +0.093 ± 0.011 |
| Zero | Severe | +0.145 ± 0.030 | +0.290 ± 0.106 | +0.060 ± 0.048 | +0.068 ± 0.037 | +0.098 ± 0.021 |
| Mean | Mild | +0.143 ± 0.012 | +0.231 ± 0.026 | +0.088 ± 0.027 | +0.011 ± 0.031 | +0.099 ± 0.008 |
| Mean | Medium | +0.214 ± 0.024 | +0.332 ± 0.040 | +0.166 ± 0.016 | +0.042 ± 0.027 | +0.149 ± 0.018 |
| Mean | Severe | +0.261 ± 0.036 | +0.373 ± 0.060 | +0.185 ± 0.040 | +0.123 ± 0.019 | +0.185 ± 0.028 |
| Noise (medium) | Mild | +0.063 ± 0.031 | +0.138 ± 0.040 | -0.014 ± 0.011 | -0.022 ± 0.050 | +0.043 ± 0.021 |
| Noise (medium) | Medium | +0.046 ± 0.044 | +0.080 ± 0.052 | -0.022 ± 0.019 | +0.013 ± 0.060 | +0.032 ± 0.031 |
| Noise (medium) | Severe | +0.051 ± 0.031 | +0.090 ± 0.025 | -0.082 ± 0.024 | +0.033 ± 0.055 | +0.035 ± 0.023 |
| Proposed | Mild | +0.119 ± 0.014 | +0.194 ± 0.024 | +0.096 ± 0.037 | -0.036 ± 0.039 | +0.083 ± 0.010 |
| Proposed | Medium | +0.197 ± 0.012 | +0.313 ± 0.026 | +0.114 ± 0.026 | -0.001 ± 0.040 | +0.137 ± 0.008 |
| Proposed | Severe | +0.218 ± 0.023 | +0.320 ± 0.047 | +0.092 ± 0.035 | +0.064 ± 0.033 | +0.152 ± 0.016 |
| Random training (reference) | Mild | +0.109 ± 0.026 | +0.200 ± 0.031 | +0.029 ± 0.022 | -0.039 ± 0.032 | +0.074 ± 0.018 |
| Random training (reference) | Medium | +0.174 ± 0.024 | +0.257 ± 0.031 | +0.122 ± 0.025 | +0.024 ± 0.055 | +0.121 ± 0.018 |
| Random training (reference) | Severe | +0.231 ± 0.018 | +0.315 ± 0.023 | +0.149 ± 0.023 | +0.102 ± 0.051 | +0.164 ± 0.014 |

Models whose own pooled ρ is highest for the proposed intervention (vs zero, mean, noise-medium), per severity: Mild 0 / 5; Medium 1 / 5; Severe 0 / 5 (descriptive).

## Checks

- Recomputed primary-model mean CMC vs P19 `cmc.json`: max |difference| 0.0e+00; mean CS vs P24 `degradation.json`: 0.0e+00 (asserted ≤ 1e-12).
- Both predictions files' SHA-256 equal their records; frozen checksums asserted (`load_record`).
- Bootstrap resamples with an undefined correlation, summed over every statistic: 0.

CIs reflect resampling test rows with the frozen models held fixed. The relationship is behavioral validation (an agreement diagnostic), not causal proof (SR4).

Figures: `figures/p25_cmc_vs_corruption/cmc_vs_corruption.png`, `figures/p25_cmc_vs_corruption/rank_scatter.png`
