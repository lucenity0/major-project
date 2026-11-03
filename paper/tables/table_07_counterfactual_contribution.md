# Table 7 — Counterfactual contribution

**Purpose:** CMC by intervention and modality

**Filled by:** P19 · **Source:** problem statement §6 Experiment 10

Values are copied from the owning prompt's `results/` output. Format: mean ± std (seeds) or estimate [95% CI]. Leave a cell as `—` if not applicable and explain below.

**Raw CMC** (loss units; primary frozen model, mean over the 457 test rows [95% CI]; positive = the intervention
increased the prediction error):

| **Intervention** | **Text CMC** | **Audio CMC** | **Visual CMC** |
|------------------|--------------|---------------|----------------|
| Zero             | +0.158 [+0.119, +0.199] | +0.090 [+0.059, +0.121] | +0.405 [+0.342, +0.475] |
| Mean             | +0.139 [+0.102, +0.175] | +0.007 [+0.000, +0.013] | +0.048 [+0.027, +0.072] |
| Noise            | +0.029 [+0.011, +0.047] | +0.009 [+0.004, +0.014] | +0.017 [+0.004, +0.030] |
| Proposed         | +0.247 [+0.199, +0.295] | +0.011 [+0.004, +0.017] | +0.107 [+0.079, +0.136] |
| *Random training replacement (reference)* | +0.212 [+0.168, +0.254] | +0.008 [−0.002, +0.017] | +0.089 [+0.062, +0.118] |

**Normalized contribution** C_m = |CMC_m| / Σ_k |CMC_k| (per row; the three modalities of one intervention sum to 1;
mean over rows [95% CI]):

| **Intervention** | **Text C** | **Audio C** | **Visual C** |
|------------------|--------------|---------------|----------------|
| Zero             | 0.301 [0.278, 0.325] | 0.252 [0.239, 0.265] | 0.447 [0.425, 0.467] |
| Mean             | 0.535 [0.511, 0.559] | 0.133 [0.120, 0.146] | 0.333 [0.311, 0.353] |
| Noise            | 0.485 [0.460, 0.508] | 0.169 [0.155, 0.184] | 0.346 [0.324, 0.368] |
| Proposed         | 0.561 [0.535, 0.586] | 0.102 [0.092, 0.112] | 0.337 [0.315, 0.361] |
| *Random training replacement (reference)* | 0.531 [0.508, 0.553] | 0.138 [0.126, 0.150] | 0.331 [0.311, 0.352] |

**5 frozen seed models** (mean ± std of the per-model mean CMC, ddof = 1):

| **Intervention** | **Text CMC** | **Audio CMC** | **Visual CMC** |
|------------------|--------------|---------------|----------------|
| Zero             | +0.159 ± 0.015 | +0.071 ± 0.029 | +0.236 ± 0.129 |
| Mean             | +0.134 ± 0.008 | +0.007 ± 0.003 | +0.052 ± 0.007 |
| Noise            | +0.029 ± 0.007 | +0.007 ± 0.002 | +0.015 ± 0.006 |
| Proposed         | +0.255 ± 0.014 | +0.011 ± 0.002 | +0.106 ± 0.006 |
| *Random training replacement (reference)* | +0.211 ± 0.012 | +0.006 ± 0.004 | +0.089 ± 0.008 |

## Notes

- **Definitions** (pre-registered in `distribution_preserving_counterfactual_msa/analysis/CMC_SPEC.md`, commit
  `2bfd823`, before any P19 result). CMC_m = L(y, ŷ_CF,m) − L(y, ŷ), where L(y, ŷ) = |clip(ŷ, −1, 1) − clip(y, −1, 1)|
  is the per-sample absolute error of the study's evaluation MAE, y is the CH-SIMS multimodal label, ŷ is the frozen
  baseline's prediction on the original sample and ŷ_CF,m its prediction with modality m's raw pooled representation
  replaced (the other two unchanged). A **counterfactual contribution estimate**, not a causal effect.
- **Normalization.** C_m(x) = |CMC_m(x)| / Σ_k |CMC_k(x)|, computed per test row within one intervention. It removes
  the overall strength of the intervention, so modality profiles can be compared across interventions, and it gives
  the non-negative, sum-to-1 importance that P23's Weight–Contribution Gap needs. The absolute value counts a modality
  whose replacement reduces the error as one the prediction depends on. C is undefined when all three CMC are exactly
  0. This happens only when the original prediction lies beyond ±1 and stays clipped. Those rows are left out:
  noise 21 (medium), 25 (mild), 15 (severe); random 1; none for zero, mean or proposed.
- **"Noise" is the medium severity** (s = 1.0 × training std), the reference severity of Table 3 and G1. Mild:
  +0.008 / −0.001 / +0.005. Severe: +0.111 / +0.007 / +0.062 (text / audio / visual raw CMC; CIs in the P19 report).
- **Rows and uncertainty.** All 457 test rows for every cell. 95% percentile CIs from 1,000 paired bootstrap resamples
  of test rows, the same rows for every cell (`derive_seed(0, "bootstrap", "P19")`). Primary model = frozen seed 0.
- **Random training replacement** (CANDIDATE_SPEC §7) is a reference, not one of the compared interventions.
- **Mean raw CMC of zero, mean and noise equals the "MAE change" of Table 3** (P10–P12; same loss, rows and model).
  The run asserts this to within 1e-6.
- **Reading the table.** A larger CMC is not by itself better or worse. It only says that the intervention moved the
  prediction further from the label. Whether one intervention's CMC is the more valid modality attribution is what
  RQ3 (P20, stability) and RQ4 (P25, corruption sensitivity) test.
- **Proposed vs random** (paired, descriptive): text +0.035 [−0.012, +0.079], audio +0.003 [−0.006, +0.012], visual
  +0.018 [−0.009, +0.044]. None is significant. Other paired differences are in the P19 report.
