# P27 — Statistical analysis · All-RQ version (H1–H4)

Run `logs/p27_statistical_analysis/stats_20261104T083449Z_seed0`, commit `25b1969ce504`. Definitions: `analysis/STATISTICAL_ANALYSIS_PLAN.md` (pre-registered in commit `7845147`). CH-SIMS test set, 457 rows, primary frozen model (seed 0) unless stated.

Every confirmatory comparison is a test inside a pre-registered gate rule; one family per gate. Bootstrap draws were rebuilt with the owning prompt's inputs, code and RNG (1,000 resamples), and every estimate and CI reproduces the owning prompt's record (max |difference| 0.0e+00 over 401 values). p = two-sided percentile-bootstrap p-value (CI inversion, add-one; floor 2/1,001 ≈ 0.002). Holm = Holm–Bonferroni within the family. No gate outcome is re-judged: the gates use the CI.

## H1–H4 summary

| Hypothesis | Gate(s) as recorded | Verdict | Tests in the required direction / opposite / n.s. | Smallest effect in the required direction | Robust to Holm? | Main caveat |
|---|---|---|---|---|---|---|
| **H1** | G1 PASS | **supported** (tested on all three modalities against zero, mean and noise (medium)) | 15 / 0 / 0 of 15 | Audio: proposed − noise (medium): relative reduction 0.661 [0.532, 0.723] | yes | Lower, not zero: the proposed shift is above a random training replacement's (≈ 0); reuse accounts for part of it (RQ1). |
| **H2** | G2 PASS, G3 FAIL | **not supported** (tested with CH-SIMS unimodal labels (G2) and frozen cross-modal probes (G3), against a random training replacement) | 18 / 2 / 1 of 21 | Audio (a): target change, proposed − random: d_z +0.095 [+0.003, +0.184] | yes | All-RQ only. Label-based minimality holds (G2), but visual leakage exceeds random (G3), and P15's human inspection found the replacements unsound (decision 1). |
| **H3** | G4 PASS | **supported** (tested across the 5 frozen random-seed models only; 'across intervention variants' was not tested (plan §7)) | 4 / 0 / 0 of 4 | PA: proposed − mean: ΔPA +0.037 [+0.020, +0.055] | yes | Seed stability only; the lead over mean replacement is small (+0.037 PA) and mostly population-level, and the proposed CMC is not distinguishable from a random training replacement (RQ3). |
| **H4** | G5 FAIL | **not supported** (tested against temporal-occlusion sensitivity at three severities) | 9 / 1 / 11 of 21 | (b) pooled Δρ, medium (50%): proposed − zero: Δρ +0.065 [+0.005, +0.124] | no: G5 → NEEDS-JUDGEMENT | Mean replacement relates more strongly at severe occlusion; audio and visual occlusion barely change the error, so the relationship rests mostly on text (decision 7). |

Verdict rule (plan §7): every gate PASS → supported; any gate FAIL → not supported; otherwise inconclusive. A part of a hypothesis that no gate tested is "not tested". H4 is not supported by decision 7; G2/G3 are recorded under decision 3.

## G1 (H1): distribution shift, P16

ΔMMD² = MMD²(proposed) − MMD²(conventional), z-space; < 0 means the proposed replacement shifts the distribution less. Relative reduction = 1 − MMD²(proposed)/MMD²(conventional). The k-NN tests are the gate's secondary guard (must not be significantly > 0); d_z over the 457 per-row paired differences.

