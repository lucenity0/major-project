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
