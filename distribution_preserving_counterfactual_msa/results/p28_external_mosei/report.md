# P28 — External validation on CMU-MOSEI: report

The CH-SIMS core evaluation repeated on CMU-MOSEI with the frozen method (`analysis/EXTERNAL_MOSEI_SPEC.md`). 4,659 test rows, 1,871 validation rows, primary model seed 0, 1000 paired bootstrap resamples (derive_seed(0, 'bootstrap', 'P28')). Run `logs/p28_external_mosei/evaluate_20261108T043621Z_seed0`, commit `b7e22085bcf6`.

MOSEI-specific handling, all fixed before any MOSEI result (EXTERNAL_MOSEI_SPEC §0): labels divided by 3; the multimodal label M in place of the missing unimodal labels in the candidate rule; models trained on MOSEI with the frozen grid protocol; visual pooled over the released `vision_lengths` (which stop at the first failed-tracking frame in ~19% of rows).

## Gate G6

- **R1, the G1 rule on MOSEI:** NEEDS-JUDGEMENT (9 of 9 primary MMD² differences significantly lower, 0 significantly higher; secondary k-NN condition not met).
- **R2, the G4 rule on MOSEI:** PASS (Spearman version PASS, Kendall version PASS, descriptive).
- **G6: NEEDS-JUDGEMENT.**
- Reported, not part of G6: the G5 rule on MOSEI gives **FAIL**.

## Table 10 — External validation

| Method | CH-SIMS WCG (gating · attention) | CH-SIMS CMC–Corruption ρ | MOSEI WCG (gating · attention) | MOSEI CMC–Corruption ρ |
|---|---|---|---|---|
| Zero | 0.193 [0.183, 0.201] · 0.198 [0.190, 0.206] | +0.136 [+0.085, +0.188] | 0.217 [0.214, 0.220] · 0.236 [0.233, 0.240] | +0.346 [+0.331, +0.362] |
| Mean | 0.210 [0.201, 0.219] · 0.208 [0.200, 0.216] | +0.227 [+0.166, +0.284] | 0.216 [0.213, 0.219] · 0.226 [0.223, 0.229] | +0.321 [+0.304, +0.339] |
| Noise (medium) | 0.197 [0.187, 0.207] · 0.186 [0.177, 0.194] | +0.092 [+0.037, +0.150] | 0.194 [0.191, 0.197] · 0.194 [0.191, 0.197] | +0.101 [+0.083, +0.120] |
| Proposed | 0.231 [0.222, 0.240] · 0.225 [0.217, 0.234] | +0.201 [+0.144, +0.261] | 0.291 [0.288, 0.295] · 0.314 [0.310, 0.318] | +0.267 [+0.249, +0.286] |
| Random training (reference) | 0.220 [0.211, 0.230] · 0.219 [0.211, 0.228] | +0.182 [+0.128, +0.239] | 0.235 [0.231, 0.238] · 0.251 [0.247, 0.255] | +0.214 [+0.195, +0.231] |

WCG: mean over test rows of (1/3) Σ_m |w_m − C_m|, primary model, each model against its own normalized CMC. ρ: pooled Spearman between CMC and corruption sensitivity over the (row, modality) pairs at the medium severity.

## Baseline performance on MOSEI (5 seeds; test evaluated once, after selection on validation)

| Model | Selected (validation) | Test MAE (labels / 3) | Test MAE (native scale) | Pearson r | Acc-2 | F1 |
|---|---|---|---|---|---|---|
| concat | H 128, p 0.3, lr 0.0001 | 0.1957 ± 0.0006 | 0.5871 ± 0.0017 | 0.7193 ± 0.0022 | 0.7293 ± 0.0029 | 0.7247 ± 0.0032 |
| gating | H 64, p 0.3, lr 0.0001 | 0.1922 ± 0.0008 | 0.5765 ± 0.0025 | 0.7242 ± 0.0021 | 0.7259 ± 0.0023 | 0.7194 ± 0.0025 |
| attention | H 64, p 0.3, lr 0.0001 | 0.1901 ± 0.0006 | 0.5702 ± 0.0017 | 0.7306 ± 0.0015 | 0.7263 ± 0.0013 | 0.7199 ± 0.0013 |

Acc-2 uses the study's CH-SIMS convention ([−1, 0] vs (0, 1]), not the MOSEI-literature convention.

## Proposed candidates (frozen P14 rule with M as every modality's attribute)

