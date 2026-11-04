# Supplementary S4 — Integrated intervention quality

**Purpose:** All dimensions side by side, no composite score

**Filled by:** P26 · **Source:** problem statement §6 Experiment 14

Values are copied from the owning prompt's `results/` output. Format: mean ± std (seeds) or estimate [95% CI]. Leave a cell as `—` if not applicable and explain below.

Layout and statistics were pre-registered in `distribution_preserving_counterfactual_msa/analysis/INTEGRATED_TABLE_SPEC.md`
(commit `b34e4b3`, pushed before the table was built). Every value was already reported by P16–P25 (Tables 4–9) and is
copied, not recomputed. The interventions are the columns, and each row is one dimension and scope (see "Layout" below).

## Main version (RQ1, RQ3, RQ4)

Target change, non-target drift and leakage are left out (supervisor decision 4: RQ2 is excluded from the main paper).

| Dimension (statistic; gate) | Scope | Zero | Mean | Noise (medium) | **Proposed** | *Random (reference)* |
|---|---|---|---|---|---|---|
| **Distribution shift ↓** (MMD²; G1 PASS) | Text | 0.4836 [0.4793, 0.4896] ✓ | 0.0530 [0.0516, 0.0565] ✓ | 0.0294 [0.0297, 0.0309] ✓ | 0.0089 [0.0085, 0.0125] | 0.0005 [0.0015, 0.0031] |
|  | Audio | 1.4531 [1.4366, 1.4709] ✓ | 0.0615 [0.0578, 0.0671] ✓ | 0.0339 [0.0324, 0.0372] ✓ | 0.0115 [0.0099, 0.0158] | −0.0006 [0.0000, 0.0031] |
|  | Visual | 1.5703 [1.5490, 1.5916] ✓ | 0.0935 [0.0848, 0.1046] ✓ | 0.0852 [0.0831, 0.0901] ✓ | 0.0021 [0.0014, 0.0065] | −0.0004 [−0.0001, 0.0048] |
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

## All-RQ version (RQ1–RQ4)

Adds RQ2's target semantic change, non-target drift and cross-modal leakage (P17, P18). P15's inspection was closed as
unsound (supervisor decision 1) and is reported with RQ2.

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

## Notes

- **No composite score.** No weighted or unweighted score, sum, mean, average rank, count of ✓, or cross-dimension
  normalization is formed. Each row keeps its own statistic and units. The pooled behavioral ρ and the ranking agreement
  PA are their gates' own statistics (G5, G4), defined over all three modalities by P25 and P20. They are not
  aggregates built here.
- **One statistic per dimension, by a fixed rule** (spec §1). Each dimension shows the primary statistic of the gate
  that tested it. Where that statistic is not per modality, the owning prompt's pre-registered per-modality statistic
  is added:
  - **Distribution shift:** MMD²_u, the G1 primary (P16, Table 4)
  - **Target change and drift:** label-based, G2 (P17, Table 5)
  - **Leakage:** cross-modal probe, G3 (P18, Table 6)
  - **Attribution stability:**
    - modality-ranking agreement PA, the G4 primary (P20, Table 8)
    - sample-level reproducibility ρ of CMC_m across the seed models, per modality (P20, STABILITY_SPEC §7,
      descriptive)
  - **Behavioral correlation:** pooled Spearman ρ, the G5 primary, and per-modality ρ_m, the G5 secondary (P25,
    Table 9)

  Secondary statistics (the k-NN shift, Kendall τ_b, the label sign-flip rate) are in
  `results/p26_integrated_quality_table/integrated_table.csv` and `report.md`.
- **Layout (deviation from the skeleton).** The skeleton has one row per intervention, no modality and no behavioral
  column. The verbatim prompt asks for every dimension "for each intervention and modality", and it includes
  behavioral correlation. Interventions are therefore the columns, and each (dimension, scope) is a row. That gives
  one estimate [CI] per cell. Read across a row to compare interventions on one dimension, or down a column for one
  intervention's profile.
