# Supplementary S3 — Learned weight vs contribution

**Purpose:** Gating/attention weights vs CMC

**Filled by:** P21, P22, P23 (all cells: P23) · **Source:** problem statement §6 Experiment 12

Values are copied from the owning prompt's `results/` output. Format: mean ± std (seeds) or estimate [95% CI]. Leave a cell as `—` if not applicable and explain below.

| **Model** | **Intervention** | **Spearman ↑** | **Kendall ↑** | **Ranking agreement ↑** | **WCG ↓** |
|-----------|------------------|----------------|---------------|-------------------------|-----------|
| Gating    | Zero             | +0.189 [+0.123, +0.253] | +0.181 [+0.122, +0.239] | 0.584 [0.554, 0.613] | 0.193 [0.183, 0.201] |
| Gating    | Mean             | +0.252 [+0.196, +0.307] | +0.224 [+0.172, +0.274] | 0.602 [0.577, 0.627] | 0.210 [0.201, 0.219] |
| Gating    | Noise            | +0.282 [+0.220, +0.342] | +0.252 [+0.197, +0.306] | 0.613 [0.587, 0.640] | 0.197 [0.187, 0.207] |
| Gating    | Proposed         | +0.179 [+0.118, +0.247] | +0.156 [+0.099, +0.216] | 0.570 [0.542, 0.598] | 0.231 [0.222, 0.240] |
| *Gating*  | *Random training (reference)* | +0.212 [+0.148, +0.276] | +0.194 [+0.137, +0.252] | 0.589 [0.561, 0.619] | 0.220 [0.211, 0.230] |
| Attention | Zero             | +0.281 [+0.222, +0.343] | +0.258 [+0.202, +0.314] | 0.621 [0.594, 0.649] | 0.198 [0.190, 0.206] |
| Attention | Mean             | +0.351 [+0.293, +0.408] | +0.309 [+0.255, +0.363] | 0.651 [0.625, 0.676] | 0.208 [0.200, 0.216] |
| Attention | Noise            | +0.315 [+0.254, +0.380] | +0.279 [+0.223, +0.340] | 0.633 [0.605, 0.664] | 0.186 [0.177, 0.194] |
| Attention | Proposed         | +0.335 [+0.278, +0.397] | +0.309 [+0.256, +0.364] | 0.651 [0.625, 0.679] | 0.225 [0.217, 0.234] |
| *Attention* | *Random training (reference)* | +0.291 [+0.230, +0.357] | +0.271 [+0.214, +0.328] | 0.632 [0.604, 0.661] | 0.219 [0.211, 0.228] |

Filled by P23. Each model's weights against **its own** normalized CMC (the primary comparison, chosen before any
computation). Primary model (seed 0), mean over the 457 test rows [95% CI, 1,000 paired bootstrap resamples]. Noise =
medium severity. Spearman, Kendall and ranking agreement compare the per-row order of the three modalities (chance:
0, 0, 0.5). WCG = (1/3) Σ_m |w_m − C_m| per row (0 = identical profiles, maximum 2/3). The ranking-agreement column
is added to the skeleton because Prompt 23 asks for it.

**5 seed models** (mean ± std of the per-model means; seed k's weights against seed k's own CMC):

| Model | Intervention | Spearman | Kendall | Ranking agreement | WCG |
|---|---|---|---|---|---|
| Gating | Zero | +0.204 ± 0.066 | +0.186 ± 0.058 | 0.582 ± 0.026 | 0.193 ± 0.020 |
| Gating | Mean | +0.250 ± 0.062 | +0.222 ± 0.054 | 0.604 ± 0.026 | 0.221 ± 0.011 |
| Gating | Noise | +0.237 ± 0.040 | +0.212 ± 0.035 | 0.597 ± 0.015 | 0.200 ± 0.002 |
| Gating | Proposed | +0.215 ± 0.041 | +0.192 ± 0.042 | 0.589 ± 0.021 | 0.235 ± 0.009 |
| *Gating* | *Random (reference)* | +0.195 ± 0.046 | +0.174 ± 0.039 | 0.580 ± 0.018 | 0.234 ± 0.008 |
| Attention | Zero | +0.336 ± 0.064 | +0.307 ± 0.061 | 0.646 ± 0.027 | 0.188 ± 0.009 |
| Attention | Mean | +0.367 ± 0.045 | +0.332 ± 0.040 | 0.657 ± 0.018 | 0.207 ± 0.010 |
| Attention | Noise | +0.330 ± 0.035 | +0.301 ± 0.032 | 0.642 ± 0.015 | 0.188 ± 0.005 |
| Attention | Proposed | +0.330 ± 0.033 | +0.298 ± 0.026 | 0.642 ± 0.012 | 0.220 ± 0.007 |
| *Attention* | *Random (reference)* | +0.278 ± 0.011 | +0.253 ± 0.017 | 0.619 ± 0.010 | 0.221 ± 0.006 |

