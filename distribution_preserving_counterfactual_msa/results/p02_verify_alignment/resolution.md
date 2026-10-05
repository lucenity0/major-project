# P02 — SR1 resolution

**Pre-registered outcome: FAIL** (`alignment.json`; criteria in `analysis/GATE_CRITERIA.md`, commit `daee976`). 33
samples had an ERROR: 20 from I5 and 13 from I6. The criteria are not rewritten after the fact.

**Resolved on 2026-10-05** by a listening check and a supervisor decision by @lucenity0, recorded in issue #3.

## Listening check

Done by a Chinese-speaking listener on the raw clips.

| Clip | Official transcript | What is said | Conclusion |
|---|---|---|---|
| `video_0027$_$0010` (valid) | 想来借点钱在镇上开个小铺 | 我上有老下有小，我被抓进去他们怎么办 (fast, angry delivery) | **confirmed alignment error** |
| `video_0026$_$0009` (test) | 我上有老下有小，我被抓进去他们怎么办 | its first ~4 s are the same as `video_0027$_$0010` | its audio is the source of the mismatch above |
| `video_0026$_$0023` (train) | 不许哭，男子汉 | 不许哭，男子汉 | correct; the I6 flag was an ASR error |

## Decision

1. **`video_0027$_$0010` is excluded from all analyses.** It is listed in `data/splits/exclusions.csv` (commit
   `6635571`). Its transcript doesn't match its audio or video, and its audio is part of a test clip.
2. **The other 32 flagged samples are kept** as documented false alarms:
   - **20 I5 flags.** On clips from unrelated videos, the same rule flags 34–46 samples (mean 40.6; `posthoc_i5_diagnostics.json`).
   - **11 of the 12 remaining I6 flags** are ASR mistakes: 8 near-correct transcriptions and 3 hallucination loops (`posthoc_i6_review.json`).
   - **`video_0026$_$0023`** was confirmed correct by listening.
3. **`video_0049$_$0008` (train) is excluded** from training, train-only statistics and the P14 candidate pool. It is
   the train-side copy of test sample `video_0049$_$0007`, which stays.

## Samples used from P03 on

`common.ch_sims.excluded_ids(use)` applies these exclusions. The data files themselves are unchanged.

| Split | Official | Used |
|---|---:|---:|
| Train (fitting, train-only statistics, P14 candidate pool) | 1,368 | 1,367 (`video_0049$_$0008` excluded) |
| Validation | 456 | 455 (`video_0027$_$0010` excluded) |
| Test | 457 | 457 (unchanged) |

`excluded_ids("train")` also lists `video_0027$_$0010`. It is a validation sample, so that only guarantees it never
enters any training-side use.
