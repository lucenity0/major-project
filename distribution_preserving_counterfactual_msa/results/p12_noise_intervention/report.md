# P12 — Noise intervention: report

Intervention `noise` as defined in `interventions/CONVENTIONAL_SPEC.md`, applied to one modality at a time on all 457 test rows; the frozen baseline is not retrained. Run `logs/p12_noise_intervention/noise_20261005T165233Z_seed0`, commit `024166497680`. Prediction changes only — not causal effects and not yet contribution estimates (SR4).

| Modality | Condition | Prediction shift, primary [95% CI] | MAE change, primary [95% CI] | MAE original → intervened | Prediction shift, 5 seeds | MAE change, 5 seeds |
|---|---|---|---|---|---|---|
| text | mild | 0.1017 [0.0947, 0.1091] | +0.0079 [-0.0028, +0.0186] | 0.3920 → 0.3998 | 0.1027 ± 0.0083 | +0.0030 ± 0.0043 |
| text | medium | 0.2016 [0.1875, 0.2154] | +0.0293 [+0.0111, +0.0492] | 0.3920 → 0.4213 | 0.1969 ± 0.0159 | +0.0287 ± 0.0071 |
| text | severe | 0.3994 [0.3703, 0.4263] | +0.1113 [+0.0780, +0.1436] | 0.3920 → 0.5033 | 0.3928 ± 0.0368 | +0.0972 ± 0.0150 |
| audio | mild | 0.0262 [0.0244, 0.0281] | -0.0010 [-0.0039, +0.0018] | 0.3920 → 0.3909 | 0.0273 ± 0.0038 | -0.0010 ± 0.0006 |
| audio | medium | 0.0488 [0.0456, 0.0520] | +0.0092 [+0.0040, +0.0141] | 0.3920 → 0.4012 | 0.0488 ± 0.0072 | +0.0069 ± 0.0022 |
| audio | severe | 0.0958 [0.0897, 0.1030] | +0.0072 [-0.0032, +0.0176] | 0.3920 → 0.3992 | 0.0985 ± 0.0133 | +0.0099 ± 0.0038 |
| visual | mild | 0.0619 [0.0575, 0.0660] | +0.0052 [-0.0015, +0.0120] | 0.3920 → 0.3972 | 0.0638 ± 0.0034 | +0.0048 ± 0.0019 |
| visual | medium | 0.1168 [0.1077, 0.1250] | +0.0168 [+0.0044, +0.0285] | 0.3920 → 0.4087 | 0.1199 ± 0.0078 | +0.0151 ± 0.0058 |
| visual | severe | 0.2420 [0.2244, 0.2579] | +0.0621 [+0.0398, +0.0841] | 0.3920 → 0.4541 | 0.2501 ± 0.0094 | +0.0546 ± 0.0064 |

Prediction shift = mean |ŷ' − ŷ|; MAE change = MAE(ŷ') − MAE(ŷ) (MMSA MAE, clipped). Primary model = frozen seed 0; CI = 1000 bootstrap resamples of test rows. Per-sample predictions of all frozen models: `predictions.csv`.

## Intervention metadata

```json
{
  "scale_rule": "s x training std per dimension (features/normalization_train.json)",
  "conditions": [
    {
      "modality": "text",
      "severity": "mild",
      "s": 0.5,
      "rng_seed": 2130464888,
      "noise_std_range": [
        0.10055891619245967,
        0.7753851576057911
      ],
      "noise_std_mean": 0.14810603410704296
    },
    {
      "modality": "text",
      "severity": "medium",
      "s": 1.0,
      "rng_seed": 695250306,
      "noise_std_range": [
        0.20111783238491934,
        1.5507703152115822
      ],
      "noise_std_mean": 0.2962120682140859
    },
    {
      "modality": "text",
      "severity": "severe",
      "s": 2.0,
      "rng_seed": 2733145138,
      "noise_std_range": [
        0.4022356647698387,
        3.1015406304231643
      ],
      "noise_std_mean": 0.5924241364281718
    },
    {
      "modality": "audio",
      "severity": "mild",
      "s": 0.5,
      "rng_seed": 2601577935,
      "noise_std_range": [
        0.01726253110226681,
        44.67079232197851
      ],
      "noise_std_mean": 4.11949294990344
    },
    {
      "modality": "audio",
      "severity": "medium",
      "s": 1.0,
      "rng_seed": 134453247,
      "noise_std_range": [
        0.03452506220453362,
        89.34158464395702
      ],
      "noise_std_mean": 8.23898589980688
    },
    {
      "modality": "audio",
      "severity": "severe",
      "s": 2.0,
      "rng_seed": 2978846523,
      "noise_std_range": [
        0.06905012440906724,
        178.68316928791404
      ],
      "noise_std_mean": 16.47797179961376
    },
    {
      "modality": "visual",
      "severity": "mild",
      "s": 0.5,
      "rng_seed": 2549189498,
      "noise_std_range": [
        0.01579124711073467,
        21.33521599813848
      ],
      "noise_std_mean": 9.297559256565822
    },
    {
      "modality": "visual",
      "severity": "medium",
      "s": 1.0,
      "rng_seed": 171868008,
      "noise_std_range": [
        0.03158249422146934,
        42.67043199627696
      ],
      "noise_std_mean": 18.595118513131645
    },
    {
      "modality": "visual",
      "severity": "severe",
      "s": 2.0,
      "rng_seed": 809372882,
      "noise_std_range": [
        0.06316498844293868,
        85.34086399255392
      ],
      "noise_std_mean": 37.19023702626329
    }
  ]
}
```