| Test | Estimate [95% CI] | p | Holm p | Gate significance (CI) | Effect size [95% CI] |
|---|---|---|---|---|---|
| Text: proposed − zero | −0.4747 [−0.4791, −0.4688] | ≤ 0.002 | 0.030 | below 0 | relative reduction 0.982 [0.974, 0.982] |
| Text: proposed − mean | −0.0441 [−0.0464, −0.0406] | ≤ 0.002 | 0.030 | below 0 | relative reduction 0.832 [0.768, 0.843] |
| Text: proposed − noise (medium) | −0.0205 [−0.0220, −0.0178] | ≤ 0.002 | 0.030 | below 0 | relative reduction 0.697 [0.589, 0.719] |
| Text: proposed − zero (k-NN) (guard) | −7.37 [−7.62, −7.10] | ≤ 0.002 | 0.030 | below 0 | d_z −2.69 [−3.02, −2.42] |
| Text: proposed − noise (medium) (k-NN) (guard) | −12.49 [−12.77, −12.21] | ≤ 0.002 | 0.030 | below 0 | d_z −4.23 [−4.56, −3.98] |
| Audio: proposed − zero | −1.4416 [−1.4592, −1.4235] | ≤ 0.002 | 0.030 | below 0 | relative reduction 0.992 [0.989, 0.993] |
| Audio: proposed − mean | −0.0500 [−0.0545, −0.0451] | ≤ 0.002 | 0.030 | below 0 | relative reduction 0.813 [0.751, 0.839] |
| Audio: proposed − noise (medium) | −0.0224 [−0.0260, −0.0180] | ≤ 0.002 | 0.030 | below 0 | relative reduction 0.661 [0.532, 0.723] |
| Audio: proposed − zero (k-NN) (guard) | −9.51 [−9.56, −9.47] | ≤ 0.002 | 0.030 | below 0 | d_z −18.67 [−20.92, −16.68] |
| Audio: proposed − noise (medium) (k-NN) (guard) | −2.63 [−2.71, −2.55] | ≤ 0.002 | 0.030 | below 0 | d_z −2.87 [−3.14, −2.64] |
| Visual: proposed − zero | −1.5682 [−1.5890, −1.5449] | ≤ 0.002 | 0.030 | below 0 | relative reduction 0.999 [0.996, 0.999] |
| Visual: proposed − mean | −0.0914 [−0.1007, −0.0826] | ≤ 0.002 | 0.030 | below 0 | relative reduction 0.978 [0.935, 0.985] |
| Visual: proposed − noise (medium) | −0.0831 [−0.0879, −0.0784] | ≤ 0.002 | 0.030 | below 0 | relative reduction 0.975 [0.925, 0.984] |
| Visual: proposed − zero (k-NN) (guard) | −115.26 [−115.49, −115.01] | ≤ 0.002 | 0.030 | below 0 | d_z −45.41 [−53.24, −39.74] |
| Visual: proposed − noise (medium) (k-NN) (guard) | −17.91 [−18.18, −17.65] | ≤ 0.002 | 0.030 | below 0 | d_z −6.45 [−7.46, −5.67] |

Gate rule with the CI: **PASS** (recorded PASS). With Holm-adjusted p < 0.05: **PASS** (descriptive). Discordant CI/p decisions: none.

## G2 (H2): semantic minimality, P17

Label units: CH-SIMS unimodal labels in [−1, 1], used as semantic supervision (SR5). (a) target change above random, (b) drift below random, (c) target change above the own drift. d_z over the 457 per-row paired differences.

