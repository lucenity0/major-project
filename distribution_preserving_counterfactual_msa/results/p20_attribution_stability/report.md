# P20 — Measure attribution stability: report

Definitions pre-registered in `analysis/STABILITY_SPEC.md`; Gate G4 in `analysis/GATE_CRITERIA.md`. 457 test rows; CMC recomputed from `results/p19_compute_cmc/predictions.csv` (sha256 `9b75b8f80c64…`, checked against P19) for the 5 frozen seed models [0, 1, 2, 3, 4] (primary 0). 1000 paired bootstrap resamples (derive_seed(0, 'bootstrap', 'P20')). Run `logs/p20_attribution_stability/stability_20261103T183740Z_seed0`, commit `32d75120ef72`.

- **Attribution:** a_{I,s}(x) = (|CMC_T|, |CMC_A|, |CMC_V|) per test row, intervention and frozen model; its ordering is the modality ranking (same as C_m).
- **Agreement:** pairwise ranking agreement, Kendall tau-b and Spearman rho over the three modalities.
- **Seed stability:** per row, mean agreement over the 10 pairs of the 5 frozen seed models; mean over rows.
- **Random seeds:** the 5 frozen baseline seed models (seeds 0-4); inputs are model-independent.
- **Wording:** counterfactual contribution estimates, not causal effects (SR4).

## Table 8 — seed stability of the per-row modality ranking (estimate [95% CI])

| Intervention | Spearman ↑ | Kendall ↑ | Ranking agreement ↑ |
|---|---|---|---|
| Zero | 0.352 [0.320, 0.382] | 0.334 [0.304, 0.361] | 0.630 [0.616, 0.642] |
| Mean | 0.606 [0.572, 0.639] | 0.565 [0.532, 0.596] | 0.776 [0.760, 0.791] |
| Noise (medium) | 0.473 [0.440, 0.509] | 0.431 [0.400, 0.466] | 0.704 [0.687, 0.721] |
| Proposed | 0.683 [0.653, 0.713] | 0.641 [0.612, 0.670] | 0.813 [0.798, 0.828] |
| *Random training (reference)* | 0.608 [0.579, 0.639] | 0.563 [0.535, 0.594] | 0.771 [0.757, 0.787] |

Chance level for two independent random rankings: Spearman 0, Kendall 0, ranking agreement 0.5.

## Gate G4

Primary statistic: ranking agreement. Proposed 0.813 [0.798, 0.828]; floor 0.5 (met).

| Proposed − | Ranking agreement (G4) | Kendall (descriptive) | Spearman (descriptive) |
|---|---|---|---|
| Zero | +0.184 [+0.165, +0.203] higher | +0.307 [+0.268, +0.347] higher | +0.331 [+0.288, +0.371] higher |
| Mean | +0.037 [+0.020, +0.055] higher | +0.076 [+0.041, +0.109] higher | +0.077 [+0.042, +0.111] higher |
| Noise (medium) | +0.109 [+0.088, +0.131] higher | +0.210 [+0.168, +0.252] higher | +0.210 [+0.166, +0.255] higher |
| Random training (reference) | +0.042 [+0.022, +0.059] higher | +0.078 [+0.037, +0.113] higher | +0.075 [+0.035, +0.111] higher |

**G4 outcome: PASS.** The same rule with Spearman: PASS; with Kendall: PASS (descriptive, does not change G4). Proposed − random is descriptive.

## All conditions, with the spread over the 10 seed-model pairs

| Intervention | Ranking agreement | min–max over pairs (std) | Kendall | Spearman | Rows excluded | Population reference (PA) | PA − reference |
|---|---|---|---|---|---:|---|---|
| Zero | 0.630 [0.616, 0.642] | 0.523–0.786 (0.096) | 0.334 [0.304, 0.361] | 0.352 [0.320, 0.382] | 0 | 0.471 [0.464, 0.481] | +0.158 [+0.143, +0.172] higher |
| Mean | 0.776 [0.760, 0.791] | 0.759–0.801 (0.014) | 0.565 [0.532, 0.596] | 0.606 [0.572, 0.639] | 0 | 0.658 [0.640, 0.674] | +0.118 [+0.106, +0.132] higher |
| Noise (mild) | 0.716 [0.698, 0.732] | 0.689–0.755 (0.024) | 0.450 [0.415, 0.480] | 0.490 [0.453, 0.522] | 17 | 0.610 [0.595, 0.626] | +0.105 [+0.091, +0.119] higher |
| Noise (medium) | 0.704 [0.687, 0.721] | 0.687–0.726 (0.014) | 0.431 [0.400, 0.466] | 0.473 [0.440, 0.509] | 12 | 0.599 [0.585, 0.615] | +0.105 [+0.090, +0.120] higher |
| Noise (severe) | 0.689 [0.672, 0.706] | 0.655–0.712 (0.019) | 0.415 [0.381, 0.447] | 0.454 [0.417, 0.487] | 9 | 0.574 [0.557, 0.588] | +0.116 [+0.101, +0.130] higher |
| Proposed | 0.813 [0.798, 0.828] | 0.800–0.831 (0.009) | 0.641 [0.612, 0.670] | 0.683 [0.653, 0.713] | 0 | 0.697 [0.681, 0.714] | +0.116 [+0.103, +0.128] higher |
| Random training (reference) | 0.771 [0.757, 0.787] | 0.748–0.798 (0.013) | 0.563 [0.535, 0.594] | 0.608 [0.579, 0.639] | 0 | 0.654 [0.636, 0.671] | +0.117 [+0.103, +0.132] higher |