**References for reading WCG and PA** (primary model; paired differences [95% CI]). Equal weights = the WCG of
(1/3, 1/3, 1/3) against the same C. Unpaired = the statistic with weights and contributions paired at random over all
row pairs (both marginals kept).

| Model | Intervention | WCG − equal weights | WCG − unpaired | PA − unpaired |
|---|---|---|---|---|
| Gating | Zero | −0.003 [−0.010, +0.005] | −0.025 [−0.031, −0.018] | +0.081 [+0.057, +0.106] |
| Gating | Mean | −0.017 [−0.025, −0.008] | −0.035 [−0.042, −0.027] | +0.103 [+0.079, +0.126] |
| Gating | Noise | −0.015 [−0.023, −0.007] | −0.036 [−0.043, −0.029] | +0.118 [+0.091, +0.141] |
| Gating | Proposed | −0.014 [−0.021, −0.007] | −0.027 [−0.034, −0.021] | +0.067 [+0.044, +0.090] |
| Attention | Zero | −0.017 [−0.022, −0.012] | −0.011 [−0.015, −0.007] | +0.057 [+0.033, +0.079] |
| Attention | Mean | −0.025 [−0.030, −0.020] | −0.013 [−0.018, −0.009] | +0.052 [+0.030, +0.074] |
| Attention | Noise | −0.019 [−0.024, −0.014] | −0.016 [−0.021, −0.012] | +0.077 [+0.050, +0.105] |
| Attention | Proposed | −0.021 [−0.027, −0.016] | −0.007 [−0.011, −0.004] | +0.038 [+0.018, +0.059] |

**Proposed − other interventions** (primary model, paired; descriptive. Closer agreement with learned weights is not
evidence of a more valid attribution):

| Model | Statistic | − zero | − mean | − noise | − random |
|---|---|---|---|---|---|
| Gating | WCG | +0.039 [+0.026, +0.052] | +0.021 [+0.011, +0.032] | +0.034 [+0.022, +0.047] | +0.011 [−0.001, +0.024] |
| Gating | Ranking agreement | −0.014 [−0.051, +0.021] | −0.033 [−0.063, −0.004] | −0.044 [−0.081, −0.010] | −0.020 [−0.052, +0.012] |
| Attention | WCG | +0.028 [+0.018, +0.038] | +0.017 [+0.008, +0.027] | +0.040 [+0.028, +0.052] | +0.006 [−0.005, +0.017] |
| Attention | Ranking agreement | +0.029 [−0.001, +0.061] | −0.000 [−0.030, +0.027] | +0.017 [−0.018, +0.051] | +0.018 [−0.011, +0.053] |

**Secondary: learned weights against the frozen baseline's CMC (P19)** (seed 0 against frozen seed 0; different
models, paired by seed number only):

| Model | Intervention | Spearman | Kendall | Ranking agreement | WCG |
|---|---|---|---|---|---|
| Gating | Zero | +0.029 [−0.033, +0.089] | +0.028 [−0.029, +0.082] | 0.466 [0.438, 0.492] | 0.210 [0.200, 0.221] |
| Gating | Mean | −0.020 [−0.082, +0.043] | −0.028 [−0.085, +0.031] | 0.482 [0.454, 0.511] | 0.254 [0.244, 0.264] |
| Gating | Noise | +0.079 [+0.016, +0.143] | +0.068 [+0.012, +0.125] | 0.526 [0.497, 0.554] | 0.226 [0.215, 0.237] |
| Gating | Proposed | +0.039 [−0.022, +0.102] | +0.028 [−0.028, +0.085] | 0.508 [0.478, 0.536] | 0.250 [0.240, 0.261] |
| Attention | Zero | +0.188 [+0.121, +0.249] | +0.179 [+0.117, +0.235] | 0.534 [0.503, 0.560] | 0.186 [0.176, 0.195] |
| Attention | Mean | +0.231 [+0.167, +0.298] | +0.209 [+0.152, +0.270] | 0.600 [0.572, 0.631] | 0.225 [0.217, 0.235] |
| Attention | Noise | +0.182 [+0.118, +0.245] | +0.160 [+0.106, +0.216] | 0.571 [0.543, 0.600] | 0.205 [0.195, 0.214] |
| Attention | Proposed | +0.262 [+0.203, +0.325] | +0.235 [+0.180, +0.290] | 0.611 [0.583, 0.638] | 0.231 [0.221, 0.241] |

