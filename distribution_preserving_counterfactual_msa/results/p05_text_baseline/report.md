# P05 — Train text-only baseline: report

Input `text` (768-d z-scored pooled features), target = multimodal label M. Run `logs/p05_text_baseline/train_20261005T161004Z_seed0`, commit `d45e4fa5b563`, device cuda. Rows: train 1367, valid 455, test 457.

## Final result (selected configuration, 5 seeds; test evaluated once, after selection)

| Split | MAE ↓ | Pearson ↑ | Acc-2 | F1 |
|---|---|---|---|---|
| Validation | 0.4551 ± 0.0073 | 0.5633 ± 0.0147 | 0.7380 ± 0.0077 | 0.7453 ± 0.0074 |
| Test | 0.4496 ± 0.0052 | 0.5732 ± 0.0113 | 0.7536 ± 0.0065 | 0.7562 ± 0.0071 |
| Test 95% CI (bootstrap, seed mean) | [0.4203, 0.4821] | [0.5054, 0.6296] | [0.7177, 0.7873] | [0.7204, 0.7907] |

Selected configuration (validation only): hidden 64, dropout 0.3, lr 0.0001 (best epochs per seed: [18, 21, 26, 19, 17]).

## Grid (validation MAE, mean ± std over seeds)

| Config | Hidden | Dropout | LR | Val MAE |
|---:|---:|---:|---:|---|
| 0 | 64 | 0.0 | 0.001 | 0.4598 ± 0.0056 |
| 1 | 64 | 0.0 | 0.0001 | 0.4586 ± 0.0099 |
| 2 | 64 | 0.3 | 0.001 | 0.4567 ± 0.0022 |
| 3 | 64 | 0.3 | 0.0001 | 0.4551 ± 0.0073 **(selected)** |
| 4 | 128 | 0.0 | 0.001 | 0.4584 ± 0.0098 |
| 5 | 128 | 0.0 | 0.0001 | 0.4555 ± 0.0062 |
| 6 | 128 | 0.3 | 0.001 | 0.4578 ± 0.0064 |
| 7 | 128 | 0.3 | 0.0001 | 0.4552 ± 0.0071 |
| 8 | 256 | 0.0 | 0.001 | 0.4653 ± 0.0035 |
| 9 | 256 | 0.0 | 0.0001 | 0.4580 ± 0.0041 |
| 10 | 256 | 0.3 | 0.001 | 0.4566 ± 0.0038 |
| 11 | 256 | 0.3 | 0.0001 | 0.4584 ± 0.0059 |

Metrics follow the MMSA CH-SIMS convention (clip to [-1, 1]; Acc-2 classes [-1, 0] vs (0, 1]; weighted F1). CI: 1,000 bootstrap resamples of the test samples, metric averaged over the 5 seed models.

## Files

- `results.json`, `grid_validation.csv`, `predictions.csv` (ids and predictions only), `checkpoints/seed<k>.pt` (SHA-256 in `results.json`)
