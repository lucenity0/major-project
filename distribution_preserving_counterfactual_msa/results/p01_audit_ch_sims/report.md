# P01 — Audit CH-SIMS: audit report

CH-SIMS v1 as released by MMSA, audited read-only by `experiments/p01_audit_ch_sims.py` (run `logs/p01_audit_ch_sims/audit_20261001T153642Z_seed0`, commit `25ff168102c4`).

## Result table (Experiment 1)

| Property | Result |
|---|---|
| Total samples | 2281 |
| Train | 1368 |
| Validation | 456 |
| Test | 457 |
| Text missing | 0 |
| Audio missing | 0 |
| Visual missing | 0 (but 216 samples have extreme values in 3 visual dimensions, see notes) |
| Duplicates | 0 duplicate IDs; 2 samples with identical T+A+V features; 0 identical raw clips; 6 repeated transcripts (12 samples) |
| Multimodal label range | [-1.0, 1.0], 11 values in steps of 0.2 |
| Text/Audio/Visual label ranges | [-1.0, 1.0] / [-1.0, 1.0] / [-1.0, 1.0], each in steps of 0.2 |

## Provenance

| File | Bytes | SHA-256 | Published SHA-256 matches | Unchanged after audit |
|---|---:|---|---|---|
| `label.csv` | 221,618 | `c7cdb97d9270b8cd975fd01cbf9b79e3526162be73634a50e0c622acdf16ae15` | — | yes |
| `Processed/unaligned_39.pkl` | 1,228,189,774 | `c9e20c13ec0454d98bb9c1e520e490c75146bfa2dfeeea78d84de047dbdd442f` | yes | yes |
| `Raw.zip` | 8,819,879,267 | `350095692dfbe434cf0908d4f6d1cfa076af85f34dbab06d5e9f150a17e50470` | — | yes |

Source: MMSA dataset release of CH-SIMS (v1), thuiar/MMSA README section "2. Datasets" — https://github.com/thuiar/MMSA/blob/master/README.md#2-datasets → Google Drive folder https://drive.google.com/drive/folders/1oplJ15kdS_OK0wHXycI8p77jnmwAHhbG · downloaded 2026-10-01.

## Splits

- Official splits from the release, used as is: train 1368, validation 456, test 457 (total 2281). `label.csv` agrees: {'train': 1368, 'valid': 456, 'test': 457} and its `mode` column matches the pkl split for 2281/2281 samples.
- Sample IDs are unique (duplicates: pkl 0, csv 0); no ID is in two splits ({'train&valid': 0, 'train&test': 0, 'valid&test': 0}). IDs only in csv: 0; only in pkl: 0.
- 60 source videos, 3–188 clips each (median 32). The official split is at clip level: 60 videos have clips in more than one split (58 in all three).

## Label columns of `label.csv` (file has no header row)

| Check | Agree | Disagree |
|---|---:|---:|
| label == pkl regression_labels | 2281 | 0 |
| label_T == pkl regression_labels_T | 2281 | 0 |
| label_A == pkl regression_labels_A | 2281 | 0 |
| label_V == pkl regression_labels_V | 2281 | 0 |
| text == pkl raw_text | 2281 | 0 |
| annotation == CLASS_NAMES[classification_labels] | 2281 | 0 |
| classification_labels == sign(multimodal label) | 2281 | 0 |

Inferred columns: `video_id, clip_id, text, label, label_T, label_A, label_V, annotation, mode`.

## Labels

| Label | Range | Values | Train mean ± std | Valid mean ± std | Test mean ± std |
|---|---|---:|---|---|---|
| multimodal (M) | [-1.0, 1.0] | 11 | -0.193 ± 0.691 | -0.194 ± 0.691 | -0.193 ± 0.692 |
| text (T) | [-1.0, 1.0] | 11 | -0.169 ± 0.621 | -0.120 ± 0.619 | -0.152 ± 0.623 |
| audio (A) | [-1.0, 1.0] | 11 | -0.206 ± 0.634 | -0.175 ± 0.641 | -0.170 ± 0.642 |
| visual (V) | [-1.0, 1.0] | 11 | -0.159 ± 0.718 | -0.143 ± 0.746 | -0.129 ± 0.732 |

