# P26 — Build the integrated intervention-quality table: report, all-RQ version (RQ1–RQ4)

Pre-registered layout and rule: `analysis/INTEGRATED_TABLE_SPEC.md`. Every value is copied from the owning prompt's machine-readable output (sources below, with SHA-256). Nothing is recomputed. Run `logs/p26_integrated_quality_table/integrated_20261104T080501Z_seed0`, commit `057fc0d377a8`.

All-RQ version (supervisor decision 4): every dimension, including RQ2's target change, non-target drift and cross-modal leakage (P17, P18). P15's inspection was closed as unsound (decision 1) and is reported with RQ2.

## Integrated intervention-quality table (Supplementary S4)

| Dimension (statistic; gate) | Scope | Zero | Mean | Noise (medium) | **Proposed** | *Random (reference)* |
|---|---|---|---|---|---|---|
| **Distribution shift ↓** (MMD²; G1 PASS) | Text | 0.4836 [0.4793, 0.4896] ✓ | 0.0530 [0.0516, 0.0565] ✓ | 0.0294 [0.0297, 0.0309] ✓ | 0.0089 [0.0085, 0.0125] | 0.0005 [0.0015, 0.0031] |
|  | Audio | 1.4531 [1.4366, 1.4709] ✓ | 0.0615 [0.0578, 0.0671] ✓ | 0.0339 [0.0324, 0.0372] ✓ | 0.0115 [0.0099, 0.0158] | −0.0006 [0.0000, 0.0031] |
|  | Visual | 1.5703 [1.5490, 1.5916] ✓ | 0.0935 [0.0848, 0.1046] ✓ | 0.0852 [0.0831, 0.0901] ✓ | 0.0021 [0.0014, 0.0065] | −0.0004 [−0.0001, 0.0048] |
| **Target semantic change ↑** (label-based; G2 PASS) | Text | — | — | — | 1.100 [1.053, 1.147] | 0.698 [0.653, 0.744] ✓ |
|  | Audio | — | — | — | 0.820 [0.770, 0.866] | 0.747 [0.699, 0.795] ✓ |
|  | Visual | — | — | — | 1.149 [1.097, 1.202] | 0.832 [0.776, 0.890] ✓ |
| **Target change, probe-based ↑** (own probe; descriptive) | Text | 0.402 [0.379, 0.426] | 0.374 [0.350, 0.400] | 0.161 [0.149, 0.172] | 0.671 [0.636, 0.705] | 0.524 [0.487, 0.561] |
|  | Audio | 0.182 [0.176, 0.188] | 0.055 [0.051, 0.059] | 0.063 [0.058, 0.067] | 0.059 [0.054, 0.064] | 0.077 [0.071, 0.082] |
|  | Visual | 0.459 [0.424, 0.493] | 0.334 [0.309, 0.360] | 0.373 [0.347, 0.398] | 0.580 [0.541, 0.621] | 0.486 [0.454, 0.520] |
| **Non-target semantic drift ↓** (label-based; G2 PASS) | Text → audio | — | — | — | 0.558 [0.524, 0.594] | 0.709 [0.664, 0.758] ✓ |
|  | Text → visual | — | — | — | 0.490 [0.455, 0.526] | 0.783 [0.727, 0.842] ✓ |
|  | Audio → text | — | — | — | 0.402 [0.369, 0.434] | 0.738 [0.689, 0.786] ✓ |
|  | Audio → visual | — | — | — | 0.553 [0.515, 0.594] | 0.811 [0.754, 0.870] ✓ |
|  | Visual → text | — | — | — | 0.378 [0.347, 0.409] | 0.702 [0.656, 0.749] ✓ |
|  | Visual → audio | — | — | — | 0.571 [0.536, 0.606] | 0.732 [0.683, 0.780] ✓ |
| **Cross-modal leakage ↓** (cross-modal probe; G3 FAIL) | Text → audio | 0.335 [0.314, 0.358] ✗ | 0.299 [0.278, 0.322] ✗ | 0.165 [0.153, 0.176] ✗ | 0.434 [0.409, 0.461] | 0.441 [0.410, 0.471] ≈ |
|  | Text → visual | 0.218 [0.205, 0.232] ✗ | 0.198 [0.185, 0.212] ✗ | 0.063 [0.059, 0.067] ✗ | 0.265 [0.248, 0.283] | 0.294 [0.275, 0.313] ✓ |
|  | Audio → text | 0.020 [0.019, 0.021] ✓ | 0.017 [0.016, 0.018] ≈ | 0.013 [0.012, 0.013] ✗ | 0.016 [0.015, 0.017] | 0.023 [0.021, 0.024] ✓ |
|  | Audio → visual | 0.927 [0.911, 0.943] ✓ | 0.135 [0.125, 0.146] ≈ | 0.201 [0.187, 0.216] ✓ | 0.144 [0.132, 0.155] | 0.192 [0.178, 0.206] ✓ |
|  | Visual → text | 0.124 [0.116, 0.133] ✗ | 0.118 [0.110, 0.127] ✗ | 0.095 [0.089, 0.102] ✗ | 0.193 [0.180, 0.207] | 0.174 [0.162, 0.185] ✗ |
|  | Visual → audio | 0.421 [0.398, 0.442] ✓ | 0.187 [0.173, 0.201] ✗ | 0.135 [0.125, 0.144] ✗ | 0.305 [0.283, 0.328] | 0.266 [0.246, 0.286] ✗ |
| **Attribution stability, per modality ↑** (ρ of CMC_m across seeds; descriptive) | Text | 0.882 [0.863, 0.897] | 0.880 [0.859, 0.896] | 0.651 [0.603, 0.692] | 0.886 [0.866, 0.903] | 0.871 [0.848, 0.889] |
|  | Audio | 0.864 [0.846, 0.878] | 0.736 [0.696, 0.771] | 0.690 [0.647, 0.728] | 0.717 [0.678, 0.753] | 0.753 [0.712, 0.787] |
|  | Visual | 0.010 [−0.014, 0.036] | 0.726 [0.685, 0.763] | 0.649 [0.608, 0.684] | 0.805 [0.774, 0.833] | 0.708 [0.664, 0.746] |
| **Attribution stability, modality ranking ↑** (ranking agreement PA; G4 PASS) | All three modalities | 0.630 [0.616, 0.642] ✓ | 0.776 [0.760, 0.791] ✓ | 0.704 [0.687, 0.721] ✓ | 0.813 [0.798, 0.828] | 0.771 [0.757, 0.787] ✓ |
| **Behavioral correlation, pooled ↑** (Spearman ρ, pooled; G5 FAIL) | Pooled · mild (25% occluded) | +0.065 [+0.015, +0.112] ≈ | +0.157 [+0.095, +0.217] ≈ | +0.087 [+0.026, +0.150] ≈ | +0.112 [+0.050, +0.175] | +0.111 [+0.051, +0.166] ≈ |
|  | Pooled · medium (50% occluded) | +0.136 [+0.085, +0.188] ✓ | +0.227 [+0.166, +0.284] ≈ | +0.092 [+0.037, +0.150] ✓ | +0.201 [+0.144, +0.261] | +0.182 [+0.128, +0.239] ≈ |
|  | Pooled · severe (75% occluded) | +0.151 [+0.099, +0.198] ✓ | +0.299 [+0.243, +0.360] ✗ | +0.098 [+0.039, +0.159] ✓ | +0.235 [+0.178, +0.294] | +0.245 [+0.196, +0.302] ≈ |
| **Behavioral correlation, per modality ↑** (Spearman ρ_m; G5 secondary) | Text · mild | +0.214 [+0.128, +0.302] ≈ | +0.227 [+0.139, +0.311] ≈ | +0.189 [+0.101, +0.277] ≈ | +0.178 [+0.083, +0.263] | +0.187 [+0.098, +0.274] ≈ |
|  | Text · medium | +0.333 [+0.252, +0.409] ≈ | +0.353 [+0.272, +0.428] ≈ | +0.155 [+0.063, +0.247] ✓ | +0.330 [+0.240, +0.409] | +0.269 [+0.171, +0.353] ≈ |
|  | Text · severe | +0.429 [+0.343, +0.507] ≈ | +0.450 [+0.368, +0.523] ✗ | +0.133 [+0.035, +0.224] ✓ | +0.380 [+0.293, +0.463] | +0.321 [+0.229, +0.405] ≈ |
|  | Audio · mild | −0.037 [−0.135, +0.051] ✓ | +0.130 [+0.040, +0.222] ≈ | −0.011 [−0.103, +0.087] ≈ | +0.120 [+0.024, +0.213] | +0.044 [−0.043, +0.139] ≈ |
|  | Audio · medium | −0.033 [−0.127, +0.049] ✓ | +0.192 [+0.091, +0.288] ≈ | −0.001 [−0.094, +0.104] ≈ | +0.144 [+0.043, +0.246] | +0.135 [+0.039, +0.228] ≈ |
|  | Audio · severe | +0.028 [−0.070, +0.114] ≈ | +0.194 [+0.094, +0.289] ✗ | −0.055 [−0.149, +0.044] ≈ | +0.081 [−0.018, +0.173] | +0.142 [+0.053, +0.239] ≈ |
|  | Visual · mild | −0.033 [−0.134, +0.065] ≈ | +0.043 [−0.050, +0.141] ≈ | −0.030 [−0.123, +0.063] ≈ | −0.029 [−0.127, +0.072] | −0.009 [−0.109, +0.094] ≈ |
|  | Visual · medium | +0.048 [−0.052, +0.144] ≈ | +0.029 [−0.064, +0.123] ≈ | +0.054 [−0.034, +0.151] ≈ | −0.036 [−0.125, +0.055] | +0.052 [−0.047, +0.164] ≈ |
|  | Visual · severe | +0.030 [−0.066, +0.117] ≈ | +0.103 [+0.012, +0.193] ✗ | +0.096 [+0.008, +0.189] ≈ | +0.022 [−0.062, +0.114] | +0.156 [+0.058, +0.252] ✗ |

