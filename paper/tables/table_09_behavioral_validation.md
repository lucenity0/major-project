# Table 9 — Behavioral validation

**Purpose:** CMC–corruption correlation and CI

**Filled by:** P25 · **Source:** problem statement §6 Experiment 13

Values are copied from the owning prompt's `results/` output. Format: mean ± std (seeds) or estimate [95% CI]. Leave a cell as `—` if not applicable and explain below.

**CMC–sensitivity Spearman.** Spearman ρ between CMC_m(x; I) and corruption sensitivity CS_m(x; s) over the 1,371
pooled (test row, modality) pairs of 457 CH-SIMS test rows, primary frozen model [95% CI]. The last column is the mean ±
std over the 5 frozen seed models, each with its own CMC and CS. Severity = share of the modality's valid time steps
occluded (P24): mild 25%, medium 50%, severe 75%.

| **Attribution method** | **Severity** | **CMC–Sensitivity Spearman ↑** | **Kendall τ_b** | **5 seeds (Spearman)** |
|------------------------|--------------|--------------------------------|-----------------|------------------------|
| Zero                   | Mild         | +0.065 [+0.015, +0.112] | +0.043 [+0.010, +0.075] | +0.075 ± 0.021 |
| Zero                   | Medium       | +0.136 [+0.085, +0.188] | +0.092 [+0.057, +0.127] | +0.138 ± 0.017 |
| Zero                   | Severe       | +0.151 [+0.099, +0.198] | +0.102 [+0.067, +0.135] | +0.145 ± 0.030 |
| Mean                   | Mild         | **+0.157 [+0.095, +0.217]** | +0.110 [+0.066, +0.153] | +0.143 ± 0.012 |
| Mean                   | Medium       | **+0.227 [+0.166, +0.284]** | +0.159 [+0.115, +0.199] | +0.214 ± 0.024 |
| Mean                   | Severe       | **+0.299 [+0.243, +0.360]** | +0.212 [+0.171, +0.257] | +0.261 ± 0.036 |
| Noise (medium)         | Mild         | +0.087 [+0.026, +0.150] | +0.058 [+0.015, +0.105] | +0.063 ± 0.031 |
| Noise (medium)         | Medium       | +0.092 [+0.037, +0.150] | +0.063 [+0.025, +0.104] | +0.046 ± 0.044 |
| Noise (medium)         | Severe       | +0.098 [+0.039, +0.159] | +0.069 [+0.028, +0.113] | +0.051 ± 0.031 |
| Proposed               | Mild         | +0.112 [+0.050, +0.175] | +0.078 [+0.032, +0.124] | +0.119 ± 0.014 |
| Proposed               | Medium       | +0.201 [+0.144, +0.261] | +0.141 [+0.101, +0.185] | +0.197 ± 0.012 |
| Proposed               | Severe       | +0.235 [+0.178, +0.294] | +0.163 [+0.121, +0.207] | +0.218 ± 0.023 |
| *Random training replacement (reference)* | Mild | +0.111 [+0.051, +0.166] | +0.075 [+0.034, +0.115] | +0.109 ± 0.026 |
| *Random training replacement (reference)* | Medium | +0.182 [+0.128, +0.239] | +0.128 [+0.088, +0.169] | +0.174 ± 0.024 |
| *Random training replacement (reference)* | Severe | +0.245 [+0.196, +0.302] | +0.173 [+0.137, +0.214] | +0.231 ± 0.018 |

**Proposed − other interventions** (pooled Spearman, paired cluster bootstrap; "higher"/"lower" = 95% CI entirely
above/below 0). The zero, mean and noise columns are Gate G5 condition (b). Random is descriptive.

| **Severity** | **Proposed − Zero** | **Proposed − Mean** | **Proposed − Noise (medium)** | ***Proposed − Random (reference)*** |
|--------------|---------------------|---------------------|-------------------------------|-------------------------------------|
| Mild         | +0.047 [−0.015, +0.110] n.s. | −0.045 [−0.093, +0.003] n.s. | +0.025 [−0.060, +0.111] n.s. | +0.001 [−0.062, +0.064] n.s. |
| Medium       | +0.065 [+0.005, +0.124] higher | −0.026 [−0.073, +0.019] n.s. | +0.109 [+0.029, +0.184] higher | +0.018 [−0.046, +0.084] n.s. |
| Severe       | +0.084 [+0.021, +0.148] higher | **−0.064 [−0.116, −0.015] lower** | +0.138 [+0.053, +0.221] higher | −0.009 [−0.075, +0.053] n.s. |

**G5: FAIL** (proposed − mean significantly < 0 at severe). Condition (a), the proposed ρ CI above 0, holds at every
severity. Guard (c), no within-modality difference significantly < 0 at medium, holds. The Kendall recomputation also
gives FAIL. Recorded as a negative result: H4 is not supported, and the RQ4 claim is narrowed with no redesign (decision
on #26, 2026-11-04).

## Notes

- **Definitions:**
  - CMC_m = L(y, ŷ_CF,m) − L(y, ŷ) (P19)
  - CS_m = L(y, ŷ_corr,m) − L(y, ŷ) under temporal occlusion (P24)
  - L = |clip(ŷ, −1, 1) − clip(y, −1, 1)|, y the multimodal label
  - signed values, no normalization; ties get average ranks
- **Uncertainty:** 1,000 cluster-bootstrap resamples of test rows (`derive_seed(0, "bootstrap", "P25")`). A
  resampled row brings its three (row, modality) pairs. The resamples are shared by every cell, so the differences are
  paired. No resample had an undefined correlation.
- **Rows added to the skeleton:** the skeleton lists Zero and Proposed only. The prompt compares zero, mean, noise and
  the proposed intervention, so Mean and Noise (medium) were added, with Random as a reference row and the Kendall and
  5-seed columns.
- **"Noise"** is noise-medium, the reference severity of Tables 3, 7 and 8.
- **Within-modality values** (ρ_m per modality) and noise mild/severe are in
  `distribution_preserving_counterfactual_msa/results/p25_cmc_vs_corruption/report.md`. At severe, proposed − mean is
  significantly < 0 within every modality as well.
- **Weak correlations, driven mostly by text.** Audio and visual occlusion barely change the frozen model's error
  (P24), and within visual every method's ρ is close to 0.
- **Wording:** behavioral validation (an agreement diagnostic), not causal evidence (SR4).
- **Source:** `distribution_preserving_counterfactual_msa/results/p25_cmc_vs_corruption/behavioral.json` (run
  `behavioral_20261104T071355Z_seed0`, commit `7f90ad7`).