| Split | Negative | Neutral | Positive |
|---|---:|---:|---:|
| train | 742 | 207 | 419 |
| valid | 248 | 69 | 139 |
| test | 248 | 69 | 140 |

Unimodal vs multimodal label (all splits, descriptive):

| Unimodal | Value differs from M | Sign differs from M | Pearson r with M |
|---|---:|---:|---:|
| text (T) | 1555 | 705 | 0.717 |
| audio (A) | 1352 | 504 | 0.845 |
| visual (V) | 1242 | 499 | 0.830 |

## Modalities (official pre-extracted features)

| Split | Modality | Shape | NaN / Inf samples | All-zero samples | Lengths (min–max, mean) | Notes |
|---|---|---|---|---|---|---|
| train | text | (1368, 39, 768) float32 | 0 / 0 | 0 | 4–39 tokens, 17.8 | 19 at the 39-token limit; 0 empty transcripts |
| train | audio | (1368, 400, 33) float64 | 0 / 0 | 0 | 34–400 frames, 158.8 | 0 zero-length; 0 longer than 400 frames; 0 with non-zero padding; 0 degenerate (0 with |value| > 1e6, 0 with ≤ 2 distinct frames) |
| train | visual | (1368, 55, 709) float64 | 0 / 0 | 0 | 1–55 frames, 22.2 | 0 zero-length; 0 longer than 55 frames; 0 with non-zero padding; 125 degenerate (125 with |value| > 1e6, 14 with ≤ 2 distinct frames) |
| valid | text | (456, 39, 768) float32 | 0 / 0 | 0 | 4–39 tokens, 17.6 | 4 at the 39-token limit; 0 empty transcripts |
| valid | audio | (456, 400, 33) float64 | 0 / 0 | 0 | 37–400 frames, 154.8 | 0 zero-length; 0 longer than 400 frames; 0 with non-zero padding; 0 degenerate (0 with |value| > 1e6, 0 with ≤ 2 distinct frames) |
| valid | visual | (456, 55, 709) float64 | 0 / 0 | 0 | 2–55 frames, 21.5 | 0 zero-length; 0 longer than 55 frames; 0 with non-zero padding; 53 degenerate (53 with |value| > 1e6, 11 with ≤ 2 distinct frames) |
| test | text | (457, 39, 768) float32 | 0 / 0 | 0 | 3–39 tokens, 17.8 | 8 at the 39-token limit; 0 empty transcripts |
| test | audio | (457, 400, 33) float64 | 0 / 0 | 0 | 43–400 frames, 157.3 | 0 zero-length; 0 longer than 400 frames; 0 with non-zero padding; 0 degenerate (0 with |value| > 1e6, 0 with ≤ 2 distinct frames) |
| test | visual | (457, 55, 709) float64 | 0 / 0 | 0 | 3–55 frames, 21.9 | 0 zero-length; 0 longer than 55 frames; 0 with non-zero padding; 38 degenerate (38 with |value| > 1e6, 3 with ≤ 2 distinct frames) |

## Missing values

- **text**: 0 — empty transcript, no tokens besides [CLS]/[SEP], or text features NaN/Inf/all-zero.
- **audio**: 0 — audio length 0, audio features NaN/Inf/all-zero, or raw clip missing / without an audio stream.
- **visual**: 0 — vision length 0, visual features NaN/Inf/all-zero, or raw clip missing / without a video stream.
- `label.csv` empty fields: {'video_id': 0, 'clip_id': 0, 'text': 0, 'label': 0, 'label_T': 0, 'label_A': 0, 'label_V': 0, 'annotation': 0, 'mode': 0}.

## Duplicates

