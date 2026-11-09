# Table 2 — Baseline performance

**Purpose:** Unimodal and multimodal performance

**Filled by:** P05, P06, P07, P08 · **Source:** problem statement §6 Experiment 3, Experiment 4

Values are copied from the owning prompt's `results/` output. Format: mean ± std (seeds) or estimate [95% CI]. Leave a cell as `—` if not applicable and explain below.

## Experiment 3 — Unimodal Baselines

| **Model** | **MAE ↓** | **Pearson ↑** | **CI** | **Seed Std** |
|-----------|-----------|---------------|--------|--------------|
| Text      | 0.450 ± 0.005 | 0.573 ± 0.011 | MAE [0.420, 0.482]; r [0.505, 0.630] | MAE 0.005; r 0.011 |
| Audio     | 0.557 ± 0.003 | 0.184 ± 0.017 | MAE [0.518, 0.595]; r [0.092, 0.274] | MAE 0.003; r 0.017 |
| Visual    | 0.509 ± 0.004 | 0.468 ± 0.006 | MAE [0.476, 0.541]; r [0.397, 0.535] | MAE 0.004; r 0.006 |

## Experiment 4 — Multimodal Concatenation

| **Model** | **MAE ↓** | **Pearson ↑** | **Acc-2** | **F1** |
|-----------|-----------|---------------|-----------|--------|
| Text      | 0.450 ± 0.005 | 0.573 ± 0.011 | 0.754 ± 0.006 | 0.756 ± 0.007 |
| Audio     | 0.557 ± 0.003 | 0.184 ± 0.017 | 0.645 ± 0.010 | 0.608 ± 0.012 |
| Visual    | 0.509 ± 0.004 | 0.468 ± 0.006 | 0.759 ± 0.011 | 0.752 ± 0.013 |
| T+A+V     | 0.399 ± 0.004 | 0.668 ± 0.008 | 0.804 ± 0.012 | 0.805 ± 0.012 |

Corrected in P30 (2026-11-09): text Acc-2 std was shown as 0.007. The stored value is 0.00649 (`distribution_preserving_counterfactual_msa/results/p05_text_baseline/results.json`, test acc2 std over seeds 0–4), which rounds to 0.006. Only the rounding of this one cell changed.

## Notes

- **Format:** test-set mean ± std over the 5 seeds (0–4) of the configuration selected on validation MAE. CI = 95%
  bootstrap interval (1,000 resamples of test samples) of the seed-averaged metric. Seed Std = std of the per-seed
  test metric.
- **Target:** the CH-SIMS multimodal label M for every model, unimodal ones included, so all rows predict the same
  quantity. The unimodal labels are kept as semantic supervision for P17.
- **Metrics:** the MMSA CH-SIMS convention. Predictions and labels are clipped to [−1, 1]; Acc-2 compares [−1, 0]
  with (0, 1]; F1 is weighted.
- **Test rows:** 457, i.e. all test samples. Training and validation use 1,367 / 455 rows after the supervisor-decided
  exclusions (issue #3).
- **Inputs:** z-scored mean-pooled P03 features. The head is one hidden layer (Linear → ReLU → Dropout → Linear),
  trained with L1 loss and early stopping on validation MAE. The grid (hidden 64/128/256, dropout 0/0.3,
  lr 1e-3/1e-4) is selected on validation only.
- **Selected configurations:**
  - Text: hidden 64, dropout 0.3, lr 1e-4.
  - Audio: hidden 64, dropout 0.3, lr 1e-3.
  - Visual: hidden 64, dropout 0.3, lr 1e-3.
  - T+A+V (plain concatenation, 1,507-d): hidden 64, dropout 0.3, lr 1e-3. Its test 95% CI is MAE [0.370, 0.425], r [0.617, 0.715], Acc-2 [0.771, 0.836], F1 [0.771, 0.838].
