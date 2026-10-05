# P07 — Train visual-only baseline: report

Input `visual` (706-d z-scored pooled features), target = multimodal label M. Run `logs/p07_visual_baseline/train_20261005T162456Z_seed0`, commit `aab9987b7dfa`, device cuda. Rows: train 1367, valid 455, test 457.

## Final result (selected configuration, 5 seeds; test evaluated once, after selection)

| Split | MAE ↓ | Pearson ↑ | Acc-2 | F1 |
|---|---|---|---|---|
| Validation | 0.4971 ± 0.0021 | 0.4661 ± 0.0089 | 0.7442 ± 0.0111 | 0.7384 ± 0.0136 |
| Test | 0.5094 ± 0.0038 | 0.4678 ± 0.0058 | 0.7593 ± 0.0106 | 0.7520 ± 0.0127 |
| Test 95% CI (bootstrap, seed mean) | [0.4763, 0.5414] | [0.3965, 0.5347] | [0.7234, 0.7926] | [0.7142, 0.7876] |

Selected configuration (validation only): hidden 64, dropout 0.3, lr 0.001 (best epochs per seed: [11, 26, 22, 50, 50]).

## Grid (validation MAE, mean ± std over seeds)

| Config | Hidden | Dropout | LR | Val MAE |
|---:|---:|---:|---:|---|
| 0 | 64 | 0.0 | 0.001 | 0.5046 ± 0.0027 |
| 1 | 64 | 0.0 | 0.0001 | 0.5031 ± 0.0058 |
| 2 | 64 | 0.3 | 0.001 | 0.4971 ± 0.0021 **(selected)** |
| 3 | 64 | 0.3 | 0.0001 | 0.4990 ± 0.0012 |
| 4 | 128 | 0.0 | 0.001 | 0.4990 ± 0.0028 |
| 5 | 128 | 0.0 | 0.0001 | 0.5049 ± 0.0050 |
| 6 | 128 | 0.3 | 0.001 | 0.4996 ± 0.0029 |
| 7 | 128 | 0.3 | 0.0001 | 0.4989 ± 0.0029 |
| 8 | 256 | 0.0 | 0.001 | 0.5035 ± 0.0021 |
| 9 | 256 | 0.0 | 0.0001 | 0.5058 ± 0.0042 |
| 10 | 256 | 0.3 | 0.001 | 0.5031 ± 0.0015 |
| 11 | 256 | 0.3 | 0.0001 | 0.5013 ± 0.0019 |

Metrics follow the MMSA CH-SIMS convention (clip to [-1, 1]; Acc-2 classes [-1, 0] vs (0, 1]; weighted F1). CI: 1,000 bootstrap resamples of the test samples, metric averaged over the 5 seed models.

## Files

- `results.json`, `grid_validation.csv`, `predictions.csv` (ids and predictions only), `checkpoints/seed<k>.pt` (SHA-256 in `results.json`)
