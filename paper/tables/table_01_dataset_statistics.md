# Table 1 — Dataset statistics

**Purpose:** Dataset, split sizes, labels, modalities

**Filled by:** P01 · **Source:** problem statement §6 Experiment 1

Values are copied from the owning prompt's `results/` output. Format: mean ± std (seeds) or estimate [95% CI]. Leave a cell as `—` if not applicable and explain below.

| **Property**                   | **Result** |
|--------------------------------|------------|
| Total samples                  | 2,281 (60 source videos) |
| Train                          | 1,368 |
| Validation                     | 456 |
| Test                           | 457 |
| Text missing                   | 0 |
| Audio missing                  | 0 |
| Visual missing                 | 0 (216 samples, 9.5%, have non-physical values in 3 visual dimensions; see notes) |
| Duplicates                     | 0 duplicate IDs; 2 clips released twice under two IDs (1 pair spans train/test) |
| Multimodal label range         | [−1.0, 1.0], 11 levels in steps of 0.2 |
| Text/Audio/Visual label ranges | [−1.0, 1.0] each, 11 levels in steps of 0.2 |

## Notes

- **Source.** CH-SIMS v1 as released by MMSA (thuiar/MMSA README, "2. Datasets"), downloaded 2026-10-01. The SHA-256 of
  `Processed/unaligned_39.pkl` matches the published hash. All counts come from
  `distribution_preserving_counterfactual_msa/results/p01_audit_ch_sims/audit.json`.
- **Splits.** These are the official splits, used as released and never re-shuffled. Splits are at clip level: 58 of the
  60 source videos have clips in all three splits. The release has no speaker identities.
- **Missing.** The release has no missing-modality flags. A modality counts as missing if:
  - text: the transcript is empty, or there are no tokens besides [CLS]/[SEP]
  - audio or visual: the sequence length is 0, the features are NaN/Inf/all-zero, or the raw clip lacks that stream

  No sample meets any of these.
- **Visual feature defect.** In 216 samples (train 125, validation 53, test 38), visual dimensions 288–290 hold values
  with |value| > 10⁶ in 1,331 frames. All other samples stay below about 600 in magnitude. 28 of the 216 have at most
  2 distinct frame vectors, a pattern consistent with failed face tracking in the official feature extraction. They
  are not counted as missing. How they are handled is decided in P03/P04.
- **Duplicates.** `video_0049$_$0007` (test) = `video_0049$_$0008` (train), and `video_0049$_$0011` =
  `video_0049$_$0012` (both train). Within each pair the features, transcript and labels are identical, and the mp4
  media payload is byte-identical; only header metadata differs. Six transcripts recur across clips (12 samples):
  four of them are different clips with the same words, and two are the duplicated pairs. Nothing was removed.
- **Labels.** Every label takes exactly the 11 values −1.0, −0.8, …, 1.0. This matches the CH-SIMS paper's
  description: each label averages five annotators' scores in {−1, 0, 1}.
  The 3-class labels are the sign of the multimodal label: Negative 1,238, Neutral 345, Positive 698.
- **Segment duration** (raw mp4): median 3.32 s, mean 3.66 ± 1.88 s, range 0.75–19.28 s.
- **Update after P02 (supervisor decision, 2026-10-05, issue #3).** The table above reports the official release.
  Analyses use train 1,367 / validation 455 / test 457:
  - `video_0027$_$0010` (validation) is excluded because its transcript does not match its speech; a listening check
    confirmed it.
  - `video_0049$_$0008` (train), the train copy of test clip `video_0049$_$0007`, is excluded from training and the
    candidate pool.

  The data files are unchanged; see `distribution_preserving_counterfactual_msa/data/splits/exclusions.csv`.