| Modality | Split | Stage mix | Weak match | Median distance (random) | Distinct candidates (max reuse) | Probe α, validation r |
|---|---|---|---|---|---|---|
| text | valid | S2 0.09, S4 0.91 | 0.01 | 28.76 (38.63) | 839 (47) | 1000.0, 0.656 |
| text | test | S2 0.09, S4 0.91 | 0.01 | 28.78 (38.87) | 1510 (114) | 1000.0, 0.656 |
| audio | valid | S2 0.05, S4 0.95, S5 0.00 | 0.02 | 5.20 (10.58) | 708 (28) | 0.1, 0.202 |
| audio | test | S2 0.06, S4 0.94, S5 0.00 | 0.03 | 5.25 (10.64) | 1262 (58) | 0.1, 0.202 |
| visual | valid | S2 0.09, S4 0.91, S5 0.00 | 0.00 | 3.49 (7.46) | 847 (16) | 10000.0, 0.230 |
| visual | test | S2 0.10, S4 0.90, S5 0.00 | 0.01 | 3.54 (7.56) | 1468 (50) | 10000.0, 0.230 |

## Distribution shift (Table 4 structure; R1)

| Modality | Condition | MMD² [95% CI] | k-NN shift [95% CI] |
|---|---|---|---|
| text | Zero | 0.4468 [0.4448, 0.4492] | +2.204 [+2.091, +2.325] |
| text | Mean | 0.0508 [0.0502, 0.0516] | -8.197 [-8.309, -8.076] |
| text | Noise (mild) | 0.0021 [0.0021, 0.0022] | +3.385 [+3.364, +3.410] |
| text | Noise (medium) | 0.0305 [0.0304, 0.0308] | +11.684 [+11.638, +11.734] |
| text | Noise (severe) | 0.2461 [0.2453, 0.2474] | +34.370 [+34.290, +34.452] |
| text | Proposed | 0.0079 [0.0076, 0.0084] | -2.973 [-3.062, -2.877] |
| text | Random training (reference) | 0.0003 [0.0003, 0.0006] | -0.305 [-0.458, -0.144] |
| text | *validation vs test (natural)* | 0.0005 [0.0006, 0.0010] | +0.263 [+0.072, +0.460] |
| audio | Zero | 1.5220 [1.5159, 1.5282] | +11.314 [+11.253, +11.370] |
| audio | Mean | 0.0687 [0.0667, 0.0709] | -1.799 [-1.859, -1.743] |
| audio | Noise (mild) | 0.0035 [0.0035, 0.0036] | +1.510 [+1.497, +1.524] |
| audio | Noise (medium) | 0.0441 [0.0435, 0.0450] | +4.592 [+4.562, +4.620] |
| audio | Noise (severe) | 0.3015 [0.2983, 0.3055] | +12.038 [+11.990, +12.091] |
| audio | Proposed | 0.0033 [0.0031, 0.0037] | -1.675 [-1.729, -1.627] |
| audio | Random training (reference) | 0.0007 [0.0007, 0.0012] | -1.287 [-1.375, -1.207] |
| audio | *validation vs test (natural)* | 0.0021 [0.0018, 0.0032] | +0.060 [-0.045, +0.161] |
| visual | Zero | 0.4555 [0.4485, 0.4629] | -3.019 [-3.042, -2.994] |
| visual | Mean | 0.0670 [0.0652, 0.0692] | -0.851 [-0.875, -0.827] |
| visual | Noise (mild) | 0.0029 [0.0028, 0.0030] | +1.001 [+0.987, +1.015] |
| visual | Noise (medium) | 0.0384 [0.0377, 0.0393] | +2.986 [+2.959, +3.013] |
| visual | Noise (severe) | 0.2753 [0.2720, 0.2792] | +7.863 [+7.818, +7.910] |
| visual | Proposed | 0.0026 [0.0024, 0.0029] | -0.919 [-0.946, -0.891] |
| visual | Random training (reference) | 0.0008 [0.0007, 0.0013] | -0.855 [-0.891, -0.822] |
| visual | *validation vs test (natural)* | 0.0027 [0.0021, 0.0043] | +0.023 [-0.016, +0.066] |

