# P11 — Mean replacement: report

Intervention `mean` as defined in `interventions/CONVENTIONAL_SPEC.md`, applied to one modality at a time on all 457 test rows; the frozen baseline is not retrained. Run `logs/p11_mean_replacement/mean_20261005T165010Z_seed0`, commit `c59391ed252b`. Prediction changes only — not causal effects and not yet contribution estimates (SR4).

| Modality | Condition | Prediction shift, primary [95% CI] | MAE change, primary [95% CI] | MAE original → intervened | Prediction shift, 5 seeds | MAE change, 5 seeds |
|---|---|---|---|---|---|---|
| text | train_mean | 0.3746 [0.3494, 0.3997] | +0.1385 [+0.1026, +0.1726] | 0.3920 → 0.5305 | 0.3775 ± 0.0155 | +0.1343 ± 0.0077 |
| audio | train_mean | 0.0615 [0.0569, 0.0662] | +0.0069 [+0.0004, +0.0133] | 0.3920 → 0.3989 | 0.0603 ± 0.0079 | +0.0075 ± 0.0025 |
| visual | train_mean | 0.1995 [0.1847, 0.2143] | +0.0482 [+0.0278, +0.0698] | 0.3920 → 0.4401 | 0.2156 ± 0.0153 | +0.0524 ± 0.0074 |

Prediction shift = mean |ŷ' − ŷ|; MAE change = MAE(ŷ') − MAE(ŷ) (MMSA MAE, clipped). Primary model = frozen seed 0; CI = 1000 bootstrap resamples of test rows. Per-sample predictions of all frozen models: `predictions.csv`.

## Intervention metadata

```json
{
  "train_means": {
    "path": "results/p11_mean_replacement/train_means.json",
    "sha256": "ec8b6106d4abdaa571fb8cac6f6be83ebf6b2a355fd99ee53b9894b368c35447",
    "rows": 1367,
    "dims": {
      "text": 768,
      "audio": 33,
      "visual": 706
    },
    "matches_frozen_normalization_mean": true
  }
}
```