Rankings undefined (all three |CMC| equal), summed over the 5 models (per model, seeds 0–4): Zero 4 (0, 0, 0, 4, 0); Noise (mild) 157 (25, 40, 20, 41, 31); Noise (medium) 130 (22, 27, 19, 41, 21); Noise (severe) 101 (17, 21, 15, 32, 16); Proposed 3 (0, 0, 0, 3, 0); Random training (reference) 9 (1, 2, 3, 1, 2). A row is excluded from seed stability only when no model pair has two defined rankings.

## Agreement per modality pair (share of row × seed-pair cases with the same order)

| Intervention | text-audio | text-visual | audio-visual |
|---|---|---|---|
| Zero | 0.776 [0.753, 0.798] | 0.645 [0.623, 0.665] | 0.468 [0.450, 0.487] |
| Mean | 0.833 [0.810, 0.854] | 0.749 [0.727, 0.773] | 0.746 [0.721, 0.769] |
| Noise (mild) | 0.764 [0.738, 0.789] | 0.663 [0.637, 0.685] | 0.720 [0.694, 0.743] |
| Noise (medium) | 0.755 [0.732, 0.779] | 0.644 [0.618, 0.670] | 0.713 [0.690, 0.739] |
| Noise (severe) | 0.746 [0.718, 0.771] | 0.636 [0.612, 0.661] | 0.686 [0.661, 0.710] |
| Proposed | 0.860 [0.841, 0.880] | 0.784 [0.761, 0.807] | 0.795 [0.771, 0.819] |
| Random training (reference) | 0.831 [0.808, 0.852] | 0.744 [0.719, 0.768] | 0.739 [0.715, 0.763] |

## Cross-intervention agreement (same row and model; primary model [95% CI]; 5-seed mean ± std)

| Interventions | Ranking agreement | Kendall | Spearman | 5-seed PA | Rows |
|---|---|---|---|---|---:|
| Zero – Mean | 0.554 [0.530, 0.581] | 0.230 [0.174, 0.290] | 0.247 [0.185, 0.310] | 0.549 ± 0.025 | 457 |
| Zero – Noise (medium) | 0.474 [0.444, 0.504] | 0.056 [-0.006, 0.113] | 0.052 [-0.015, 0.115] | 0.486 ± 0.027 | 435 |
| Zero – Proposed | 0.507 [0.480, 0.535] | 0.122 [0.066, 0.181] | 0.129 [0.066, 0.193] | 0.512 ± 0.031 | 457 |
| Zero – Random training (reference) | 0.476 [0.451, 0.500] | 0.064 [0.008, 0.118] | 0.064 [0.003, 0.125] | 0.496 ± 0.030 | 456 |
| Mean – Noise (medium) | 0.612 [0.584, 0.641] | 0.241 [0.184, 0.299] | 0.276 [0.216, 0.339] | 0.628 ± 0.031 | 435 |
| Mean – Proposed | 0.748 [0.724, 0.775] | 0.505 [0.456, 0.556] | 0.556 [0.505, 0.606] | 0.753 ± 0.017 | 457 |
| Mean – Random training (reference) | 0.720 [0.695, 0.745] | 0.453 [0.402, 0.504] | 0.497 [0.442, 0.553] | 0.717 ± 0.012 | 456 |
| Noise (medium) – Proposed | 0.644 [0.617, 0.673] | 0.304 [0.249, 0.360] | 0.342 [0.282, 0.405] | 0.657 ± 0.023 | 435 |
| Noise (medium) – Random training (reference) | 0.621 [0.594, 0.649] | 0.262 [0.208, 0.317] | 0.295 [0.236, 0.355] | 0.629 ± 0.034 | 435 |
| Proposed – Random training (reference) | 0.700 [0.675, 0.728] | 0.420 [0.368, 0.475] | 0.458 [0.401, 0.516] | 0.715 ± 0.021 | 456 |
| Noise (mild) – Noise (medium) | 0.608 [0.578, 0.635] | 0.232 [0.175, 0.286] | 0.278 [0.217, 0.335] | 0.612 ± 0.015 | 427 |
| Noise (medium) – Noise (severe) | 0.618 [0.588, 0.643] | 0.265 [0.207, 0.315] | 0.298 [0.232, 0.353] | 0.610 ± 0.018 | 429 |
| Noise (mild) – Noise (severe) | 0.587 [0.557, 0.616] | 0.198 [0.142, 0.256] | 0.217 [0.155, 0.279] | 0.588 ± 0.026 | 429 |