- duplicate ids: 0
- identical transcripts: 6 groups, 12 samples, 2 groups spanning splits — video_0024$_$0116 (train) = video_0029$_$0024 (train); video_0046$_$0048 (valid) = video_0046$_$0050 (valid); video_0048$_$0014 (test) = video_0060$_$0041 (train); video_0049$_$0007 (test) = video_0049$_$0008 (train); video_0049$_$0011 (train) = video_0049$_$0012 (train); video_0053$_$0039 (train) = video_0054$_$0187 (train)
- identical text features: 6 groups, 12 samples, 2 groups spanning splits — video_0024$_$0116 (train) = video_0029$_$0024 (train); video_0046$_$0048 (valid) = video_0046$_$0050 (valid); video_0048$_$0014 (test) = video_0060$_$0041 (train); video_0049$_$0007 (test) = video_0049$_$0008 (train); video_0049$_$0011 (train) = video_0049$_$0012 (train); video_0053$_$0039 (train) = video_0054$_$0187 (train)
- identical audio features: 2 groups, 4 samples, 1 groups spanning splits — video_0049$_$0007 (test) = video_0049$_$0008 (train); video_0049$_$0011 (train) = video_0049$_$0012 (train)
- identical visual features: 5 groups, 10 samples, 3 groups spanning splits — video_0006$_$0008 (valid) = video_0056$_$0065 (train); video_0024$_$0026 (valid) = video_0040$_$0009 (train); video_0024$_$0068 (valid) = video_0056$_$0015 (valid); video_0049$_$0007 (test) = video_0049$_$0008 (train); video_0049$_$0011 (train) = video_0049$_$0012 (train)
- identical all three feature arrays: 2 groups, 4 samples, 1 groups spanning splits — video_0049$_$0007 (test) = video_0049$_$0008 (train); video_0049$_$0011 (train) = video_0049$_$0012 (train)
- identical raw clips: 0 groups, 0 samples, 0 groups spanning splits

Samples sharing feature arrays (nothing was removed; the official splits are kept as released):

| Identical | Sample | Split | Transcript | M / T / A / V | Same raw clip |
|---|---|---|---|---|---|
| text+audio+visual features | `video_0049$_$0011` | train | 我看啊，您和我妈一样，一点都不理解我 | -1.0 / -1.0 / -0.8 / -1.0 | no |
| text+audio+visual features | `video_0049$_$0012` | train | 我看啊，您和我妈一样，一点都不理解我 | -1.0 / -1.0 / -0.8 / -1.0 | no |
| text+audio+visual features | `video_0049$_$0007` | test | 我不愿意让他去吧就耍脾气，甭理他 | -0.8 / -1.0 / -0.6 / -0.8 | no |
| text+audio+visual features | `video_0049$_$0008` | train | 我不愿意让他去吧就耍脾气，甭理他 | -0.8 / -1.0 / -0.6 / -0.8 | no |
| visual features | `video_0049$_$0007` | test | 我不愿意让他去吧就耍脾气，甭理他 | -0.8 / -1.0 / -0.6 / -0.8 | no |
| visual features | `video_0049$_$0008` | train | 我不愿意让他去吧就耍脾气，甭理他 | -0.8 / -1.0 / -0.6 / -0.8 | no |
| visual features | `video_0049$_$0011` | train | 我看啊，您和我妈一样，一点都不理解我 | -1.0 / -1.0 / -0.8 / -1.0 | no |
| visual features | `video_0049$_$0012` | train | 我看啊，您和我妈一样，一点都不理解我 | -1.0 / -1.0 / -0.8 / -1.0 | no |
| visual features | `video_0024$_$0068` | valid | 但爸爸相信你不是 | +0.4 / +1.0 / +0.0 / -0.8 | no |
| visual features | `video_0056$_$0015` | valid | 你让我去泰国去找一个秘书 | -1.0 / +0.0 / -0.4 / -1.0 | no |
| visual features | `video_0024$_$0026` | valid | 就得指着天上随便有一个星星来忽悠她。 | +0.0 / -0.6 / -0.4 / -0.2 | no |
| visual features | `video_0040$_$0009` | train | 我还要再考一次 | -0.2 / +0.0 / -0.8 / -0.4 | no |
| visual features | `video_0006$_$0008` | valid | 我在你这儿不就一直就是个笑话吗 | -1.0 / -1.0 / -0.2 / -1.0 | no |
| visual features | `video_0056$_$0065` | train | 你说什么，我听不见 | -0.4 / +0.0 / -0.2 / -1.0 | no |

## Raw clips and segment duration

