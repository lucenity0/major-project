# Fixed feature pipeline (P03): specification

Committed before any P03 feature array exists. It is frozen for the rest of the study: every experiment from P04
on, including all intervention experiments, uses exactly this pipeline (protocol Prompt 3).

## 1. Source: the official pre-extracted CH-SIMS features

`data/raw/CH-SIMS/Processed/unaligned_39.pkl` (MMSA release, SHA-256
`c9e20c13ec0454d98bb9c1e520e490c75146bfa2dfeeea78d84de047dbdd442f`, checked in P01). Nothing is re-extracted
locally. This fits the laptop's compute budget, and the extractors are known:

| Modality | Extractor (CH-SIMS paper, Yu et al., ACL 2020, §3; verified where noted) | Frame-level dims | Sequence |
|---|---|---:|---|
| Text | Chinese BERT-base token vectors with start/end tokens. **Verified in P02 (I3):** the stored vectors equal `google-bert/bert-base-chinese` (revision `8f23c25`) last hidden states, cosine 1.0000 for all 2,281 samples. | 768 | ≤ 39 tokens |
| Audio | LibROSA, default parameters, 22,050 Hz: 1 log F0 + 20 MFCC + 12 CQT chroma. **Measured in P02 (I4):** 43.3 frames/s, consistent with LibROSA's default hop of 512 samples. | 33 | ≤ 400 frames |
| Visual | Frames at 30 Hz, MTCNN face detection, OpenFace 2.0: 68 landmarks, 17 action units, head pose, head orientation, eye gaze. | 709 | ≤ 55 frames |

## 2. Utterance-level representation

For each modality m, the raw pooled representation **r_m** is the mean over the valid time steps:
- text: the tokens with attention mask 1, including [CLS] and [SEP]
- audio: the first `audio_lengths` frames
- visual: the first `vision_lengths` frames

Pooling is computed in float64 and stored as float32.

## 3. Visual dimensions dropped

Visual dimensions are dropped if any valid frame of any **training** sample (after the committed exclusions) has
|value| > 1e6. On 2026-10-05 this rule selects dimensions **288, 289, 290**.

- **Why:** P01 found non-physical values (up to 2.8e7) in exactly these dimensions in 9.5% of samples, consistent with
  failed face tracking. In the affected training frames every other dimension stays in the normal range (max 332;
  normal frames max 591), and no valid frame is all-zero. Dropping the 3 dimensions therefore removes the defect
  without discarding frames or samples.
- **Result:** the visual representation has 706 dimensions. The rule is evaluated on the training split only and is
  then frozen.

## 4. Missing modality

CH-SIMS has no missing modality (P01). Should a modality ever have 0 valid steps, r_m is set to the training mean
of r_m and `missing_<m>` is set to 1 in the manifest. This never fires on CH-SIMS.

Samples whose visual sequence has ≤ 2 distinct frames despite length > 2 (P01's definition, 28 samples) are kept
and flagged `visual_degenerate=1`, so later prompts can report results with and without them. No imputation is done.

## 5. Normalisation

- **Statistics:** a per-dimension z-score with the mean μ_m and standard deviation σ_m of r_m, computed on the
  **training split after exclusions** (1,367 samples). Standard deviations below 1e-8 are set to 1.
- **Applied:** to every split as z_m = (r_m − μ_m) / σ_m.
- **Stored:** in `features/normalization_train.json`.

## 6. Contract for later prompts

- **Frozen-model input.** The frozen models (P05–P09) take the normalized z_m. Normalization counts as the model's
  fixed first layer.
- **Interventions act on raw r_m.** Interventions (P10–P14) act on the raw pooled representation r_m, before
  normalization. This keeps zero masking (r_m = 0) distinct from mean replacement (r_m = μ_m). If they operated on
  z_m, the two would coincide (both z_m = 0).
- **Train-only statistics.** Any train-only statistic uses `common.ch_sims.excluded_ids("train")`. Evaluation and
  analyses use `excluded_ids("eval")`.

## 7. Outputs

These are git-ignored arrays, with the SHA-256 of each recorded in `features/feature_spec.json`.

| Path | Contents |
|---|---|
| `features/text/ch_sims_text_raw.npy` | (2281, 768) raw pooled representation |
| `features/text/ch_sims_text_z.npy` | (2281, 768) normalized |
| `features/audio/ch_sims_audio_raw.npy`, `..._z.npy` | (2281, 33) |
| `features/visual/ch_sims_visual_raw.npy`, `..._z.npy` | (2281, 706) |
| `features/manifest.csv` (committed) | one row per sample, in the array row order (sorted by ID): split, video/clip ID, valid lengths, exclusion and degeneracy flags. Labels and transcripts are read from the release at load time and never copied into the repo. |
