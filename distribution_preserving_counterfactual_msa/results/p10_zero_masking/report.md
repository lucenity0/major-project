# P10 — Zero masking: report

Intervention `zero` as defined in `interventions/CONVENTIONAL_SPEC.md`, applied to one modality at a time on all 457 test rows; the frozen baseline is not retrained. Run `logs/p10_zero_masking/zero_20261005T164727Z_seed0`, commit `903409159c4b`. Prediction changes only — not causal effects and not yet contribution estimates (SR4).

| Modality | Condition | Prediction shift, primary [95% CI] | MAE change, primary [95% CI] | MAE original → intervened | Prediction shift, 5 seeds | MAE change, 5 seeds |
|---|---|---|---|---|---|---|
| text | zero | 0.4099 [0.3853, 0.4375] | +0.1579 [+0.1225, +0.1942] | 0.3920 → 0.5498 | 0.4186 ± 0.0224 | +0.1585 ± 0.0155 |
| audio | zero | 0.4424 [0.4313, 0.4528] | +0.0903 [+0.0557, +0.1207] | 0.3920 → 0.4822 | 0.4220 ± 0.0739 | +0.0705 ± 0.0294 |
| visual | zero | 1.5429 [1.5170, 1.5708] | +0.4053 [+0.3383, +0.4719] | 0.3920 → 0.7972 | 0.7669 ± 0.4530 | +0.2359 ± 0.1290 |

Prediction shift = mean |ŷ' − ŷ|; MAE change = MAE(ŷ') − MAE(ŷ) (MMSA MAE, clipped). Primary model = frozen seed 0; CI = 1000 bootstrap resamples of test rows. Per-sample predictions of all frozen models: `predictions.csv`.

## Intervention metadata

```json
{
  "replacement": "zero vector in raw pooled space"
}
```
