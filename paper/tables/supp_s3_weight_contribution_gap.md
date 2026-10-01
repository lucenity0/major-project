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
