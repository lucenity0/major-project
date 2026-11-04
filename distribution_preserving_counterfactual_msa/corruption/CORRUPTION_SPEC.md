# Controlled modality corruption (P24): definitions

Written on 2026-11-04 at the start of P24, before any corrupted representation or prediction was computed. It is
committed and pushed in its own commit, together with the Gate G5 criterion (`analysis/GATE_CRITERIA.md`), before the
results it governs. Under SR3 the corruption and its severities are not changed after results are observed. They
are fixed here a priori and are never tuned, on test or on any other split.

## 0. What was already known

- **From P19** (`results/p19_compute_cmc/`, Table 7): the primary model's mean CMC per intervention and modality,
  with CIs, and their 5-seed mean ± std. Zero masking gives visual the largest mean CMC; mean, noise, the proposed
  intervention and the random replacement rank text > visual > audio. From P20 and P23: seed stability (Gate G4 PASS)
  and the weight–contribution gaps.
- **Not computed before:** no corrupted representation, no prediction on a corrupted input and no corruption
  sensitivity existed. The corruption design below does not use any CMC value.
- **Tool checks done before writing (no corruption computed):**
  - The pinned `bert-base-chinese` re-encoded the stored input IDs of 20 **training** rows on CPU. Its mean-pooled
    last hidden state matched the stored raw text representation r_T to max |difference| 5.6e-6 (token level 2.4e-5).
    This set the tolerance of check C1 (§5).
  - The training-split sequence lengths were looked at (metadata only): text 4–39 tokens including [CLS]/[SEP]
    (median 17), audio 34–400 frames (median 147), visual 1–55 frames (median 21; 3 training rows have ≤ 3 frames).

## 1. Purpose and separation from the interventions

The corruption degrades one modality's input in a controlled, graded way, so that P25 can measure how sensitive the
frozen model is to that degradation (corruption sensitivity, CS) and compare it with each intervention's CMC.
It has to be a different mechanism from all four interventions. Otherwise CS would agree with one intervention's CMC
by construction.

| Intervention | What it does | Why the corruption must differ |
|---|---|---|
| Zero (P10) | r_m → 0 | Filling missing steps with zeros would give r′_m = (1 − k/T) · r_m for audio and visual, a partial zero mask. |
| Mean (P11) | r_m → μ_m (training mean) | Pulling the representation toward a training statistic would be a partial mean replacement. |
| Noise (P12) | r_m + Gaussian noise on the pooled vector | Gaussian noise on features would repeat the noise intervention. |
| Proposed (P14) | r_m → r_m(c) of another (training) sample | Any substitution from another sample would repeat the counterfactual mechanism. |

The corruption below therefore:
- acts on the **time steps before pooling** (tokens for text, frames for audio and visual), never on the pooled r_m
- uses only the sample's **own** sequence: no other sample, no candidate pool, no probe, no label
- uses **no statistic of any split**, so no training, validation or test information can enter it
- lives in its own code (`corruption/`), which imports nothing from `interventions/` and reads no P10–P23 artifact.
  The only shared parts are the frozen feature pipeline's pooling rule, the frozen baseline (`models/frozen.py`) and
  the study's loss L (`analysis.cmc.loss`), which CS must share with CMC by definition.

## 2. The corruption: temporal occlusion

A contiguous block covering a fraction p of the modality's valid time steps is **missing**. The representation is
recomputed from the steps that remain. This models a modality that is unavailable for part of the utterance:
- **text:** a gap in the transcript, a run of consecutive characters missing
- **audio:** an audio dropout, where the stream delivers no frames for a segment
- **visual:** the face occluded, out of view or not tracked for a segment. Failed face tracking is a defect CH-SIMS
  actually shows (P01).

A missing step is not a valid step, so it does not enter the mean. This is the pooling rule of
`features/FEATURE_SPEC.md` §2, which averages over valid steps only.

### 2.1 Valid steps per modality

| Modality | Sequence (released `unaligned_39.pkl`) | Valid steps that can be occluded, T | Always kept |
|---|---|---|---|
| Text | stored BERT input IDs (`text_bert` row 0) with attention mask 1 | the content tokens: positions 1 … n − 2, where n is the number of mask-1 tokens, so T = n − 2 | [CLS] (position 0) and [SEP] (position n − 1) |
| Audio | LibROSA frame features (`audio`), 33 dims | the first `audio_lengths` frames | — |
| Visual | OpenFace frame features (`vision`), 709 dims | the first `vision_lengths` frames | — |