| Test | Estimate [95% CI] | p | Holm p | Gate significance (CI) | Effect size [95% CI] |
|---|---|---|---|---|---|
| Text (a): target change, proposed − random | +0.402 [+0.338, +0.465] | ≤ 0.002 | 0.030 | above 0 | d_z +0.61 [+0.51, +0.72] |
| Text (b): drift → audio, proposed − random | −0.151 [−0.201, −0.100] | ≤ 0.002 | 0.030 | below 0 | d_z −0.27 [−0.36, −0.18] |
| Text (b): drift → visual, proposed − random | −0.293 [−0.355, −0.228] | ≤ 0.002 | 0.030 | below 0 | d_z −0.42 [−0.52, −0.33] |
| Text (c): target change − drift → audio | +0.542 [+0.489, +0.589] | ≤ 0.002 | 0.030 | above 0 | d_z +1.03 [+0.92, +1.16] |
| Text (c): target change − drift → visual | +0.610 [+0.552, +0.668] | ≤ 0.002 | 0.030 | above 0 | d_z +1.01 [+0.90, +1.15] |
| Audio (a): target change, proposed − random | +0.073 [+0.002, +0.143] | 0.04995 | 0.04995 | above 0 | d_z +0.10 [+0.00, +0.18] |
| Audio (b): drift → text, proposed − random | −0.336 [−0.389, −0.282] | ≤ 0.002 | 0.030 | below 0 | d_z −0.56 [−0.66, −0.47] |
| Audio (b): drift → visual, proposed − random | −0.259 [−0.326, −0.194] | ≤ 0.002 | 0.030 | below 0 | d_z −0.36 [−0.46, −0.27] |
| Audio (c): target change − drift → text | +0.418 [+0.366, +0.469] | ≤ 0.002 | 0.030 | above 0 | d_z +0.74 [+0.64, +0.84] |
| Audio (c): target change − drift → visual | +0.267 [+0.216, +0.319] | ≤ 0.002 | 0.030 | above 0 | d_z +0.48 [+0.38, +0.58] |
| Visual (a): target change, proposed − random | +0.318 [+0.243, +0.390] | ≤ 0.002 | 0.030 | above 0 | d_z +0.40 [+0.31, +0.49] |
| Visual (b): drift → text, proposed − random | −0.325 [−0.374, −0.270] | ≤ 0.002 | 0.030 | below 0 | d_z −0.57 [−0.66, −0.48] |
| Visual (b): drift → audio, proposed − random | −0.161 [−0.213, −0.107] | ≤ 0.002 | 0.030 | below 0 | d_z −0.29 [−0.39, −0.19] |
| Visual (c): target change − drift → text | +0.772 [+0.714, +0.831] | ≤ 0.002 | 0.030 | above 0 | d_z +1.18 [+1.06, +1.31] |
| Visual (c): target change − drift → audio | +0.578 [+0.525, +0.632] | ≤ 0.002 | 0.030 | above 0 | d_z +0.97 [+0.86, +1.11] |

Gate rule with the CI: **PASS** (recorded PASS). With Holm-adjusted p < 0.05: **PASS** (descriptive). Discordant CI/p decisions: none.

## G3 (H2): cross-modal leakage, P18

Probe units: frozen train-only cross-modal ridge probes. < 0 means less leakage than a random training replacement. d_z over the 457 per-row paired differences.

| Test | Estimate [95% CI] | p | Holm p | Gate significance (CI) | Effect size [95% CI] |
|---|---|---|---|---|---|
| Text → audio: leakage, proposed − random | −0.006 [−0.039, +0.025] | 0.69 | 0.69 | n.s. | d_z −0.02 [−0.11, +0.07] |
| Text → visual: leakage, proposed − random | −0.029 [−0.051, −0.007] | 0.014 | 0.028 | below 0 | d_z −0.12 [−0.21, −0.03] |
| Audio → text: leakage, proposed − random | −0.007 [−0.009, −0.005] | ≤ 0.002 | 0.012 | below 0 | d_z −0.39 [−0.48, −0.30] |
| Audio → visual: leakage, proposed − random | −0.048 [−0.063, −0.034] | ≤ 0.002 | 0.012 | below 0 | d_z −0.32 [−0.40, −0.22] |
| Visual → text: leakage, proposed − random | +0.020 [+0.006, +0.034] | 0.006 | 0.018 | above 0 (opposite) | d_z +0.12 [+0.04, +0.23] |
| Visual → audio: leakage, proposed − random | +0.040 [+0.015, +0.064] | ≤ 0.002 | 0.012 | above 0 (opposite) | d_z +0.15 [+0.06, +0.25] |

Gate rule with the CI: **FAIL** (recorded FAIL). With Holm-adjusted p < 0.05: **FAIL** (descriptive). Discordant CI/p decisions: none.

## G4 (H3): attribution stability, P20

PA = pairwise ranking agreement of the per-row modality ranking between two of the 5 frozen seed models (chance 0.5). d_z over the rows where both per-row PAs are defined (noise has 12 undefined rows).

