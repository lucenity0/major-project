# P08 — Train simple multimodal baseline: report

Input `concat` (1507-d z-scored pooled features), target = multimodal label M. Run `logs/p08_multimodal_concat_baseline/train_20261005T163220Z_seed0`, commit `d085a1fc40c5`, device cuda. Rows: train 1367, valid 455, test 457.

## Final result (selected configuration, 5 seeds; test evaluated once, after selection)

| Split | MAE ↓ | Pearson ↑ | Acc-2 | F1 |
|---|---|---|---|---|
| Validation | 0.4129 ± 0.0032 | 0.6304 ± 0.0110 | 0.7596 ± 0.0114 | 0.7647 ± 0.0104 |
| Test | 0.3986 ± 0.0042 | 0.6682 ± 0.0078 | 0.8039 ± 0.0119 | 0.8050 ± 0.0118 |
| Test 95% CI (bootstrap, seed mean) | [0.3699, 0.4249] | [0.6171, 0.7151] | [0.7711, 0.8363] | [0.7710, 0.8378] |

Selected configuration (validation only): hidden 64, dropout 0.3, lr 0.001 (best epochs per seed: [11, 15, 4, 11, 14]).

## Grid (validation MAE, mean ± std over seeds)

| Config | Hidden | Dropout | LR | Val MAE |
|---:|---:|---:|---:|---|
| 0 | 64 | 0.0 | 0.001 | 0.4185 ± 0.0056 |
| 1 | 64 | 0.0 | 0.0001 | 0.4194 ± 0.0047 |
| 2 | 64 | 0.3 | 0.001 | 0.4129 ± 0.0032 **(selected)** |
| 3 | 64 | 0.3 | 0.0001 | 0.4165 ± 0.0026 |
| 4 | 128 | 0.0 | 0.001 | 0.4228 ± 0.0057 |
| 5 | 128 | 0.0 | 0.0001 | 0.4194 ± 0.0059 |
| 6 | 128 | 0.3 | 0.001 | 0.4150 ± 0.0033 |
| 7 | 128 | 0.3 | 0.0001 | 0.4183 ± 0.0050 |
| 8 | 256 | 0.0 | 0.001 | 0.4205 ± 0.0046 |
| 9 | 256 | 0.0 | 0.0001 | 0.4216 ± 0.0078 |
| 10 | 256 | 0.3 | 0.001 | 0.4164 ± 0.0053 |
| 11 | 256 | 0.3 | 0.0001 | 0.4199 ± 0.0057 |

Metrics follow the MMSA CH-SIMS convention (clip to [-1, 1]; Acc-2 classes [-1, 0] vs (0, 1]; weighted F1). CI: 1,000 bootstrap resamples of the test samples, metric averaged over the 5 seed models.

## Files

- `results.json`, `grid_validation.csv`, `predictions.csv` (ids and predictions only), `checkpoints/seed<k>.pt` (SHA-256 in `results.json`)