### 2.2 Block size and position

- Severity p: **mild 0.25, medium 0.50, severe 0.75**.
- Steps removed: **k = min(T − 1, ⌊p · T + 0.5⌋)**. At least one valid step always remains. When T = 1, k = 0 and
  the corruption cannot remove anything; such rows keep their original representation, and their number is reported.
- Block: steps **[s, s + k)** with **s = ⌊u · (T − k + 1)⌋**, where u ∈ [0, 1) is one uniform draw per sample and
  modality.
- **Randomness:** for each modality, `numpy.random.default_rng(derive_seed(0, "P24", "occlusion", modality)).random(2281)`,
  one u per manifest row, in manifest order (all splits, so a row's u does not depend on which rows are evaluated).
- **The same u serves all three severities.** The blocks are therefore nested (mild ⊂ medium ⊂ severe), and only the
  severity changes between the three conditions of a sample. Proof: s is non-increasing in k, and
  s(k₁) − s(k₂) ≤ k₂ − k₁ for k₁ < k₂ because u < 1. The run asserts nesting for every row.

### 2.3 Recomputing the representation

- **Text, re-encoded.** The block is removed from the content token IDs, giving [CLS] + kept tokens + [SEP]. That
  sequence is re-encoded by the pinned text encoder of the release, `google-bert/bert-base-chinese` (revision
  `8f23c25b06e129b6c986331a13d8d025a92cf0ea`, verified in P02 I3), with attention mask 1 and token type 0. The run
  uses CPU, float32 and one sequence at a time (no padding). r′_T is the mean over all positions of the last hidden
  state, [CLS] and [SEP] included, pooled in float64 and stored as float32. Text tokens are contextual, so a real
  gap in the transcript also changes the representation of the remaining tokens. Re-encoding captures that.
- **Audio.** r′_A is the mean over the remaining frames (33 dims), float64, stored as float32.
- **Visual.** r′_V is the mean over the remaining frames of the 706 kept dimensions (FEATURE_SPEC §3 drops 288–290),
  float64, stored as float32.
- **Why audio and visual are not re-extracted from the raw media.** OpenFace 2.0 is not part of this environment. The
  release documents its LibROSA extraction only as "default parameters", so a local re-extraction would not reproduce
  the released audio features, and it would add a pipeline shift to every corrupted sample. MFCC, chroma and
  per-frame OpenFace outputs are computed frame by frame. Removing frames from the released sequences therefore
  approximates extracting features from the remaining signal, up to window edge effects at the block boundaries.

### 2.4 Why these choices

- **Removal, not filling.** Zero-filling (the convention of some robustness benchmarks), mean-filling or noise-filling
  would turn the corruption into a partial version of one of the interventions (§1).
- **Contiguous, not scattered.** A contiguous block removes a whole segment of the utterance, for text a whole phrase.
  Real dropouts and occlusions come in bursts. Scattered removal leaves an evenly thinned sequence whose mean
  approximates the full mean by construction.
- **Severities 0.25 / 0.50 / 0.75.** Quarter steps of the valid sequence: a quarter, half or three quarters of the
  modality is missing. The same fractions are used for all three modalities, so "mild", "medium" and "severe" mean
  the same amount of missing signal everywhere. They were fixed without looking at any corrupted output. No
  calibration was done to equalize degradation across modalities, because P25 compares interventions against the
  same corruption and does not need equal degradation.
- **One corruption family.** One family with three severities answers the prompt. Adding families would multiply the
  P25 comparisons (no hypothesis fishing).

## 3. Independence

- **Across modalities:** each modality is corrupted on its own. The other two modalities keep their stored raw r_k
  exactly (asserted). "Independent mild, medium and severe corruptions for text, audio and visual" is read this way:
  nine separate conditions (3 modalities × 3 severities), each applied to one modality at a time.
- **Across severities:** each severity is a separate condition. The block position is shared (§2.2), so that the
  severities differ only in how much is missing. This reading of "independent" is recorded in the P24 log as an
  interpretation.
- **Across samples:** one u per sample and modality, from that modality's own stream.

## 4. Rows, models and the sensitivity measure

- **Rows:** the usable validation (455) and test (457) rows (`common.features.usable`). Test is what P25 uses,
  because CMC exists on the test rows only (P19). Validation is a reference that shows whether test behaves like
  validation. Nothing is selected or tuned on either. No training row is corrupted.
- **Models:** all 5 frozen seed models, with every checksum asserted (`FrozenBaseline.load_all`). The baseline is not
  retrained. The corrupted inputs do not depend on the model. Headline numbers use the primary model (seed 0), and the
  5-seed mean ± std goes alongside.
- **Corruption sensitivity** (P25's definition, computed per row by `analysis/sensitivity.py`):
  **CS_m(x) = L(y, ŷ_corr,m) − L(y, ŷ)**, with L(y, ŷ) = |clip(ŷ, −1, 1) − clip(y, −1, 1)| and y the multimodal
  label M. This is the same loss as CMC (`analysis/CMC_SPEC.md` §1). Positive means the corruption increased the
  error. Its mean over rows is the MAE change.
- **Stored:** `results/p24_controlled_corruption/predictions.csv` (id, split, model_seed, modality, severity, pred,
  for the originals and every condition, 7 decimals). As in P19, it holds no labels and no per-sample losses.
  `corruption_blocks.csv` (id, split, modality, T, u and k and s per severity) makes every block auditable.
  Corrupted representations are not stored.

## 5. Checks (asserted by the run)

- **C1 (text encoder):** re-encoding the uncorrupted input (k = 0) of every evaluated row reproduces the stored raw r_T
  with max |difference| ≤ 1e-4 per dimension. The 20-row tool check gave 5.6e-6.
- **C2 (audio, visual):** recomputing the uncorrupted pooled mean from the released sequences reproduces the stored
  raw r_A and r_V exactly (float32 equality).
- **C3:** the original predictions reproduce P09's frozen reference predictions (max |difference| ≤ 1e-6).
- **C4:** the blocks are nested across severities, k and s follow §2.2, and k = 0 only where T = 1.
- **C5:** in every corrupted input, the two non-target modalities equal their stored raw representations.

If any check fails, the run stops. Nothing is adjusted to make a check pass.

## 6. Reported by P24 (descriptive; "prediction degradation", problem statement Experiment 13)

Per split (validation, test), modality and severity, for the primary model:
- **mean CS** (= MAE change) with a 95% percentile bootstrap CI
- **mean prediction shift** |ŷ_corr − ŷ| with CI
- the shares of rows with CS > 0, < 0 and = 0
- the MAE of the original and corrupted predictions
- the **representation displacement**, the RMS over dimensions of z′_m − z_m in the frozen normalized space
  (`common.features.normalize`), a manipulation check. Its mean over rows is reported with a CI.
- the mean fraction of valid steps actually removed (k / T), the rows with k = 0, and the rows whose corrupted
  representation equals the original exactly

Also reported:
- **Monotonicity across severities (descriptive):** the paired differences of mean CS, medium − mild and
  severe − medium, with CIs, per split and modality. They are reported, not required. Nothing changes if
  degradation is not monotone.
- **5 models:** the 5-seed mean ± std (ddof = 1) of mean CS and of the mean prediction shift.
- **Bootstrap:** 1,000 resamples of rows per split, from `derive_seed(0, "bootstrap", "P24", split)`. One matrix per
  split is shared by every modality, severity and quantity, so every difference is paired.
- **Figures** (`figures/p24_controlled_corruption/`):
  - the degradation curve: mean CS per modality against severity, test and validation, with 95% CIs
  - the per-sample CS distributions per modality and severity on test

## 7. Not done in P24

- No relationship between CS and any CMC: no Spearman, no Kendall, no plot of CMC against CS. That belongs to P25 and
  Gate G5, whose criterion is pre-registered with this file.
- No second corruption family, no other severity and no calibration of severity on any split.
- No corruption of two modalities at once, and no training-split evaluation.
- Wording (SR4): CS is a behavioral sensitivity measure, not a causal effect.