| Test | Estimate [95% CI] | p | Holm p | Gate significance (CI) | Effect size [95% CI] |
|---|---|---|---|---|---|
| PA: proposed − zero | +0.184 [+0.165, +0.203] | ≤ 0.002 | 0.008 | above 0 | d_z +0.83 [+0.72, +0.96] |
| PA: proposed − mean | +0.037 [+0.020, +0.055] | ≤ 0.002 | 0.008 | above 0 | d_z +0.19 [+0.10, +0.28] |
| PA: proposed − noise (medium) | +0.109 [+0.088, +0.131] | ≤ 0.002 | 0.008 | above 0 | d_z +0.45 [+0.35, +0.56] |
| PA(proposed) against chance 0.5 | 0.813 [0.798, 0.828] | ≤ 0.002 | 0.008 | above 0.5 | — |

Gate rule with the CI: **PASS** (recorded PASS). With Holm-adjusted p < 0.05: **PASS** (descriptive). Discordant CI/p decisions: none.

## G5 (H4): CMC against corruption sensitivity, P25

Spearman ρ between CMC and corruption sensitivity, cluster bootstrap by test row. A correlation is itself a standardized effect size, so no further effect size is added. (c) is the gate's within-modality guard (must not be significantly < 0).

| Test | Estimate [95% CI] | p | Holm p | Gate significance (CI) | Effect size [95% CI] |
|---|---|---|---|---|---|
| (a) pooled ρ(proposed), mild (25%) | +0.112 [+0.050, +0.175] | ≤ 0.002 | 0.042 | above 0 | — |
| (a) pooled ρ(proposed), medium (50%) | +0.201 [+0.144, +0.261] | ≤ 0.002 | 0.042 | above 0 | — |
| (a) pooled ρ(proposed), severe (75%) | +0.235 [+0.178, +0.294] | ≤ 0.002 | 0.042 | above 0 | — |
| (b) pooled Δρ, mild (25%): proposed − zero | +0.047 [−0.015, +0.110] | 0.12 | 0.99 | n.s. | — |
| (b) pooled Δρ, mild (25%): proposed − mean | −0.045 [−0.093, +0.003] | 0.068 | 0.68 | n.s. | — |
| (b) pooled Δρ, mild (25%): proposed − noise (medium) | +0.025 [−0.060, +0.111] | 0.58 | 1.00 | n.s. | — |
| (b) pooled Δρ, medium (50%): proposed − zero | +0.065 [+0.005, +0.124] | 0.030 | 0.36 | above 0 | — |
| (b) pooled Δρ, medium (50%): proposed − mean | −0.026 [−0.073, +0.019] | 0.27 | 1.00 | n.s. | — |
| (b) pooled Δρ, medium (50%): proposed − noise (medium) | +0.109 [+0.029, +0.184] | 0.010 | 0.16 | above 0 | — |
| (b) pooled Δρ, severe (75%): proposed − zero | +0.084 [+0.021, +0.148] | 0.004 | 0.072 | above 0 | — |
| (b) pooled Δρ, severe (75%): proposed − mean | −0.064 [−0.116, −0.015] | 0.012 | 0.17 | below 0 (opposite) | — |
| (b) pooled Δρ, severe (75%): proposed − noise (medium) | +0.138 [+0.053, +0.221] | 0.004 | 0.072 | above 0 | — |
| (c) Text Δρ_m, medium: proposed − zero (guard) | −0.003 [−0.075, +0.064] | 0.92 | 1.00 | n.s. | — |
| (c) Text Δρ_m, medium: proposed − mean (guard) | −0.023 [−0.087, +0.039] | 0.48 | 1.00 | n.s. | — |
| (c) Text Δρ_m, medium: proposed − noise (medium) (guard) | +0.175 [+0.050, +0.284] | 0.010 | 0.16 | above 0 | — |
| (c) Audio Δρ_m, medium: proposed − zero (guard) | +0.177 [+0.031, +0.330] | 0.016 | 0.21 | above 0 | — |
| (c) Audio Δρ_m, medium: proposed − mean (guard) | −0.048 [−0.132, +0.043] | 0.28 | 1.00 | n.s. | — |
| (c) Audio Δρ_m, medium: proposed − noise (medium) (guard) | +0.145 [−0.000, +0.277] | 0.05395 | 0.59 | n.s. | — |
| (c) Visual Δρ_m, medium: proposed − zero (guard) | −0.084 [−0.199, +0.027] | 0.16 | 1.00 | n.s. | — |
| (c) Visual Δρ_m, medium: proposed − mean (guard) | −0.065 [−0.140, +0.014] | 0.11 | 0.99 | n.s. | — |
| (c) Visual Δρ_m, medium: proposed − noise (medium) (guard) | −0.090 [−0.216, +0.030] | 0.16 | 1.00 | n.s. | — |

