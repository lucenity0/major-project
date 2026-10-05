# FROZEN — the multimodal baseline used by every intervention experiment

Frozen by P09 on 2026-10-05T16:41:24Z (run `freeze_20261005T164124Z_seed0`, commit `9306a1a9cd84`). **It is never retrained.** `models.frozen.FrozenBaseline.load()` asserts every SHA-256 below before use; machine-readable record: `frozen_baseline.json`.

## Model

- Plain concatenation [z_T ; z_A ; z_V] (1507-d) → Linear(64) → ReLU → Dropout(0.3) → Linear(1); target: multimodal label M.
- Configuration selected in P08 on validation only (P08: lowest mean validation MAE over seeds 0-4 (validation only)): hidden 64, dropout 0.3, lr 0.001.
- **Primary model: seed 0** (the study default seed fixed in P00); all seeds [0, 1, 2, 3, 4] are frozen for seed-stability analyses.
- Inference: CPU, float32; input = raw pooled r_m -> frozen z-score -> concat. Interventions act on the raw pooled r_m (`features/FEATURE_SPEC.md` §6).

## Frozen artifacts (SHA-256)

| Artifact | Path | SHA-256 |
|---|---|---|
| checkpoint seed0 (primary) | `results/p08_multimodal_concat_baseline/checkpoints/seed0.pt` | `70ca7c1499421662dea886f99303fd948d838c56831039b23e5e44630e77a411` |
| checkpoint seed1 | `results/p08_multimodal_concat_baseline/checkpoints/seed1.pt` | `a0d47a8abd995b66dcc396c306ca53cd0b6d540de5f84f442fd79c085b789772` |
| checkpoint seed2 | `results/p08_multimodal_concat_baseline/checkpoints/seed2.pt` | `4655ab2b342708fa8eb5d47bf46d4f79b55e97004dddacf0fece1fa10c0ecfc8` |
| checkpoint seed3 | `results/p08_multimodal_concat_baseline/checkpoints/seed3.pt` | `6b2554fbbda9a6e544a654a41b2bf167846b43342d720dc9f8eac405fe54d3f5` |
| checkpoint seed4 | `results/p08_multimodal_concat_baseline/checkpoints/seed4.pt` | `0f211ad64972a30b63c986849c8ddcf7536f74b589cbf45140d1e92c03d1ffda` |
| feature_spec | `features/feature_spec.json` | `ec2d81f0cc52267975772d48f9f1666a3f4f25ebcf3e1c679482a7049d049c92` |
| normalization | `features/normalization_train.json` | `e2c824176c9370993e5ae90dfc7850b8b7da11d6bd69ecaf9e9cb498d8290130` |
| manifest | `features/manifest.csv` | `fbaab9f28baac30db9e1fcd7d1d7da7cb36b32c9de23417f427bda4d33cdc81b` |
| exclusions | `data/splits/exclusions.csv` | `3f73fbfda85b445252e5c110fb9e3170c489c9c5f3ce1bf8c39474f1abc51782` |
| array_text_raw | `features/text/ch_sims_text_raw.npy` | `4afccf2b58912131cc45c4fa82b9a4e172fc94494338ede79af72e27a4f0380c` |
| array_text_z | `features/text/ch_sims_text_z.npy` | `66e95ec499ed8bf2e19ff639ced12e81ce7a989d3442b38fbf3ce90b92e33371` |
| array_audio_raw | `features/audio/ch_sims_audio_raw.npy` | `9ac86e889ce653b4583ad17c10a254df81068c4af2fb0ff7fb01952531caee73` |
| array_audio_z | `features/audio/ch_sims_audio_z.npy` | `58595089835b27b7711058389c265eb922d9f2eb54303ad8cc840ca7a0fd6a03` |
| array_visual_raw | `features/visual/ch_sims_visual_raw.npy` | `e259f26996e3ac5607d8fa05d868ba1baed3a5e4169e27b515ffbf154df9b83e` |
| array_visual_z | `features/visual/ch_sims_visual_z.npy` | `a41be3141b5a9f3a515a8fdec9d8a39a3aa19a495e39ef556980ce7795d4f689` |
| training config (P08 run) | `logs/p08_multimodal_concat_baseline/train_20261005T163220Z_seed0/config.yaml` | `0dde9e4bf0a02438c5dcd84cddd100a4ea76405208371241b5c76080519b3475` |
| evaluation script | `experiments/p09_freeze_baseline.py` | `d1154893888c17a5f3f4dd5d00b2baa0a59c74edb1ea55a21f714c562ca2ec10` |
| frozen loader | `models/frozen.py` | `bacaec5812bed72b2b03bb0e5a3e760042875877d8fb0bb9c8a89ef33a1ede80` |

## Reference performance (frozen loader, raw features, CPU)

| Split | Primary seed MAE / r / Acc-2 / F1 | 5 seeds MAE | 5 seeds r |
|---|---|---|---|
| valid | 0.4172 / 0.6270 / 0.7648 / 0.7700 | 0.4129 ± 0.0032 | 0.6304 ± 0.0110 |
| test | 0.3920 / 0.6801 / 0.8140 / 0.8149 | 0.3986 ± 0.0042 | 0.6682 ± 0.0078 |

The frozen models reproduce the P08 predictions (max |difference| 9.1e-07; CPU vs the original CUDA run). Reference predictions: `results/p09_freeze_baseline/frozen_reference_predictions.csv`.

## Usage

```python
from models.frozen import FrozenBaseline
model = FrozenBaseline.load()        # primary (seed 0), checksums asserted
yhat = model.predict_raw(r)          # r: dict of raw pooled representations per modality
```