| Modality | Proposed − | ΔMMD² [95% CI] | Δk-NN [95% CI] (in G1 secondary?) |
|---|---|---|---|
| text | Zero | -0.4389 [-0.4413, -0.4368] lower | -5.177 [-5.268, -5.097] lower (yes) |
| text | Mean | -0.0429 [-0.0437, -0.0422] lower | +5.224 [+5.133, +5.304] higher (no) |
| text | Noise (medium) | -0.0226 [-0.0230, -0.0222] lower | -14.657 [-14.737, -14.577] lower (yes) |
| audio | Zero | -1.5186 [-1.5248, -1.5124] lower | -12.989 [-13.014, -12.961] lower (yes) |
| audio | Mean | -0.0654 [-0.0675, -0.0634] lower | +0.124 [+0.099, +0.152] higher (no) |
| audio | Noise (medium) | -0.0408 [-0.0417, -0.0399] lower | -6.266 [-6.314, -6.224] lower (yes) |
| visual | Zero | -0.4529 [-0.4602, -0.4458] lower | +2.100 [+2.080, +2.122] higher (yes) |
| visual | Mean | -0.0645 [-0.0665, -0.0626] lower | -0.067 [-0.088, -0.045] lower (no) |
| visual | Noise (medium) | -0.0358 [-0.0368, -0.0350] lower | -3.905 [-3.933, -3.877] lower (yes) |

## Counterfactual contribution estimates (Table 7 structure)

| Condition | CMC text | CMC audio | CMC visual | C text | C audio | C visual |
|---|---|---|---|---|---|---|
| Zero | +0.092 [+0.086, +0.099] | +0.061 [+0.056, +0.065] | +0.004 [+0.002, +0.005] | 0.428 [0.422, 0.435] | 0.450 [0.443, 0.456] | 0.122 [0.119, 0.125] |
| Mean | +0.076 [+0.070, +0.082] | +0.001 [-0.001, +0.002] | +0.003 [+0.001, +0.004] | 0.601 [0.595, 0.608] | 0.202 [0.197, 0.207] | 0.197 [0.192, 0.202] |
| Noise (mild) | +0.013 [+0.011, +0.015] | +0.001 [+0.000, +0.002] | +0.000 [-0.000, +0.001] | 0.549 [0.542, 0.556] | 0.240 [0.235, 0.245] | 0.210 [0.205, 0.215] |
| Noise (medium) | +0.035 [+0.031, +0.039] | +0.002 [+0.001, +0.003] | +0.004 [+0.002, +0.005] | 0.531 [0.524, 0.538] | 0.245 [0.240, 0.250] | 0.224 [0.219, 0.228] |
| Noise (severe) | +0.120 [+0.114, +0.127] | +0.018 [+0.015, +0.021] | +0.014 [+0.012, +0.017] | 0.527 [0.520, 0.534] | 0.246 [0.241, 0.251] | 0.227 [0.222, 0.232] |
| Proposed | +0.201 [+0.193, +0.210] | +0.000 [-0.001, +0.001] | +0.001 [+0.000, +0.002] | 0.776 [0.771, 0.782] | 0.120 [0.117, 0.124] | 0.104 [0.100, 0.107] |
| Random training (reference) | +0.150 [+0.142, +0.157] | +0.004 [+0.002, +0.006] | +0.007 [+0.005, +0.009] | 0.607 [0.600, 0.614] | 0.199 [0.194, 0.205] | 0.194 [0.189, 0.199] |

Primary model, mean over test rows [95% CI]. 5-seed mean ± std in `external_mosei.json` (`cmc.*.cmc_seeds`).

| Condition | Prediction shift text | audio | visual |
|---|---|---|---|
| Zero | 0.2157 [0.2109, 0.2204] | 0.1845 [0.1820, 0.1868] | 0.0395 [0.0386, 0.0406] |
| Mean | 0.1959 [0.1909, 0.2010] | 0.0378 [0.0368, 0.0388] | 0.0368 [0.0358, 0.0378] |
| Noise (mild) | 0.0639 [0.0624, 0.0653] | 0.0209 [0.0204, 0.0213] | 0.0177 [0.0172, 0.0180] |
| Noise (medium) | 0.1217 [0.1190, 0.1245] | 0.0409 [0.0400, 0.0418] | 0.0362 [0.0354, 0.0370] |
| Noise (severe) | 0.2494 [0.2439, 0.2546] | 0.0827 [0.0808, 0.0844] | 0.0738 [0.0721, 0.0754] |
| Proposed | 0.3518 [0.3451, 0.3584] | 0.0276 [0.0269, 0.0283] | 0.0221 [0.0216, 0.0226] |
| Random training (reference) | 0.2842 [0.2779, 0.2913] | 0.0543 [0.0529, 0.0557] | 0.0539 [0.0523, 0.0553] |

## Attribution stability (Table 8 structure; R2)

