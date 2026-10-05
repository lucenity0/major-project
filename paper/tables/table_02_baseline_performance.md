# Table 2 — Baseline performance

**Purpose:** Unimodal and multimodal performance

**Filled by:** P05, P06, P07, P08 · **Source:** problem statement §6 Experiment 3, Experiment 4

Values are copied from the owning prompt's `results/` output. Format: mean ± std (seeds) or estimate [95% CI]. Leave a cell as `—` if not applicable and explain below.

## Experiment 3 — Unimodal Baselines

| **Model** | **MAE ↓** | **Pearson ↑** | **CI** | **Seed Std** |
|-----------|-----------|---------------|--------|--------------|
| Text      | 0.450 ± 0.005 | 0.573 ± 0.011 | MAE [0.420, 0.482]; r [0.505, 0.630] | MAE 0.005; r 0.011 |
| Audio     |           |               |        |              |
| Visual    |           |               |        |              |

## Experiment 4 — Multimodal Concatenation

| **Model** | **MAE ↓** | **Pearson ↑** | **Acc-2** | **F1** |
|-----------|-----------|---------------|-----------|--------|
| Text      | 0.450 ± 0.005 | 0.573 ± 0.011 | 0.754 ± 0.007 | 0.756 ± 0.007 |
| Audio     |           |               |           |        |
| Visual    |           |               |           |        |
| T+A+V     |           |               |           |        |

## Notes

_Definitions, normalizations and caveats go here._