Agreement between two interventions is not by itself evidence for either one's validity (RQ4, P25).

## Set-level modality ranking (by mean C_m)

| Intervention | Primary model | Models with the same ranking | Bootstrap share reproducing it | Rankings per model (seeds 0–4) |
|---|---|---:|---:|---|
| Zero | V > T > A | 2 / 5 | 0.998 | V > T > A; V > T > A; T > V > A; T > V > A; A > T > V |
| Mean | T > V > A | 5 / 5 | 1.000 | T > V > A; T > V > A; T > V > A; T > V > A; T > V > A |
| Noise (mild) | T > V > A | 5 / 5 | 1.000 | T > V > A; T > V > A; T > V > A; T > V > A; T > V > A |
| Noise (medium) | T > V > A | 5 / 5 | 1.000 | T > V > A; T > V > A; T > V > A; T > V > A; T > V > A |
| Noise (severe) | T > V > A | 5 / 5 | 1.000 | T > V > A; T > V > A; T > V > A; T > V > A; T > V > A |
| Proposed | T > V > A | 5 / 5 | 1.000 | T > V > A; T > V > A; T > V > A; T > V > A; T > V > A |
| Random training (reference) | T > V > A | 5 / 5 | 1.000 | T > V > A; T > V > A; T > V > A; T > V > A; T > V > A |

## Sample-level reproducibility of CMC_m across the frozen models (mean over 10 pairs [95% CI])

| Intervention | Text ρ | Audio ρ | Visual ρ | Text τ_b | Audio τ_b | Visual τ_b |
|---|---|---|---|---|---|---|
| Zero | 0.882 [0.863, 0.897] | 0.864 [0.846, 0.878] | 0.010 [-0.014, 0.036] | 0.704 [0.682, 0.724] | 0.678 [0.660, 0.697] | 0.042 [0.022, 0.062] |
| Mean | 0.880 [0.859, 0.896] | 0.736 [0.696, 0.771] | 0.726 [0.685, 0.763] | 0.700 [0.678, 0.722] | 0.572 [0.540, 0.604] | 0.549 [0.514, 0.584] |
| Noise (mild) | 0.669 [0.624, 0.708] | 0.712 [0.669, 0.750] | 0.639 [0.591, 0.679] | 0.504 [0.467, 0.538] | 0.554 [0.519, 0.587] | 0.473 [0.436, 0.508] |
| Noise (medium) | 0.651 [0.603, 0.692] | 0.690 [0.647, 0.728] | 0.649 [0.608, 0.684] | 0.481 [0.442, 0.517] | 0.525 [0.490, 0.561] | 0.476 [0.443, 0.506] |
| Noise (severe) | 0.701 [0.653, 0.739] | 0.710 [0.664, 0.749] | 0.675 [0.630, 0.711] | 0.524 [0.484, 0.559] | 0.543 [0.505, 0.578] | 0.499 [0.463, 0.531] |
| Proposed | 0.886 [0.866, 0.903] | 0.717 [0.678, 0.753] | 0.805 [0.774, 0.833] | 0.713 [0.691, 0.734] | 0.556 [0.523, 0.589] | 0.626 [0.596, 0.657] |
| Random training (reference) | 0.871 [0.848, 0.889] | 0.753 [0.712, 0.787] | 0.708 [0.664, 0.746] | 0.691 [0.666, 0.714] | 0.588 [0.552, 0.619] | 0.533 [0.494, 0.569] |

## Checks

- Recomputed primary-model mean CMC and mean C vs P19 `cmc.json`: max |difference| 0.0e+00 (asserted ≤ 1e-12).
- `predictions.csv` SHA-256 equals P19's record; frozen checksums asserted (`load_record`).

CIs reflect resampling test rows with the 5 frozen models held fixed; they do not cover the uncertainty of having only 5 seed models (see the spread over seed pairs).

Figures: `figures/p20_attribution_stability/attribution_stability.png`