Gate rule with the CI: **FAIL** (recorded FAIL). With Holm-adjusted p < 0.05: **NEEDS-JUDGEMENT** (descriptive). Discordant CI/p decisions: none.

## Ranking relationships: Spearman and Kendall (copied from the owning prompts, no p-values added)

**Seed stability of the per-row modality ranking** (P20, Table 8; mean over the 10 seed-model pairs and 457 rows [95% CI]).

| Intervention | Spearman ρ | Kendall τ_b | PA | proposed − this: ρ / τ_b / PA |
|---|---|---|---|---|
| zero | 0.352 [0.320, 0.382] | 0.334 [0.304, 0.361] | 0.630 [0.616, 0.642] | +0.331 / +0.307 / +0.184 |
| mean | 0.606 [0.572, 0.639] | 0.565 [0.532, 0.596] | 0.776 [0.760, 0.791] | +0.077 / +0.076 / +0.037 |
| noise (medium) | 0.473 [0.440, 0.509] | 0.431 [0.400, 0.466] | 0.704 [0.687, 0.721] | +0.210 / +0.210 / +0.109 |
| proposed | 0.683 [0.653, 0.713] | 0.641 [0.612, 0.670] | 0.813 [0.798, 0.828] | — |
| random | 0.608 [0.579, 0.639] | 0.563 [0.535, 0.594] | 0.771 [0.757, 0.787] | +0.075 / +0.078 / +0.042 |

The G4 rule gives PASS with PA, PASS with Spearman and PASS with Kendall (P20).

**CMC against corruption sensitivity, pooled** (P25, Table 9; primary model [95% CI]; 5-seed mean ± std).

| Intervention | Severity | Spearman ρ | Kendall τ_b | ρ, 5 seeds | τ_b, 5 seeds |
|---|---|---|---|---|---|
| zero | mild | +0.065 [+0.015, +0.112] | +0.043 [+0.010, +0.075] | +0.075 ± 0.021 | +0.050 ± 0.014 |
| zero | medium | +0.136 [+0.085, +0.188] | +0.092 [+0.057, +0.127] | +0.138 ± 0.017 | +0.093 ± 0.011 |
| zero | severe | +0.151 [+0.099, +0.198] | +0.102 [+0.067, +0.135] | +0.145 ± 0.030 | +0.098 ± 0.021 |
| mean | mild | +0.157 [+0.095, +0.217] | +0.110 [+0.066, +0.153] | +0.143 ± 0.012 | +0.099 ± 0.008 |
| mean | medium | +0.227 [+0.166, +0.284] | +0.159 [+0.115, +0.199] | +0.214 ± 0.024 | +0.149 ± 0.018 |
| mean | severe | +0.299 [+0.243, +0.360] | +0.212 [+0.171, +0.257] | +0.261 ± 0.036 | +0.185 ± 0.028 |
| noise (medium) | mild | +0.087 [+0.026, +0.150] | +0.058 [+0.015, +0.105] | +0.063 ± 0.031 | +0.043 ± 0.021 |
| noise (medium) | medium | +0.092 [+0.037, +0.150] | +0.063 [+0.025, +0.104] | +0.046 ± 0.044 | +0.032 ± 0.031 |
| noise (medium) | severe | +0.098 [+0.039, +0.159] | +0.069 [+0.028, +0.113] | +0.051 ± 0.031 | +0.035 ± 0.023 |
| proposed | mild | +0.112 [+0.050, +0.175] | +0.078 [+0.032, +0.124] | +0.119 ± 0.014 | +0.083 ± 0.010 |
| proposed | medium | +0.201 [+0.144, +0.261] | +0.141 [+0.101, +0.185] | +0.197 ± 0.012 | +0.137 ± 0.008 |
| proposed | severe | +0.235 [+0.178, +0.294] | +0.163 [+0.121, +0.207] | +0.218 ± 0.023 | +0.152 ± 0.016 |
| random | mild | +0.111 [+0.051, +0.166] | +0.075 [+0.034, +0.115] | +0.109 ± 0.026 | +0.074 ± 0.018 |
| random | medium | +0.182 [+0.128, +0.239] | +0.128 [+0.088, +0.169] | +0.174 ± 0.024 | +0.121 ± 0.018 |
| random | severe | +0.245 [+0.196, +0.302] | +0.173 [+0.137, +0.214] | +0.231 ± 0.018 | +0.164 ± 0.014 |