| Condition | Pairwise agreement | Spearman | Kendall | Set ranking (mean C) |
|---|---|---|---|---|
| Zero | 0.729 [0.724, 0.734] | +0.502 [+0.492, +0.513] | +0.459 [+0.449, +0.469] | A > T > V |
| Mean | 0.765 [0.760, 0.770] | +0.573 [+0.563, +0.584] | +0.530 [+0.521, +0.540] | T > A > V |
| Noise (mild) | 0.701 [0.696, 0.705] | +0.441 [+0.431, +0.451] | +0.402 [+0.393, +0.411] | T > A > V |
| Noise (medium) | 0.691 [0.686, 0.696] | +0.420 [+0.410, +0.431] | +0.382 [+0.373, +0.392] | T > A > V |
| Noise (severe) | 0.683 [0.678, 0.688] | +0.404 [+0.394, +0.415] | +0.367 [+0.357, +0.377] | T > A > V |
| Proposed | 0.833 [0.829, 0.837] | +0.716 [+0.708, +0.724] | +0.666 [+0.658, +0.674] | T > A > V |
| Random training (reference) | 0.771 [0.766, 0.776] | +0.588 [+0.577, +0.598] | +0.542 [+0.532, +0.552] | T > A > V |

| Proposed − | Pairwise agreement | Spearman | Kendall |
|---|---|---|---|
| Zero | +0.104 [+0.098, +0.110] higher | +0.214 [+0.202, +0.227] higher | +0.207 [+0.195, +0.220] higher |
| Mean | +0.068 [+0.062, +0.074] higher | +0.143 [+0.131, +0.155] higher | +0.136 [+0.124, +0.148] higher |
| Noise (medium) | +0.142 [+0.135, +0.148] higher | +0.296 [+0.283, +0.308] higher | +0.284 [+0.271, +0.296] higher |
| Random training (reference) | +0.062 [+0.056, +0.068] higher | +0.129 [+0.116, +0.142] higher | +0.124 [+0.112, +0.136] higher |

## Weight–Contribution Gap (Supplementary S3 structure)

| Model | Condition | WCG ↓ | Equal-weight WCG | Spearman | Kendall | Pairwise agreement |
|---|---|---|---|---|---|---|
| gating | Zero | 0.217 [0.214, 0.220] | 0.229 [0.226, 0.232] | +0.110 [+0.088, +0.130] | +0.095 [+0.076, +0.114] | 0.548 [0.538, 0.557] |
| gating | Mean | 0.216 [0.213, 0.219] | 0.247 [0.244, 0.250] | +0.206 [+0.185, +0.225] | +0.182 [+0.162, +0.201] | 0.591 [0.581, 0.600] |
| gating | Noise (medium) | 0.194 [0.191, 0.197] | 0.214 [0.212, 0.217] | +0.243 [+0.223, +0.262] | +0.218 [+0.200, +0.236] | 0.609 [0.600, 0.618] |
| gating | Proposed | 0.291 [0.288, 0.295] | 0.312 [0.309, 0.315] | +0.115 [+0.093, +0.135] | +0.109 [+0.089, +0.127] | 0.554 [0.544, 0.563] |
| gating | Random training (reference) | 0.235 [0.231, 0.238] | 0.254 [0.251, 0.257] | +0.154 [+0.133, +0.176] | +0.142 [+0.122, +0.162] | 0.571 [0.561, 0.581] |
| attention | Zero | 0.236 [0.233, 0.240] | 0.240 [0.237, 0.243] | +0.002 [-0.020, +0.025] | -0.000 [-0.020, +0.020] | 0.500 [0.490, 0.510] |
| attention | Mean | 0.226 [0.223, 0.229] | 0.247 [0.244, 0.250] | +0.129 [+0.107, +0.149] | +0.113 [+0.094, +0.132] | 0.557 [0.547, 0.566] |
| attention | Noise (medium) | 0.194 [0.191, 0.197] | 0.209 [0.207, 0.212] | +0.197 [+0.176, +0.217] | +0.180 [+0.161, +0.198] | 0.590 [0.580, 0.599] |
| attention | Proposed | 0.314 [0.310, 0.318] | 0.319 [0.316, 0.321] | +0.005 [-0.017, +0.025] | +0.014 [-0.006, +0.034] | 0.507 [0.497, 0.517] |
| attention | Random training (reference) | 0.251 [0.247, 0.255] | 0.256 [0.253, 0.259] | +0.039 [+0.016, +0.059] | +0.037 [+0.017, +0.056] | 0.519 [0.509, 0.528] |

