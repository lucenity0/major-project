# Table 4 — Distribution preservation

**Purpose:** MMD and secondary distance

**Filled by:** P16 · **Source:** problem statement §6 Experiment 7

Values are copied from the owning prompt's `results/` output. Format: mean ± std (seeds) or estimate [95% CI]. Leave a cell as `—` if not applicable and explain below.

| **Intervention** | **Text MMD ↓** | **Audio MMD ↓** | **Visual MMD ↓** | **Overall MMD ↓** |
|----|----|----|----|----|
| Zero | 0.4836 [0.4793, 0.4896] | 1.4531 [1.4366, 1.4709] | 1.5703 [1.5490, 1.5916] | — |
| Mean | 0.0530 [0.0516, 0.0565] | 0.0615 [0.0578, 0.0671] | 0.0935 [0.0848, 0.1046] | — |
| Noise | 0.0294 [0.0297, 0.0309] | 0.0339 [0.0324, 0.0372] | 0.0852 [0.0831, 0.0901] | — |
| Proposed | **0.0089** [0.0085, 0.0125] | **0.0115** [0.0099, 0.0158] | **0.0021** [0.0014, 0.0065] | — |
| *Random training replacement (reference)* | 0.0005 [0.0015, 0.0031] | −0.0006 [0.0000, 0.0031] | −0.0004 [−0.0001, 0.0048] | — |
| *Validation vs test, no intervention (P13 reference)* | −0.0002 [0.0010, 0.0023] | 0.0001 [0.0004, 0.0043] | −0.0000 [0.0001, 0.0051] | — |

**Secondary distance: k-NN distance shift** (mean d₅(intervened) − d₅(original), z-units; > 0 = moved away from the
training data):

| **Intervention** | **Text** | **Audio** | **Visual** |
|----|----|----|----|
| Zero | +5.64 [+5.31, +5.95] | +9.28 [+9.19, +9.35] | +114.66 [+114.37, +114.95] |
| Mean | −10.33 [−10.66, −10.02] | −1.32 [−1.40, −1.24] | −3.11 [−3.40, −2.83] |
| Noise | +10.76 [+10.66, +10.86] | +2.39 [+2.32, +2.46] | +17.32 [+17.14, +17.49] |
| Proposed | −1.73 [−2.04, −1.39] | −0.24 [−0.32, −0.16] | −0.59 [−0.95, −0.26] |
| *Random training replacement (reference)* | −0.14 [−0.56, +0.30] | −0.01 [−0.13, +0.10] | +0.14 [−0.27, +0.58] |

**Paired differences behind Gate G1** (Δ MMD² = proposed − conventional; all 9 are significantly < 0, so **G1: PASS**):

| **Versus** | **Text** | **Audio** | **Visual** |
|----|----|----|----|
| Zero | −0.4747 [−0.4791, −0.4688] | −1.4416 [−1.4592, −1.4235] | −1.5682 [−1.5890, −1.5449] |
| Mean | −0.0441 [−0.0464, −0.0406] | −0.0500 [−0.0545, −0.0451] | −0.0914 [−0.1007, −0.0826] |
| Noise | −0.0205 [−0.0220, −0.0178] | −0.0224 [−0.0260, −0.0180] | −0.0831 [−0.0879, −0.0784] |

## Notes

- **Source:** `distribution_preserving_counterfactual_msa/results/p16_compare_distribution_shift/` (`shift.json`,
  `report.md`), run `logs/p16_compare_distribution_shift/shift_20261102T073702Z_seed0`, commit `f93418a`.
- **Metric:** the "MMD" columns report the squared Maximum Mean Discrepancy MMD²_u: the unbiased U-statistic, RBF
  kernel, bandwidth = the median pairwise training distance (text 38.68, audio 7.69, visual 26.71). It compares the
  457 original test representations of the target modality with the same 457 rows after the intervention, in the
  training-normalized z-space. Definitions: `analysis/SHIFT_METRICS.md` (pre-registered in P13). The unbiased
  estimator can be slightly negative when the true value is about 0.
- **CIs:** 95% percentile CIs from 1,000 paired bootstrap resamples of the test rows, the same rows for every
  intervention (`derive_seed(0, "bootstrap", "P16")`). For near-zero MMD², the bootstrap U-statistic is biased upward
  (duplicated rows act like identical pairs), so the CI can lie above the point estimate (see the P13 log).
  Conventional point estimates equal P13's exactly. Their CIs differ slightly from Table 3 because P16 uses its own
  bootstrap seed.
- **Noise:** Gaussian noise at **medium** severity (1 × training std), the G1 reference. Mild: text 0.0006, audio
  0.0011, visual 0.0060. Severe: 0.2453, 0.2596, 0.4219. Both are in `report.md`.
- **Overall MMD:** "—". No cross-modality aggregate was pre-registered (P13), and the protocol forbids combining
  metrics into an arbitrary composite score. Each intervention acts on one modality, and G1 is judged per modality.
- **Reference rows** (italic) are descriptive and not part of G1:
  - Random training replacement: an unconstrained training sample (CANDIDATE_SPEC §7).
  - Validation vs test: natural sampling variation.
- **Reuse sensitivity** (pre-registered, descriptive). Excluding the test originals whose candidate is highly reused
  (text 48, audio 47, visual 36 rows) gives proposed MMD² 0.0075 / 0.0089 / 0.0014. All 9 differences stay
  significantly < 0.
