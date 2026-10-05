# P03 — Build a fixed feature pipeline: report

Built by `experiments/p03_feature_pipeline.py` (run `logs/p03_feature_pipeline/build_20261005T155645Z_seed0`, commit `39fc23bc95a3`) exactly as specified in `features/FEATURE_SPEC.md`, which was committed before any array existed.

## Result table (Experiment 2)

| Modality | Dimension | Samples | Missing | Mean norm | Std norm |
|---|---:|---:|---:|---:|---:|
| Text | 768 | 2,281 | 0 | 16.48 | 0.65 |
| Audio | 33 | 2,281 | 0 | 331.38 | 81.95 |
| Visual | 706 | 2,281 | 0 | 2558.38 | 154.33 |

Norm = L2 norm of the raw pooled representation r_m (mean over valid steps), over all 2,281 samples. Missing = modality with no valid step (none in CH-SIMS).

## Pipeline

- Source: `data/raw/CH-SIMS/Processed/unaligned_39.pkl` (sha256 `c9e20c13ec0454d9…`, the published MMSA hash).
- Pooling: mean over valid steps (text: attention-mask tokens incl. [CLS]/[SEP]; audio/visual: first *_lengths frames).
- Visual dimensions dropped by the training-split rule (|value| > 1e6): [288, 289, 290] → 706 dims.
- Normalisation: per-dimension z-score with training statistics (1367 training rows after exclusions); stored in `features/normalization_train.json`.
- Usable rows after the supervisor-decided exclusions: {'train': 1367, 'valid': 455, 'test': 457}.
- Flags: visual_degenerate per split {'train': 14, 'valid': 11, 'test': 3}; texts at the 39-token limit: 31.

## Verification

| Modality | Train z: max abs(mean) | Train z: std range | normalize(raw) = z | Finite |
|---|---:|---|---|---|
| text | 2.3e-09 | 1.0000–1.0000 | True | True |
| audio | 1.3e-09 | 1.0000–1.0000 | True | True |
| visual | 1.5e-08 | 1.0000–1.0000 | True | True |

## Frozen artifacts (SHA-256)

| Array | Shape | SHA-256 |
|---|---|---|
| `features/text/ch_sims_text_raw.npy` | (2281, 768) float32 | `4afccf2b58912131cc45c4fa82b9a4e172fc94494338ede79af72e27a4f0380c` |
| `features/text/ch_sims_text_z.npy` | (2281, 768) float32 | `66e95ec499ed8bf2e19ff639ced12e81ce7a989d3442b38fbf3ce90b92e33371` |
| `features/audio/ch_sims_audio_raw.npy` | (2281, 33) float32 | `9ac86e889ce653b4583ad17c10a254df81068c4af2fb0ff7fb01952531caee73` |
| `features/audio/ch_sims_audio_z.npy` | (2281, 33) float32 | `58595089835b27b7711058389c265eb922d9f2eb54303ad8cc840ca7a0fd6a03` |
| `features/visual/ch_sims_visual_raw.npy` | (2281, 706) float32 | `e259f26996e3ac5607d8fa05d868ba1baed3a5e4169e27b515ffbf154df9b83e` |
| `features/visual/ch_sims_visual_z.npy` | (2281, 706) float32 | `a41be3141b5a9f3a515a8fdec9d8a39a3aa19a495e39ef556980ce7795d4f689` |
| `features/manifest.csv` | — | `fbaab9f28baac30db9e1fcd7d1d7da7cb36b32c9de23417f427bda4d33cdc81b` |
| `features/normalization_train.json` | — | `e2c824176c9370993e5ae90dfc7850b8b7da11d6bd69ecaf9e9cb498d8290130` |

Arrays are git-ignored; `common.features.load_pooled()` verifies these hashes on every load.