- `Raw.zip`: 4047 members, 4047 mp4, CRC check OK. Extracted to `data/raw/CH-SIMS/Raw/` unchanged (0 size mismatches vs the zip).
- Clips present for 2281/2281 samples; missing: 0; mp4 in the zip but not in label.csv (unlabeled clips, not part of the dataset's 2,281 samples): 1766. No video stream: 0; no audio stream: 0.
- Container: fps {'23.976': 171, '24.0': 945, '25.0': 1082, '29.97': 43, '30.0': 40}; resolution {'576x432': 170, '768x576': 83, '848x352': 35, '864x486': 86, '960x540': 35, '1024x576': 35, '1080x422': 8, '1280x480': 40, '1280x536': 11, '1280x540': 78, '1280x544': 147, '1280x580': 47, '1280x720': 630, '1920x720': 34, '1920x760': 38, '1920x800': 193, '1920x804': 35, '1920x806': 95, '1920x808': 59, '1920x816': 61, '1920x864': 12, '1920x1040': 48, '1920x1072': 17, '1920x1078': 64, '1920x1080': 220}; audio sample rate {'48000': 2281}; channels {'2': 2281}.

| Split | n | Min (s) | Median (s) | Mean ± std (s) | Max (s) |
|---|---:|---:|---:|---|---:|
| all | 2281 | 0.75 | 3.32 | 3.66 ± 1.88 | 19.28 |
| train | 1368 | 0.75 | 3.38 | 3.69 ± 1.90 | 19.28 |
| valid | 456 | 0.84 | 3.25 | 3.60 ± 1.81 | 13.58 |
| test | 457 | 1.00 | 3.25 | 3.66 ± 1.87 | 17.62 |

## Speaker metadata

- No speaker identity, gender or age fields exist in label.csv or unaligned_39.pkl. Available metadata: source video id (60 videos), clip id, transcript, labels and split.

## Ambiguities (identified, not guessed)

1. label.csv has no header row. Column meanings were inferred and then verified sample by sample against the labels inside unaligned_39.pkl (see 'Label columns'); they are recorded in common/ch_sims.py.
2. The release has no explicit missing-modality flags. 'Missing' is defined operationally in the 'Missing values' section.
3. The release contains no speaker identities. Only the source video id is available, and the official split is at clip level, so the same source video (and presumably the same speakers) occurs in train, validation and test.
4. The classification labels are integers 0/1/2. Their meaning (Negative/Neutral/Positive) was inferred from agreement with the annotation column of label.csv and with the sign of the multimodal label.
5. The pkl does not say which extractors produced the text (768-d, 39 tokens), audio (33-d, 400 frames) and visual (709-d, 55 frames) features, nor the frame rates of the audio/visual sequences; P03 must document them from the CH-SIMS paper / MMSA documentation before freezing the feature pipeline.
6. Segment duration is measured from the raw mp4 container (ffprobe), not from the feature sequence lengths.
7. 216 samples (9.5%) have visual feature values with |value| > 1e6, only in visual dimensions [288, 289, 290] (1331 frames); all other samples stay below ~600 in magnitude. 28 of them hold at most 2 distinct frame vectors, and some unrelated clips share byte-identical visual sequences, which suggests failed face tracking in the official feature extraction. Audio: 0 such samples. These samples are NOT counted as missing and nothing was excluded or changed; how to handle them (e.g. as a documented feature-quality issue, or as missing visual input) must be decided and pre-registered before any result depends on it (P03/P04).
8. 2 pairs of samples are identical in all three feature arrays, transcript and labels (video_0049$_$0011 = video_0049$_$0012, video_0049$_$0007 = video_0049$_$0008); 1 of them spans the official train/test boundary. Their raw clips have different SHA-256 but the same size and duration (video_0049$_$0011 vs video_0049$_$0012: equal size, 302 of 2,741,775 bytes differ (offsets 47–7930); video_0049$_$0007 vs video_0049$_$0008: equal size, 318 of 2,186,207 bytes differ (offsets 46–7446)): the differences sit in the mp4 header, consistent with one clip saved twice under two IDs (P02 compares the decoded media). The official splits are kept as released (the protocol forbids modifying them); later prompts should report whether results change without the cross-split duplicate.
9. 6 transcripts occur in more than one sample (12 samples). In 4 of these groups every sample has different audio features, i.e. different clips that happen to share the same words; the remaining 2 are the full duplicates listed above. Nothing was removed.

## Files

- `audit.json` — everything above, machine-readable
- `raw_clip_manifest.csv` — per clip: id, split, path, bytes, SHA-256, duration and stream info
- `../../figures/p01_audit_ch_sims/label_distributions.png`, `segment_durations.png`