## Notes

_Definitions, normalizations and caveats go here._

### Gating model (P21)

- **The cells above were filled by P23.** Spearman, Kendall and WCG compare the learned weights with normalized CMC,
  and P23 computes that comparison. P21 supplies the gating rows' weights w_m.
- **Model** (`distribution_preserving_counterfactual_msa/models/GATING_SPEC.md`, pre-registered in P21 commit
  `0350686` before any training):
  - per-modality encoder: h_m = tanh(W_m z_m)
  - weights: **w = softmax(W_g [z_T ; z_A ; z_V])**, one linear gate on the concatenated input
  - prediction: ŷ = Linear(Dropout(Σ_m w_m h_m)), trained with L1 on M only
  - nothing else: no reliability, uncertainty, trust, auxiliary loss, temperature or GNN
  - same features, splits, grid, seeds and validation-only selection as the frozen baseline
  - selected configuration: hidden 128, dropout 0.3, lr 1e-4
- **Normalization of w_m.** Per sample, w_m ∈ (0, 1) and w_T + w_A + w_V = 1. This is the same form as P19's
  C_m = |CMC_m| / Σ_k |CMC_k|. P23 documents how the two are paired.
- **Test performance (5 seeds), for reference only:** MAE 0.413 ± 0.009, Pearson 0.641 ± 0.015. The frozen baseline
  has 0.399 ± 0.004 and 0.668 ± 0.008.
- **Learned weights on the test rows (457; primary model, seed 0 [95% CI]):**

  | Modality | Mean w_m | Share of rows where it gets the largest weight |
  |---|---|---|
  | Text | 0.337 [0.326, 0.348] | 0.328 |
  | Audio | 0.323 [0.309, 0.335] | 0.324 |
  | Visual | 0.341 [0.328, 0.354] | 0.348 |

  - Normalised entropy 0.921 (1 = equal weights).
  - Two seed models pick the same top-weight modality on 0.544 of rows (chance ≈ 1/3).
- **Caveat for P23 (post-hoc diagnostic, not pre-registered):**
  - The near-uniform mean, the per-row spread and the entropy are already present at the gate's random
    initialisation.
  - Training changed individual rows' weights by 0.10–0.13 on average.
  - The trained weights still correlate r = −0.01 to 0.64 with the untrained gate's weights.
  - Source: `results/p21_gating_model/posthoc_gate_init.md`.
- **Wording.** Gate weights are the model's allocation of its fused representation. They are not counterfactual
  contribution estimates or causal effects. The S3 comparison is an agreement diagnostic (SR4).
- **Source:** `distribution_preserving_counterfactual_msa/results/p21_gating_model/` (`report.md`, `results.json`,
  `weights.csv`).

### Attention model (P22)

- **The cells above were filled by P23.** P22 supplies the attention rows' weights α_m, in
  `results/p22_attention_model/weights.csv`, under the same column names as the gating model's file.
- **Model** (`distribution_preserving_counterfactual_msa/models/ATTENTION_SPEC.md`, pre-registered in P22 commit
  `0450e65` before any training):
  - per-modality encoder: h_m = tanh(W_m z_m), the same as the gating model
  - scores: e_m = q^T tanh(W_a h_m + b_a), **one additive-attention scorer shared by the three modalities**, so each
    score depends only on its own modality's encoding
  - weights: **α = softmax(e_T, e_A, e_V)**
  - prediction: ŷ = Linear(Dropout(Σ_m α_m h_m)), trained with L1 on M only
  - nothing else: no reliability, uncertainty, trust, auxiliary loss, temperature, multi-head or cross-modal attention
    or GNN
  - same features, splits, grid, seeds and validation-only selection as the frozen baseline and the gating model
  - selected configuration: hidden 256, dropout 0.3, lr 1e-4