## Controlled corruption (temporal occlusion; primary model)

| Split | Modality | CS mild | CS medium | CS severe |
|---|---|---|---|---|
| test | text | +0.0198 [+0.0165, +0.0234] | +0.0378 [+0.0333, +0.0424] | +0.0632 [+0.0576, +0.0685] |
| test | audio | +0.0004 [-0.0000, +0.0007] | +0.0013 [+0.0007, +0.0018] | +0.0037 [+0.0028, +0.0048] |
| test | visual | +0.0000 [-0.0002, +0.0002] | +0.0003 [-0.0001, +0.0007] | +0.0006 [+0.0000, +0.0013] |
| valid | text | +0.0144 [+0.0096, +0.0187] | +0.0311 [+0.0242, +0.0376] | +0.0567 [+0.0486, +0.0643] |
| valid | audio | +0.0000 [-0.0004, +0.0005] | +0.0004 [-0.0006, +0.0012] | +0.0015 [-0.0002, +0.0031] |
| valid | visual | +0.0003 [+0.0000, +0.0006] | +0.0004 [-0.0001, +0.0009] | +0.0006 [-0.0003, +0.0015] |

| Modality (test) | Prediction shift mild | medium | severe |
|---|---|---|---|
| text | 0.0917 [0.0891, 0.0946] | 0.1365 [0.1328, 0.1402] | 0.1766 [0.1723, 0.1811] |
| audio | 0.0078 [0.0075, 0.0080] | 0.0143 [0.0139, 0.0147] | 0.0270 [0.0262, 0.0278] |
| visual | 0.0046 [0.0044, 0.0047] | 0.0086 [0.0083, 0.0089] | 0.0139 [0.0134, 0.0144] |

Checks: C1 re-encoded text max |difference| 4.52e-05 (tolerance 0.0001); C2 re-pooled audio/visual exact: True; C4 nested blocks: True.

## CMC against corruption sensitivity (Table 9 structure; the G5 rule, reported)

| Condition | ρ mild | ρ medium | ρ severe |
|---|---|---|---|
| Zero | +0.246 [+0.229, +0.262] | +0.346 [+0.331, +0.362] | +0.472 [+0.457, +0.487] |
| Mean | +0.235 [+0.218, +0.253] | +0.321 [+0.304, +0.339] | +0.415 [+0.400, +0.431] |
| Noise (medium) | +0.086 [+0.068, +0.106] | +0.101 [+0.083, +0.120] | +0.097 [+0.078, +0.116] |
| Proposed | +0.185 [+0.166, +0.205] | +0.267 [+0.249, +0.286] | +0.333 [+0.315, +0.350] |
| Random training (reference) | +0.159 [+0.140, +0.179] | +0.214 [+0.195, +0.231] | +0.267 [+0.249, +0.285] |
| Noise (mild) | +0.048 [+0.030, +0.066] | +0.056 [+0.037, +0.076] | +0.063 [+0.044, +0.083] |
| Noise (severe) | +0.084 [+0.065, +0.102] | +0.119 [+0.099, +0.136] | +0.132 [+0.113, +0.151] |

| Severity | Proposed − Zero | Proposed − Mean | Proposed − Noise (medium) | Proposed − Random |
|---|---|---|---|---|
| mild | -0.060 [-0.081, -0.041] lower | -0.050 [-0.067, -0.032] lower | +0.099 [+0.074, +0.126] higher | +0.026 [+0.005, +0.047] higher |
| medium | -0.079 [-0.098, -0.061] lower | -0.054 [-0.071, -0.037] lower | +0.166 [+0.141, +0.191] higher | +0.053 [+0.033, +0.073] higher |
| severe | -0.138 [-0.156, -0.122] lower | -0.082 [-0.099, -0.066] lower | +0.237 [+0.213, +0.260] higher | +0.066 [+0.047, +0.086] higher |

## Files

- `external_mosei.json` (every estimate and CI), `external_mosei_table.csv` (long format), `shift.json`, `candidates.csv` / `candidates.json`, `selection_probes.json`, `predictions_interventions.csv.gz`, `predictions_corruption.csv.gz`, `corruption_blocks.csv`, `models/<family>/` (records, checkpoints, ids-and-predictions files), `audit.json`, `clip_manifest.csv`, `clip_durations.json`, `features.json`
- Figure: `figures/p28_external_mosei/chsims_vs_mosei.png`

Wording (SR4): counterfactual contribution estimates and agreement diagnostics, not causal effects.
