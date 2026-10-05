# P06 — Train audio-only baseline: report

Input `audio` (33-d z-scored pooled features), target = multimodal label M. Run `logs/p06_audio_baseline/train_20261005T161620Z_seed0`, commit `142765165c40`, device cuda. Rows: train 1367, valid 455, test 457.

## Final result (selected configuration, 5 seeds; test evaluated once, after selection)

| Split | MAE ↓ | Pearson ↑ | Acc-2 | F1 |
|---|---|---|---|---|
| Validation | 0.5676 ± 0.0040 | 0.1552 ± 0.0274 | 0.6589 ± 0.0138 | 0.6027 ± 0.0129 |
| Test | 0.5569 ± 0.0030 | 0.1836 ± 0.0168 | 0.6446 ± 0.0096 | 0.6078 ± 0.0123 |
| Test 95% CI (bootstrap, seed mean) | [0.5181, 0.5950] | [0.0918, 0.2740] | [0.6044, 0.6814] | [0.5603, 0.6507] |

Selected configuration (validation only): hidden 64, dropout 0.3, lr 0.001 (best epochs per seed: [8, 35, 40, 42, 18]).

## Grid (validation MAE, mean ± std over seeds)

| Config | Hidden | Dropout | LR | Val MAE |
|---:|---:|---:|---:|---|
| 0 | 64 | 0.0 | 0.001 | 0.5743 ± 0.0051 |
| 1 | 64 | 0.0 | 0.0001 | 0.5742 ± 0.0040 |
| 2 | 64 | 0.3 | 0.001 | 0.5676 ± 0.0040 **(selected)** |
| 3 | 64 | 0.3 | 0.0001 | 0.5707 ± 0.0043 |
| 4 | 128 | 0.0 | 0.001 | 0.5772 ± 0.0049 |
| 5 | 128 | 0.0 | 0.0001 | 0.5776 ± 0.0053 |
| 6 | 128 | 0.3 | 0.001 | 0.5718 ± 0.0042 |
| 7 | 128 | 0.3 | 0.0001 | 0.5736 ± 0.0044 |
| 8 | 256 | 0.0 | 0.001 | 0.5787 ± 0.0031 |
| 9 | 256 | 0.0 | 0.0001 | 0.5800 ± 0.0027 |
| 10 | 256 | 0.3 | 0.001 | 0.5720 ± 0.0038 |
| 11 | 256 | 0.3 | 0.0001 | 0.5746 ± 0.0031 |

Metrics follow the MMSA CH-SIMS convention (clip to [-1, 1]; Acc-2 classes [-1, 0] vs (0, 1]; weighted F1). CI: 1,000 bootstrap resamples of the test samples, metric averaged over the 5 seed models.

## Files

- `results.json`, `grid_validation.csv`, `predictions.csv` (ids and predictions only), `checkpoints/seed<k>.pt` (SHA-256 in `results.json`)