- **Normalization of α_m.** Per sample, α_m ∈ (0, 1) and α_T + α_A + α_V = 1, the same form as the gating weights and
  as P19's C_m = |CMC_m| / Σ_k |CMC_k|. P23 documents how they are paired.
- **Test performance (5 seeds), for reference only:** MAE 0.408 ± 0.005, Pearson 0.650 ± 0.009. The gating model has
  0.413 ± 0.009 and 0.641 ± 0.015; the frozen baseline 0.399 ± 0.004 and 0.668 ± 0.008.
- **Learned weights on the test rows (457; primary model, seed 0 [95% CI]):**

  | Modality | Mean α_m | Share of rows where it gets the largest weight |
  |---|---|---|
  | Text | 0.363 [0.355, 0.372] | 0.464 |
  | Audio | 0.283 [0.277, 0.289] | 0.103 |
  | Visual | 0.354 [0.348, 0.360] | 0.433 |

  - Normalised entropy 0.970 (1 = equal weights; gating 0.921). Every weight lies in [0.12, 0.69].
  - Two seed models pick the same top-weight modality on 0.662 of rows (gating 0.544; chance ≈ 1/3).
- **Caveats for P23 (both pre-registered in P22 and descriptive):**
  - Unlike the gate, the attention pattern was learned in training: the trained weights correlate only r = −0.11 to
    0.36 with the untrained model's, which are almost exactly uniform.
  - The attention and gating models choose the same top-weight modality on 0.498 ± 0.034 of test rows (5 same-seed
    pairs), so learned importance depends on the architecture.
  - α_m has a narrow range, while C_m can range from 0 to 1, so WCG may reflect that scale difference as well as
    disagreement.
- **Wording.** Attention weights are the model's allocation of its fused representation. They are not counterfactual
  contribution estimates, explanations or causal effects. The S3 comparison is an agreement diagnostic (SR4).
- **Source:** `distribution_preserving_counterfactual_msa/results/p22_attention_model/` (`report.md`, `results.json`,
  `weights.csv`).

### Weight–contribution comparison (P23)

- **Definitions:** pre-registered in `distribution_preserving_counterfactual_msa/analysis/WCG_SPEC.md` (commit
  `6cce348`, pushed 2026-11-04 06:10 UTC, before any P23 prediction or statistic).
- **Which CMC.** P21 and P22 left this open. Before any computation, Saanvi (after consulting a teammate) chose the
  model's **own** CMC as the primary comparison and the frozen baseline's P19 CMC as a secondary block.
  - Own CMC: P19's intervened inputs, unchanged, run through each frozen gating / attention seed model, with P19's
    loss and normalization.
  - The inputs are asserted to be P19's: the frozen baseline reproduces P19's stored predictions on them (max |Δ| 5e-8).
- **Normalization (Notes for this step).**
  - w_m is a softmax output. C_m = |CMC_m| / Σ_k |CMC_k| (P19). Both are per-sample compositions on the same simplex
    (non-negative, sum 1), so they are compared without any rescaling.
  - The ranking statistics are unaffected by the different spread of w (near 1/3) and C (0 to 1). WCG is affected,
    which is why the equal-weights and unpaired references are reported next to it.
- **Rows:** 457 test rows. Rows with C undefined (all three CMC = 0) are excluded from WCG and the ranking statistics:
  none for zero, mean or proposed; noise (medium) 12 (gating) and 6 (attention); random 1 and 3.
- **Reading.**
  - Per-row agreement between the learned weights and the model's own contributions is weak, but above chance and
    above the unpaired reference for every intervention and both models.
  - The learned weights are only slightly closer to C than equal weights are (by 0.003–0.025).
  - The proposed intervention has the largest WCG of the four interventions for both models. This is mostly because
    its contribution profile is the most concentrated (text ≈ 0.55–0.60, audio ≈ 0.10) while the weights stay near
    1/3: equal weights also have their largest WCG under the proposed intervention.
  - Against the frozen baseline's CMC, the gating weights agree at chance level.
- **Wording.** An agreement diagnostic only. A low WCG is not evidence of causal faithfulness, and learned weights are
  not ground truth for modality contribution (SR4).
- **Source:** `distribution_preserving_counterfactual_msa/results/p23_weight_contribution_gap/` (`report.md`,
  `wcg.json`, `wcg_table.csv`); F6 `weight_vs_contribution.png` and F7 `wcg_distribution.png` in
  `distribution_preserving_counterfactual_msa/figures/p23_weight_contribution_gap/`.