Cells: estimate [95% CI], copied from the owning prompt (primary frozen model, 457 CH-SIMS test rows, that prompt's 1,000 bootstrap resamples). Markers on a comparator cell copy the owning prompt's paired difference proposed − that intervention: **✓** the proposed intervention is significantly better in the row's direction (↓ lower is better, ↑ higher is better), **✗** significantly worse, **≈** the 95% CI contains 0; no marker = the owning prompt computed no such paired difference. **—** = undefined. Noise = medium severity. Each row is its own statistic in its own units; no composite score is formed.

## Gate outcomes (copied, not re-judged)

- **G1** (P16): PASS
- **G2** (P17): PASS, recorded, not blocking (decision 3)
- **G3** (P18): FAIL, recorded, not blocking (decision 3)
- **G4** (P20): PASS
- **G5** (P25): FAIL, recorded; H4 not supported (decision 7)

## Definitions (one statistic per dimension, spec section 1)

- **Distribution shift ↓** (P16, G1 primary): MMD²_u, RBF kernel, training-normalized z-space (SHIFT_METRICS.md).
- **Target semantic change ↑** (P17, G2 (a)): mean |l_m(c) − l_m(x)|, CH-SIMS unimodal label of the target modality.
- **Target change, probe-based ↑** (P18, descriptive): mean |p_m→m(z_m(y)) − p_m→m(z_m(x))|, own-modality probe (P14's selection probe; partly circular for the proposed intervention).
- **Non-target semantic drift ↓** (P17, G2 (b)): mean |l_k(c) − l_k(x)|, k ≠ m, CH-SIMS unimodal labels.
- **Cross-modal leakage ↓** (P18, G3): mean |p_m→k(z_m(y)) − p_m→k(z_m(x))|, k ≠ m, frozen cross-modal ridge probes.
- **Attribution stability, per modality ↑** (P20, descriptive): Spearman ρ of the per-row CMC_m between two frozen seed models, mean over the 10 seed pairs (STABILITY_SPEC §7).
- **Attribution stability, modality ranking ↑** (P20, G4 primary): pairwise ranking agreement PA of the per-row modality ranking across the 10 seed-model pairs; chance 0.5 (STABILITY_SPEC §4).
- **Behavioral correlation, pooled ↑** (P25, G5 primary): Spearman ρ(CMC, corruption sensitivity) over the 1,371 pooled (test row, modality) pairs.
- **Behavioral correlation, per modality ↑** (P25, G5 secondary): Spearman ρ_m(CMC, corruption sensitivity) over the 457 rows of one modality; G5's guard (c) uses it at the medium severity.
- **Undefined cells.** Label-based target change and drift need a natural sample with a CH-SIMS annotation. Zero, mean and noise substitute none, so those cells are "—" (P17). The probe-based row is the only target-change measure defined for them. It is descriptive, and for the proposed intervention it is partly circular (P14 selected with the same probe).
- **Conventional leakage** is descriptive (P18). A low value can mean removed information, e.g. mean replacement sets every probe to its intercept.

## Secondary statistics (machine-readable file and this report only)

| Dimension (statistic; gate) | Scope | Zero | Mean | Noise (medium) | **Proposed** | *Random (reference)* |
|---|---|---|---|---|---|---|
| **k-NN distance shift ↓** (k-NN shift; G1 secondary) | Text | +5.64 [+5.31, +5.95] | −10.33 [−10.66, −10.02] | +10.76 [+10.66, +10.86] | −1.73 [−2.04, −1.39] | −0.14 [−0.56, +0.30] |
|  | Audio | +9.28 [+9.19, +9.35] | −1.32 [−1.40, −1.24] | +2.39 [+2.32, +2.46] | −0.24 [−0.32, −0.16] | −0.01 [−0.13, +0.10] |
|  | Visual | +114.66 [+114.37, +114.95] | −3.11 [−3.40, −2.83] | +17.32 [+17.14, +17.49] | −0.59 [−0.95, −0.26] | +0.14 [−0.27, +0.58] |
| **Target-label sign-flip rate ↑** (flip rate; descriptive) | Text | — | — | — | 0.915 [0.888, 0.941] | 0.632 [0.586, 0.678] |
|  | Audio | — | — | — | 0.678 [0.635, 0.720] | 0.624 [0.580, 0.670] |
|  | Visual | — | — | — | 0.814 [0.779, 0.847] | 0.608 [0.560, 0.650] |
| **Attribution stability, per modality ↑** (τ_b of CMC_m across seeds; descriptive) | Text | 0.704 [0.682, 0.724] | 0.700 [0.678, 0.722] | 0.481 [0.442, 0.517] | 0.713 [0.691, 0.734] | 0.691 [0.666, 0.714] |
|  | Audio | 0.678 [0.660, 0.697] | 0.572 [0.540, 0.604] | 0.525 [0.490, 0.561] | 0.556 [0.523, 0.589] | 0.588 [0.552, 0.619] |
|  | Visual | 0.042 [0.022, 0.062] | 0.549 [0.514, 0.584] | 0.476 [0.443, 0.506] | 0.626 [0.596, 0.657] | 0.533 [0.494, 0.569] |
| **Attribution stability, modality ranking ↑** (Spearman ρ; descriptive) | All three modalities | 0.352 [0.320, 0.382] | 0.606 [0.572, 0.639] | 0.473 [0.440, 0.509] | 0.683 [0.653, 0.713] | 0.608 [0.579, 0.639] |
| **Attribution stability, modality ranking ↑** (Kendall τ_b; descriptive) | All three modalities | 0.334 [0.304, 0.361] | 0.565 [0.532, 0.596] | 0.431 [0.400, 0.466] | 0.641 [0.612, 0.670] | 0.563 [0.535, 0.594] |
| **Behavioral correlation, pooled ↑** (Kendall τ_b, pooled; descriptive) | Pooled · mild (25% occluded) | +0.043 [+0.010, +0.075] | +0.110 [+0.066, +0.153] | +0.058 [+0.015, +0.105] | +0.078 [+0.032, +0.124] | +0.075 [+0.034, +0.115] |
|  | Pooled · medium (50% occluded) | +0.092 [+0.057, +0.127] | +0.159 [+0.115, +0.199] | +0.063 [+0.025, +0.104] | +0.141 [+0.101, +0.185] | +0.128 [+0.088, +0.169] |
|  | Pooled · severe (75% occluded) | +0.102 [+0.067, +0.135] | +0.212 [+0.171, +0.257] | +0.069 [+0.028, +0.113] | +0.163 [+0.121, +0.207] | +0.173 [+0.137, +0.214] |
| **Behavioral correlation, per modality ↑** (Kendall τ_b; descriptive) | Text · mild | +0.143 [+0.087, +0.204] | +0.152 [+0.093, +0.209] | +0.126 [+0.066, +0.186] | +0.122 [+0.057, +0.181] | +0.126 [+0.064, +0.185] |
|  | Text · medium | +0.225 [+0.168, +0.280] | +0.236 [+0.181, +0.288] | +0.106 [+0.044, +0.170] | +0.225 [+0.163, +0.281] | +0.185 [+0.117, +0.246] |
|  | Text · severe | +0.298 [+0.237, +0.355] | +0.314 [+0.255, +0.370] | +0.090 [+0.022, +0.152] | +0.263 [+0.203, +0.324] | +0.216 [+0.152, +0.277] |
|  | Audio · mild | −0.024 [−0.090, +0.036] | +0.089 [+0.028, +0.154] | −0.009 [−0.073, +0.058] | +0.078 [+0.012, +0.143] | +0.028 [−0.032, +0.090] |
|  | Audio · medium | −0.021 [−0.084, +0.035] | +0.131 [+0.061, +0.199] | −0.004 [−0.068, +0.066] | +0.099 [+0.028, +0.173] | +0.090 [+0.024, +0.155] |
|  | Audio · severe | +0.020 [−0.046, +0.080] | +0.131 [+0.063, +0.199] | −0.035 [−0.101, +0.033] | +0.054 [−0.014, +0.120] | +0.096 [+0.032, +0.163] |
|  | Visual · mild | −0.022 [−0.092, +0.047] | +0.029 [−0.034, +0.095] | −0.021 [−0.085, +0.044] | −0.019 [−0.087, +0.050] | −0.007 [−0.077, +0.064] |
|  | Visual · medium | +0.033 [−0.036, +0.101] | +0.020 [−0.041, +0.082] | +0.037 [−0.026, +0.104] | −0.023 [−0.084, +0.038] | +0.035 [−0.032, +0.112] |
|  | Visual · severe | +0.019 [−0.046, +0.080] | +0.070 [+0.010, +0.129] | +0.067 [+0.005, +0.132] | +0.015 [−0.042, +0.077] | +0.105 [+0.040, +0.171] |

Paired differences of these rows are in `integrated_table.csv` (`versus_*` columns), without markers.

## Noise at every severity (table rows where the owning prompt computed them)

| Dimension (statistic; gate) | Scope | Noise (mild) | Noise (medium) | Noise (severe) |
|---|---|---|---|---|
| **Distribution shift ↓** (MMD²; G1 PASS) | Text | 0.0006 [0.0008, 0.0010] | 0.0294 [0.0297, 0.0309] | 0.2453 [0.2437, 0.2514] |
|  | Audio | 0.0011 [0.0010, 0.0017] | 0.0339 [0.0324, 0.0372] | 0.2596 [0.2517, 0.2720] |
|  | Visual | 0.0060 [0.0061, 0.0069] | 0.0852 [0.0831, 0.0901] | 0.4219 [0.4080, 0.4402] |
| **Target change, probe-based ↑** (own probe; descriptive) | Text | 0.086 [0.081, 0.092] | 0.161 [0.149, 0.172] | 0.336 [0.313, 0.359] |
|  | Audio | 0.035 [0.033, 0.038] | 0.063 [0.058, 0.067] | 0.140 [0.131, 0.150] |
|  | Visual | 0.184 [0.171, 0.196] | 0.373 [0.347, 0.398] | 0.677 [0.627, 0.727] |
| **Cross-modal leakage ↓** (cross-modal probe; G3 FAIL) | Text → audio | 0.082 [0.077, 0.088] | 0.165 [0.153, 0.176] | 0.316 [0.293, 0.338] |
|  | Text → visual | 0.029 [0.027, 0.031] | 0.063 [0.059, 0.067] | 0.123 [0.115, 0.131] |
|  | Audio → text | 0.007 [0.007, 0.008] | 0.013 [0.012, 0.013] | 0.026 [0.025, 0.028] |
|  | Audio → visual | 0.110 [0.103, 0.117] | 0.201 [0.187, 0.216] | 0.442 [0.413, 0.471] |
|  | Visual → text | 0.049 [0.046, 0.053] | 0.095 [0.089, 0.102] | 0.191 [0.178, 0.205] |
|  | Visual → audio | 0.069 [0.064, 0.074] | 0.135 [0.125, 0.144] | 0.267 [0.249, 0.286] |
| **Attribution stability, per modality ↑** (ρ of CMC_m across seeds; descriptive) | Text | 0.669 [0.624, 0.708] | 0.651 [0.603, 0.692] | 0.701 [0.653, 0.739] |
|  | Audio | 0.712 [0.669, 0.750] | 0.690 [0.647, 0.728] | 0.710 [0.664, 0.749] |
|  | Visual | 0.639 [0.591, 0.679] | 0.649 [0.608, 0.684] | 0.675 [0.630, 0.711] |
| **Attribution stability, modality ranking ↑** (ranking agreement PA; G4 PASS) | All three modalities | 0.716 [0.698, 0.732] | 0.704 [0.687, 0.721] | 0.689 [0.672, 0.706] |
| **Behavioral correlation, pooled ↑** (Spearman ρ, pooled; G5 FAIL) | Pooled · mild (25% occluded) | +0.024 [−0.042, +0.088] | +0.087 [+0.026, +0.150] | +0.077 [+0.020, +0.135] |
|  | Pooled · medium (50% occluded) | +0.041 [−0.019, +0.094] | +0.092 [+0.037, +0.150] | +0.088 [+0.031, +0.147] |
|  | Pooled · severe (75% occluded) | +0.015 [−0.043, +0.075] | +0.098 [+0.039, +0.159] | +0.113 [+0.057, +0.172] |
| **Behavioral correlation, per modality ↑** (Spearman ρ_m; G5 secondary) | Text · mild | −0.049 [−0.147, +0.041] | +0.189 [+0.101, +0.277] | +0.094 [+0.001, +0.179] |
|  | Text · medium | +0.025 [−0.070, +0.111] | +0.155 [+0.063, +0.247] | +0.183 [+0.085, +0.269] |
|  | Text · severe | −0.043 [−0.131, +0.046] | +0.133 [+0.035, +0.224] | +0.195 [+0.101, +0.285] |
|  | Audio · mild | −0.016 [−0.109, +0.072] | −0.011 [−0.103, +0.087] | −0.065 [−0.157, +0.024] |
|  | Audio · medium | −0.067 [−0.170, +0.033] | −0.001 [−0.094, +0.104] | −0.093 [−0.190, −0.003] |
|  | Audio · severe | −0.036 [−0.136, +0.061] | −0.055 [−0.149, +0.044] | −0.053 [−0.152, +0.045] |
|  | Visual · mild | +0.184 [+0.086, +0.272] | −0.030 [−0.123, +0.063] | +0.059 [−0.031, +0.152] |
|  | Visual · medium | +0.133 [+0.037, +0.229] | +0.054 [−0.034, +0.151] | +0.029 [−0.063, +0.131] |
|  | Visual · severe | +0.134 [+0.032, +0.237] | +0.096 [+0.008, +0.189] | +0.011 [−0.080, +0.108] |

## Sources

| Prompt | Gate | Run | Commit | File | SHA-256 |
|---|---|---|---|---|---|
| P16 | G1 PASS | `shift_20261102T073702Z_seed0` | `f93418ae` | `results/p16_compare_distribution_shift/shift.json` | `3fdfe66bb3349150…` |
| P16 | G1 PASS | `shift_20261102T073702Z_seed0` | `f93418ae` | `results/p16_compare_distribution_shift/shift_table.csv` | `c9f9e6ca88bb5368…` |
| P16 | G1 PASS | `shift_20261102T073702Z_seed0` | `f93418ae` | `results/p16_compare_distribution_shift/paired_differences.csv` | `93ce5965f4340154…` |
| P17 | G2 PASS | `semantic_20261103T164056Z_seed0` | `b685b750` | `results/p17_semantic_minimality/semantic.json` | `45e8013820b0752d…` |
| P17 | G2 PASS | `semantic_20261103T164056Z_seed0` | `b685b750` | `results/p17_semantic_minimality/semantic_table.csv` | `8391000286c3f6a9…` |
| P17 | G2 PASS | `semantic_20261103T164056Z_seed0` | `b685b750` | `results/p17_semantic_minimality/g2_conditions.csv` | `2450484f283bed02…` |
| P18 | G3 FAIL | `leakage_20261103T174205Z_seed0` | `b3037718` | `results/p18_cross_modal_leakage/leakage.json` | `6152fa29a4298264…` |
| P18 | G3 FAIL | `leakage_20261103T174205Z_seed0` | `b3037718` | `results/p18_cross_modal_leakage/leakage_table.csv` | `fd30506bf4838e40…` |
| P18 | G3 FAIL | `leakage_20261103T174205Z_seed0` | `b3037718` | `results/p18_cross_modal_leakage/paired_differences.csv` | `8b2e0a5800d42f5b…` |
| P20 | G4 PASS | `stability_20261103T183740Z_seed0` | `32d75120` | `results/p20_attribution_stability/stability.json` | `4d3c4ad69caa1ce0…` |
| P20 | G4 PASS | `stability_20261103T183740Z_seed0` | `32d75120` | `results/p20_attribution_stability/stability_table.csv` | `dc36e12a71a978ec…` |
| P20 | G4 PASS | `stability_20261103T183740Z_seed0` | `32d75120` | `results/p20_attribution_stability/sample_reproducibility.csv` | `22bec077db9fca5a…` |
| P25 | G5 FAIL | `behavioral_20261104T071355Z_seed0` | `7f90ad76` | `results/p25_cmc_vs_corruption/behavioral.json` | `1cb5cc0e402c1217…` |
| P25 | G5 FAIL | `behavioral_20261104T071355Z_seed0` | `7f90ad76` | `results/p25_cmc_vs_corruption/behavioral_table.csv` | `3528eb36ee1eafba…` |
| P25 | G5 FAIL | `behavioral_20261104T071355Z_seed0` | `7f90ad76` | `results/p25_cmc_vs_corruption/differences.csv` | `3aa271c7c011d788…` |

## Checks

- 94 copied values compared with the owning JSON records (P20 seed stability and G4 differences, P25 correlations): max |difference| 9.7e-17 (asserted ≤ 1e-12).
- Every marker's source significance label was checked against its CI (`analysis.integrated.marker`).
- Undefined table cells: drift/mean, drift/noise_medium, drift/zero, target_change/mean, target_change/noise_medium, target_change/zero (expected: label-based target change and drift for zero, mean and noise only).

Counterfactual contribution estimates and agreement diagnostics, not causal effects (SR4). CH-SIMS unimodal labels are semantic supervision, not causal ground truth (SR5).

Figure: `figures/p26_integrated_quality_table/integrated_quality_all_rq.png`