- **Markers** copy the owning prompt's paired difference "proposed − that intervention". No new test was run, and the
  markers are not counted:
  - P16: against zero, mean and noise (none against random)
  - P17: against random (G2 (a) and (b))
  - P18: against random (G3) and, descriptively, against zero, mean and noise
  - P20: PA against all four; per-modality reproducibility has no paired test
  - P25: against all four, at every severity and scope
- **"—" cells.** Label-based target change and drift need a natural sample with a CH-SIMS annotation. Zero, mean and
  noise substitute none, so those cells are undefined (P17). The **probe-based target change** is the only
  target-change measure defined for them. It is descriptive and is used by no gate. For the proposed intervention it is
  partly circular, because P14 selected candidates with the same own-modality probe.
- **Conventional leakage is descriptive** (P18). A lower value does not mean that information is preserved. Mean
  replacement sets every probe to its intercept, so its "leakage" is only the original's distance from the average.
  The ✗ markers against zero, mean and noise in the leakage rows therefore partly reflect information that those
  interventions remove.
- **Noise = medium severity** (1 × training std), the reference severity of G1, G4 and G5. Mild and severe are in the
  P26 report.
- **Distribution-shift CIs.** For near-zero MMD² (random replacement), the bootstrap U-statistic is biased upward, so
  the CI can lie above the point estimate (P13, P16).
- **Random training replacement** (CANDIDATE_SPEC §7) is a reference column, not one of the compared interventions.
- **Uncertainty.** Every value uses the primary frozen model (seed 0) and the 457 CH-SIMS test rows, with the owning
  prompt's 1,000 bootstrap resamples. CIs in different rows come from different prompts' bootstrap seeds, so only the
  markers are paired comparisons.

### Reading the table (copied facts, no new test)

- **No intervention is best on every dimension.**
- **Proposed is clearly best on:**
  - distribution shift among the four compared interventions, in every modality (G1 PASS). The random replacement,
    a reference, is lower still.
  - modality-ranking stability, against all four, including random (G4 PASS)
- **Target change and drift (all-RQ).** Against random, the proposed intervention changes the target label more and
  shifts the other labels less (G2 PASS). Audio target change clears random only narrowly.
- **Leakage (all-RQ).** It is not lower than random for the visual target (G3 FAIL: ✗ into text and audio). It is
  higher than zero, mean and noise in most pairs. Those values are descriptive (see above).
- **Per-modality reproducibility.** The proposed intervention is the most reproducible for visual (0.805). For text it
  is about equal to zero, mean and random. For audio its estimate (0.717) is below zero's, mean's and random's. No
  paired test was pre-registered for this measure. Zero masking's visual CMC is not reproducible across the seed models (ρ 0.010).
- **Behavioral correlation.**
  - Pooled: the proposed intervention is above zero and noise at medium and severe, below mean at severe (G5 FAIL),
    and ≈ random at every severity.
  - Within one modality: the proposed ρ_m is above 0 for text at every severity and for audio at mild and medium,
    and ≈ 0 for visual, where every intervention's ρ_m is small (≤ 0.16). At severe, mean is significantly above the
    proposed intervention within every modality.
- **Caveat (decision 7).** Audio and visual occlusion barely change the error (P24), so the CMC–sensitivity
  relationship rests mostly on text.
- **Wording.** These are counterfactual contribution estimates and agreement diagnostics, not causal effects (SR4).
  The CH-SIMS unimodal labels are semantic supervision, not causal ground truth (SR5).
- **Sources:**
  - `distribution_preserving_counterfactual_msa/results/p26_integrated_quality_table/` (`integrated.json`,
    `integrated_table.csv`, `report.md`; all-RQ in `all_rq/`)
  - run `logs/p26_integrated_quality_table/integrated_20261104T080501Z_seed0`, commit `057fc0d`
  - figures `figures/p26_integrated_quality_table/integrated_quality_main.png` and `integrated_quality_all_rq.png`