The G5 rule gives FAIL with Spearman and FAIL with Kendall (P25).

**Learned weight against counterfactual contribution, per modality** (P23, descriptive agreement diagnostic; Spearman ρ / Kendall τ_b across test rows, primary model).

| Model | Intervention | Text ρ / τ_b | Audio ρ / τ_b | Visual ρ / τ_b |
|---|---|---|---|---|
| gating | zero | +0.324 / +0.219 | +0.344 / +0.236 | +0.169 / +0.115 |
| gating | mean | +0.347 / +0.239 | +0.428 / +0.292 | +0.381 / +0.260 |
| gating | noise (medium) | +0.420 / +0.286 | +0.383 / +0.258 | +0.340 / +0.227 |
| gating | proposed | +0.294 / +0.200 | +0.412 / +0.279 | +0.332 / +0.224 |
| attention | zero | +0.320 / +0.217 | +0.238 / +0.160 | +0.223 / +0.151 |
| attention | mean | +0.321 / +0.222 | +0.256 / +0.176 | +0.276 / +0.189 |
| attention | noise (medium) | +0.366 / +0.249 | +0.267 / +0.182 | +0.194 / +0.129 |
| attention | proposed | +0.226 / +0.150 | +0.199 / +0.135 | +0.217 / +0.144 |

## Final model performance: mean ± std over 5 seeds (test, 457 rows)

| Model | Prompt | MAE ↓ | Pearson r ↑ | Acc-2 ↑ | F1 ↑ |
|---|---|---|---|---|---|
| Text only | P05 | 0.450 ± 0.005 | 0.573 ± 0.011 | 0.754 ± 0.006 | 0.756 ± 0.007 |
| Audio only | P06 | 0.557 ± 0.003 | 0.184 ± 0.017 | 0.645 ± 0.010 | 0.608 ± 0.012 |
| Visual only | P07 | 0.509 ± 0.004 | 0.468 ± 0.006 | 0.759 ± 0.011 | 0.752 ± 0.013 |
| T+A+V concatenation (frozen baseline, P09) | P08 | 0.399 ± 0.004 | 0.668 ± 0.008 | 0.804 ± 0.012 | 0.805 ± 0.012 |
| Gating model | P21 | 0.413 ± 0.009 | 0.641 ± 0.014 | 0.795 ± 0.009 | 0.799 ± 0.009 |
| Attention model | P22 | 0.408 ± 0.005 | 0.650 ± 0.009 | 0.790 ± 0.009 | 0.794 ± 0.009 |

Recomputed from the per-seed values (std with ddof = 1) and equal to the owners' records (max |difference| 0.0e+00). Seeds 0–4 for every model.

## Statistical-plan compliance audit (problem statement §7)

