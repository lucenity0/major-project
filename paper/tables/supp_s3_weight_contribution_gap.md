# Supplementary S3 — Learned weight vs contribution

**Purpose:** Gating/attention weights vs CMC

**Filled by:** P21, P22, P23 · **Source:** problem statement §6 Experiment 12

Values are copied from the owning prompt's `results/` output. Format: mean ± std (seeds) or estimate [95% CI]. Leave a cell as `—` if not applicable and explain below.

| **Model** | **Intervention** | **Spearman ↑** | **Kendall ↑** | **WCG ↓** |
|-----------|------------------|----------------|---------------|-----------|
| Gating    | Zero             |                |               |           |
| Gating    | Mean             |                |               |           |
| Gating    | Noise            |                |               |           |
| Gating    | Proposed         |                |               |           |
| Attention | Zero             |                |               |           |
| Attention | Mean             |                |               |           |
| Attention | Noise            |                |               |           |
| Attention | Proposed         |                |               |           |

## Notes

_Definitions, normalizations and caveats go here._

### Gating model (P21)

- **The cells above are empty on purpose.** Spearman, Kendall and WCG compare the learned weights with normalized CMC,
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

- **The cells above are empty on purpose.** P23 computes them. P22 supplies the attention rows' weights α_m, in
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