| Prompt | Resamples | CI | Bootstrap RNG | Paired comparisons | Seeds |
|---|---|---|---|---|---|
| P05 | 1,000 | percentile 95% | `derive_seed(0, 'bootstrap', 'P05') (baseline_training.py)` | n/a: no between-condition comparison | 5 |
| P06 | 1,000 | percentile 95% | `derive_seed(0, 'bootstrap', 'P06') (baseline_training.py)` | n/a: no between-condition comparison | 5 |
| P07 | 1,000 | percentile 95% | `derive_seed(0, 'bootstrap', 'P07') (baseline_training.py)` | n/a: no between-condition comparison | 5 |
| P08 | 1,000 | percentile 95% | `derive_seed(0, 'bootstrap', 'P08') (baseline_training.py)` | n/a: no between-condition comparison | 5 |
| P10 | 1,000 | percentile 95% | `derive_seed(0, 'bootstrap', 'P10') (conventional_runner.py)` | within-row change (intervened − original) | 5 |
| P11 | 1,000 | percentile 95% | `derive_seed(0, 'bootstrap', 'P11') (conventional_runner.py)` | within-row change (intervened − original) | 5 |
| P12 | 1,000 | percentile 95% | `derive_seed(0, 'bootstrap', 'P12') (conventional_runner.py)` | within-row change (intervened − original) | 5 |
| P13 | 1,000 | percentile 95% | `derive_seed(0, 'bootstrap', 'P13') (p13_distribution_shift.py)` | yes: one resample matrix for every condition | — (no model run) |
| P16 | 1,000 | percentile 95% | `derive_seed(0, 'bootstrap', 'P16')` | yes: one resample matrix for every condition | — (no model run) |
| P17 | 1,000 | percentile 95% | `derive_seed(0, 'bootstrap', 'P17')` | yes: one resample matrix for every quantity and target | — (no model run) |
| P18 | 1,000 | percentile 95% | `derive_seed(0, 'bootstrap', 'P18')` | yes: one resample matrix for every quantity and condition | — (no model run) |
| P19 | 1,000 | percentile 95% | `derive_seed(0, 'bootstrap', 'P19')` | yes: one resample matrix for every condition | 5 |
| P20 | 1,000 | percentile 95% | `derive_seed(0, 'bootstrap', 'P20')` | yes: one resample matrix for every condition | 5 |
| P21 | 1,000 | percentile 95% | `derive_seed(0, 'bootstrap', 'P21') (p21_gating_model.py)` | n/a: no between-condition comparison | 5 |
| P22 | 1,000 | percentile 95% | `derive_seed(0, 'bootstrap', 'P22') (p22_attention_model.py)` | n/a: no between-condition comparison | 5 |
| P23 | 1,000 | percentile 95% | `derive_seed(0, 'bootstrap', 'P23')` | yes: one resample matrix for every intervention and model | 5 |
| P24 | 1,000 | percentile 95% | `derive_seed(0, 'bootstrap', 'P24', split)` | within-row change (corrupted − original) | 5 |
| P25 | 1,000 | percentile 95% | `derive_seed(0, 'bootstrap', 'P25')` | yes: one cluster-bootstrap matrix for every intervention and severity | 5 |

Every prompt used 1,000 resamples (≥ 1,000 required) and every multi-seed result uses 5 seeds (≥ 5 required). No threshold or corruption strength was chosen on test data (P14 chose ε on validation, P24 fixed the severities in its pre-registered spec).

## Notes

- p-values are reported for the confirmatory tests only. Comparisons that the owning prompts pre-registered as descriptive (for example proposed − random in P19, P20 and P25) keep their CIs and get no p-value. "Not distinguishable from random" means the CI contains 0; it is not evidence of equivalence (no equivalence margin was pre-registered).
- A PASS needs every test of its family to reject (an intersection–union test), so it needs no multiplicity adjustment; a FAIL is a union of tests and is not protected. The Holm column shows how much each conclusion depends on that.
- Contribution estimates are counterfactual contribution estimates and the correlations are agreement diagnostics, not causal effects (SR4).
