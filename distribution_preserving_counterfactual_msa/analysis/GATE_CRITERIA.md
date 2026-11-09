# Pre-registered gate criteria

Each section below is committed and pushed **before** the results it governs are produced; the git history is the
evidence. A gate is judged only against its section here. Outcomes: PASS, FAIL or NEEDS-JUDGEMENT. NEEDS-JUDGEMENT
applies when no criterion covers the evidence or the evidence is borderline. On FAIL or NEEDS-JUDGEMENT the prompt
takes the BLOCKED path, and a human (supervisor) decides.

---

## SR1: modality alignment (P02)

**Question.** Do the text, audio and visual data of each CH-SIMS sample come from the same utterance segment?
Stopping rule 1 applies: if alignment errors are found, stop. Never repair, drop or re-align samples.

Written on 2026-10-01 before any alignment statistic was computed.

### What was already known when these criteria were written

From P01 (`results/p01_audit_ch_sims/`):

- label.csv and the pkl agree on IDs, splits, labels and transcripts for all 2,281 samples.
- Two pairs of samples are identical in all three feature arrays, and their mp4 media payloads are byte-identical
  (`video_0049$_$0007`/`0008`, `video_0049$_$0011`/`0012`).
- 216 samples have degenerate visual features (|value| > 1e6 in visual dimensions 288–290; 28 of them have ≤ 2
  distinct frame vectors). Three pairs of unrelated clips share byte-identical degenerate visual sequences.

Tool checks done before writing (no alignment statistic computed):

- the bert-base-chinese tokenizer encoded "你好"
- Whisper transcribed a synthetic 440 Hz tone (it hallucinated text, which is why the ASR rule below uses controls)
- ffmpeg decoded the audio of 12 clips (only file sizes were checked)

### Fixed tools

| Tool | Version |
|---|---|
| Tokenizer and text encoder | `google-bert/bert-base-chinese`, revision `8f23c25b06e129b6c986331a13d8d025a92cf0ea` |
| ASR | `openai/whisper-small`, revision `973afd24965f72e36ca33b3055d56a652f456b4d`, fp16 on GPU, language `zh`, task `transcribe`, greedy decoding |
| Audio decoding | ffmpeg 9.0.1, mono, 16 kHz, float32 |
| Video decoding | ffmpeg 9.0.1 |
| Seeds | everything random uses `numpy.random.default_rng(0)` and streams derived from it with `common.seed.derive_seed(0, ...)` |

### Per-sample checks, over all 2,281 samples

Each check labels a sample OK, SUSPECT or ERROR.

**I1. Identity.** The ID exists in label.csv, in the pkl and as a raw clip `Raw/<video_id>/<clip_id>.mp4`, and
label.csv's transcript, labels and split equal the pkl's.
- ERROR: any failure.

**I2. Tokens ↔ transcript.** The stored BERT input IDs and attention mask (`text_bert` rows 0–1) are compared with
the bert-base-chinese tokenization of the sample's own transcript (`max_length=39`, truncation, padding to 39).
- OK: exact equality.
- On a mismatch, compute s_own = 1 − Levenshtein / max length between:
  - the decoded stored tokens (special tokens skipped, whitespace removed, lowercased), and
  - the own transcript normalized the same way, truncated to the decoded length if the stored sequence is at the
    39-token limit.
- OK (tokenizer difference): s_own ≥ 0.9.
- ERROR: some other sample's transcript is more similar than s_own and reaches similarity ≥ 0.9.
- SUSPECT: anything else.

**I3. Text features ↔ tokens.** bert-base-chinese (pinned revision) recomputes last-hidden-state features from the
stored input IDs and mask. cos_own is the mean over valid tokens of the cosine between recomputed and stored token
features. Five controls compare the recomputed features with the stored features of 5 random other samples, over
the shared valid token positions.
- OK: cos_own > the maximum control.
- SUSPECT: otherwise.

**I4. Audio sequence length ↔ clip duration.** The rate r_i = audio_len_i / duration_i, with duration from the
P01 manifest. The reference r* is the median of r over **training** samples with audio_len < 400.
- OK, if audio_len < 400: |r_i / r* − 1| ≤ 0.10.
- OK, if audio_len = 400 (the cap): duration_i × r* ≥ 360.
- SUSPECT: otherwise.

Rationale: a fixed-hop analysis gives a frame count proportional to duration. For clips ≥ 0.75 s, rounding cannot
account for more than about 4%, so a larger deviation means the features describe a signal of a different length.

**I5. Audio features ↔ clip audio.**
- E = the log RMS energy of the clip's own decoded audio (25 ms window, 10 ms hop), linearly resampled over the
  clip to the audio_len valid frames.
- s(X, E) = the maximum over the 33 stored audio dimensions (constant dimensions skipped) of |Pearson r| between
  that dimension and E.
- s_own uses the clip's own audio. The 5 controls use the audio of 5 random other clips.

Labels:
- OK: s_own > the maximum control.
- ERROR: some other clip j **of the same source video** gives s(X_i, E_j) ≥ max(s_own + 0.2, 0.7). The features fit
  a different clip clearly better.
- SUSPECT: otherwise.

**I6. Speech ↔ transcript (ASR).** Whisper transcribes the clip's audio.
- R(t) = the character recall of transcript t in the ASR output, counted as a multiset over CJK characters,
  letters and digits; punctuation and whitespace are ignored.
- OK: R_own ≥ 0.5.
- ERROR: some other sample's transcript t_j has at least 5 counted characters, differs from the own transcript, and
  has R(t_j) ≥ max(R_own + 0.3, 0.6).
- ASR-INCONCLUSIVE: anything else. This is reported but is neither SUSPECT nor ERROR, because ASR can fail on music,
  noise, overlapping speech or output in traditional characters. A real text↔audio mismatch shows up as a better
  match elsewhere, and that case is the ERROR rule.

**I7. Visual sequence length ↔ clip.** vision_len_i ≤ ceil(duration_i × native fps_i), with fps from the P01
manifest.
- OK: holds.
- SUSPECT: otherwise.

**I8. Shared feature arrays.** These are groups of samples whose feature arrays in some modality are byte-identical.
- If the shared array is **degenerate** (P01 definition: ≤ 2 distinct frame vectors with length > 2, or any
  |value| > 1e6), the group is classified as a **feature-extraction failure**: a feature-quality issue for P03/P04,
  not an alignment error. Reason: a degenerate array carries no information from any clip, so it cannot belong to
  another sample's clip.
- Otherwise the group's decoded media for that modality must be identical (audio: equal PCM samples; visual: equal
  MD5 of the decoded video stream; text: equal transcripts). If so, the group is a **duplicate clip** (OK, reported).
  If not, every sample in the group is an ERROR.

### Gate outcome

- **FAIL:** at least one ERROR.
- **NEEDS-JUDGEMENT:** no ERROR, but any of the following:
  - more than 2% of samples (> 45 of 2,281) are SUSPECT in at least one of I2–I7
  - Spearman ρ(vision_len, duration) over all samples is < 0.3
  - any check could not be computed for more than 2% of samples
- **PASS:** otherwise. Every SUSPECT, ASR-INCONCLUSIVE, duplicate clip and feature-extraction failure is listed in
  the report.

### Random inspection (protocol: at least 20 samples across splits)

- **Selection.** 30 samples, 10 per split, drawn with `numpy.random.default_rng(0).choice(..., replace=False)` from
  each split's sorted IDs.
- **Report per sample:** ID, split, availability of T/A/V (present / degenerate / missing), each of I1–I8, the ASR
  text, and the official transcript.
- **Contact sheet.** Frames at 25%, 50% and 75% of each clip go on a contact sheet, which Claude inspects visually.
  The observation (face visible or not) is recorded but does not change the gate outcome.

---

## Gates G1–G3 (P16–P18): pre-registered in P14

Written on 2026-10-05, before any proposed-intervention result on the test set existed. The only evidence seen was
the training/validation selection evidence (`results/p14_candidate_replacements/spec_evidence.json`) and the P13
conventional-intervention shifts.

### Common rules

- **Interventions:**
  - proposed = `interventions/CANDIDATE_SPEC.md`
  - conventional = `interventions/CONVENTIONAL_SPEC.md`; the noise reference is **medium** severity
  - random replacement = CANDIDATE_SPEC §7
- **Samples:** the 457 test rows; the proposed and random interventions are evaluated where a candidate exists.
- **Uncertainty:** paired bootstrap with 1,000 resamples of test rows. The same resampled rows are used for every
  intervention compared. RNG: `derive_seed(0, "bootstrap", "P16" | "P17" | "P18")`.
- **"Significantly lower/higher":** the 95% percentile CI of the paired difference lies entirely below/above 0.
- **Outcomes:** each gate's outcome is PASS, FAIL or NEEDS-JUDGEMENT exactly as defined below. On FAIL or
  NEEDS-JUDGEMENT, take the BLOCKED path.

### G1 (P16): does the proposed intervention reduce distribution shift?

- **Metrics:** the P13 metrics (`analysis/SHIFT_METRICS.md`, including the amendment above), per modality.
- **Primary:** Δ = MMD²(proposed) − MMD²(conventional), for conventional ∈ {zero, mean, noise-medium}. That is
  3 modalities × 3 comparisons = 9 paired differences.
- **Outcome:**
  - **PASS:** all 9 differences are significantly < 0, **and** the secondary k-NN distance shift of the proposed
    intervention is not significantly higher than zero masking or noise-medium in any modality. Mean replacement is
    excluded from the secondary comparison, because its k-NN shift is negative by construction (P13).
  - **FAIL:** any of the 9 differences is significantly > 0.
  - **NEEDS-JUDGEMENT:** anything else.

### G2 (P17): does it change the target attribute with limited non-target drift?

CH-SIMS unimodal annotations are used as semantic supervision, not causal ground truth (SR5). For target m, over
test rows with a candidate c:
- TargetChange_m = mean |l_m(c) − l_m(x)|
- Drift_{m,k} = mean |l_k(c) − l_k(x)|, for k ≠ m

The same quantities for the random replacement are TargetChange^rand and Drift^rand.

For every m:
- **(a)** TargetChange_m − TargetChange_m^rand is significantly > 0
- **(b)** for each k ≠ m, Drift_{m,k} − Drift_{m,k}^rand is significantly < 0
- **(c)** for each k ≠ m, TargetChange_m − Drift_{m,k} is significantly > 0

Outcome:
- **PASS:** (a), (b) and (c) hold for all three target modalities.
- **FAIL:** for any m, (a) is significantly < 0, (b) is significantly > 0, or (c) is significantly < 0.
- **NEEDS-JUDGEMENT:** anything else.

The sign-flip rate of l_m is reported alongside, descriptively.

### G3 (P18): is cross-modal leakage acceptably small?

- **Probes:** frozen cross-modal probes p_{m→k} (k ≠ m), each a ridge regression from z_m to l_k. They are fitted on
  the training rows only, with alpha by validation MSE over {0.1, 1, 10, 100, 1000, 10000}.
- **Leakage:** Leakage_{m→k} = the mean over test rows of |p_{m→k}(z_m(c)) − p_{m→k}(z_m(x))|. This is the change in
  modality-k-associated information carried by the replaced representation. The random replacement gives
  Leakage^rand.

Outcome:
- **PASS:** for all 6 pairs (m, k ≠ m), Leakage_{m→k} − Leakage_{m→k}^rand is significantly < 0.
- **FAIL:** any of the 6 differences is significantly > 0.
- **NEEDS-JUDGEMENT:** anything else.

Leakage of the conventional interventions is reported descriptively. Own-modality probes p_{m→m} are not used in
G3, because selection relies on the same kind of probe, which would make that measure circular.

---

## Candidate-reuse sensitivity (P16–P18): pre-registered in P16

Written on 2026-11-02 at the start of P16, before any P16 test result was computed (supervisor decision 4 on #16).
The cut-off was computed by `experiments/p16_reuse_cutoff.py` (run
`logs/p16_compare_distribution_shift/reuse_cutoff_20261102T072325Z_seed0`, commit `3b64dbf`). The script drops
every test row of `results/p14_candidate_replacements/candidates.csv` before it computes anything. The values are in
`results/p16_compare_distribution_shift/reuse_cutoff.json`, and the code is in `analysis/reuse.py`.

**What was already known.** The P14 report lists the number of distinct candidates and the maximum reuse per
modality and split, test included. Nothing else about test reuse had been looked at, and no P16 statistic existed.

### Reuse statistics (P16, P17 and P18 report them per modality and split)

- u_s(c) = the number of originals of split s whose proposed candidate (for target m) is c.
- ρ_s(c) = u_s(c) / n_s, the share of the split's originals served by c. Each original i has ρ_i = ρ_s(c_i).
- Reported:
  - the number of distinct candidates
  - the reuse distribution: the number of candidates, and the share of originals they serve, with reuse 1, 2–5,
    6–10, 11–20 and > 20; plus the 50th/75th/90th/99th percentiles of u_s over distinct candidates
  - the maximum reuse
  - the share of originals served by the 1, 5 and 10 most-reused candidates

### The "highly reused" cut-off

- τ_m = the **90th percentile** (numpy, linear interpolation) of ρ_i over the pooled **training and validation**
  originals of modality m.
- An original is served by a highly reused candidate when ρ_s(c_i) > τ_m in its own split (strictly greater).

| Modality | τ_m | On the 457 test originals | Excluded: train | Excluded: valid |
|---|---:|---|---:|---:|
| Text | 0.02857 | candidate serves ≥ 14 originals | 10.2% | 8.8% |
| Audio | 0.06657 | candidate serves ≥ 31 originals | 9.3% | 6.8% |
| Visual | 0.01978 | candidate serves ≥ 10 originals | 10.9% | 5.5% |

**Why the 90th percentile.** It targets the tenth of originals served by the most-reused candidates. The 95th
percentile was also looked at, on training and validation only, and rejected. In audio it coincides with the single
largest hub (one candidate serves 9.3% of training originals), so it would exclude no audio original in train or
valid, and the sensitivity analysis would be empty there. No other value was considered.

### Sensitivity analysis

- For target modality m, it excludes the test originals whose candidate is highly reused (ρ_test(c_i) > τ_m).
- Nothing else changes:
  - candidates are never re-selected
  - same metrics, same conventional interventions, applied to the same remaining rows
- Bootstrap: 1,000 paired resamples of the remaining rows, RNG `derive_seed(0, "bootstrap", PNN, "reuse-sensitivity", m)`.
- It is reported alongside the main analysis and **does not change any gate outcome**. G1–G3 are judged on the main
  analysis only.

### P16 reporting (descriptive, not part of G1)

- **Conditions.** Table 4 reports zero, mean, noise-medium (the G1 reference) and the proposed intervention. Mild
  and severe noise are reported in `report.md`, as in P13.
- **Random training replacement** (CANDIDATE_SPEC §7). Reported descriptively, with the same metrics. It separates
  "replacing with any real training sample" from the effect of the selection constraints. Not part of G1.
- **Validation-vs-test reference row.** Copied from P13.
- **Table 4's "Overall MMD" column.** P13 pre-registered no cross-modality aggregate, and the prompt forbids an
  arbitrary composite score. The column is therefore "—", and G1 is judged per modality.
- **Consistency check.** The zero, mean and noise point estimates (MMD² and k-NN shift) must reproduce P13's exactly
  (same data, same estimators). Only their CIs differ, because P16 uses its own bootstrap seed.

---

## P17 reporting (descriptive, not part of G2): pre-registered in P17

Written on 2026-11-03 at the start of P17, before any P17 statistic was computed. Apart from the six Supplementary S2
examples in the P14 report, no test original's unimodal label had been compared with its candidate's. G2 itself is
the P14 section above and is not changed here. Under supervisor decision 3 (#16, 2026-10-27), a G2 outcome of FAIL
or NEEDS-JUDGEMENT is recorded exactly as the criteria give it and reported as a negative result; it does not block.

- **Labels.** CH-SIMS `regression_labels_T/A/V` of the original x (test row) and of the candidate c (training row),
  used as semantic supervision, not causal ground truth (SR5). No probe estimate enters any P17 metric. Test labels
  are used only to evaluate; nothing is selected, thresholded or tuned on them.
- **Rows and inputs.** All 457 test rows, for every target modality (each has a P14 candidate and a random draw).
  `candidates.csv` is checksum-verified against P14, and τ_m is recomputed from train/valid and must equal P16's
  pre-registered value.
- **Bootstrap.** One matrix of 1,000 × 457 row indices from `derive_seed(0, "bootstrap", "P17")`, shared by every
  quantity and every target modality. Every difference in G2 (a)–(c) is therefore paired.
- **Sign-flip rate (descriptive).** The share of originals with sign(l_m(c)) ≠ sign(l_m(x)), P14's "true flip rate".
  Because sign(0) = 0, an original with l_m(x) = 0 counts as flipped whenever l_m(c) ≠ 0 (always, for the proposed
  candidate, since |l_m(c)| ≥ δ). The number of such originals is reported, and so is the flip rate over the
  originals with l_m(x) ≠ 0. Both for the proposed and the random replacement, with bootstrap CIs.
- **Conventional interventions.** Zero, mean and noise do not substitute a natural sample, so the intervened
  representation has no CH-SIMS annotation, and label-based target change and drift are undefined. They are not
  computed, and Table 5 says so. (P18 reports probe-based leakage for the conventional interventions descriptively.)
- **Table 5.** The rows Text CF, Audio CF and Visual CF are the proposed intervention: TargetChange_m in "Target
  change" and Drift_{m,k} in the drift columns, with the target's own drift cell "—". The random replacement follows
  as reference rows. Point estimates on the 457 test rows with 95% percentile CIs.
- **Validation reference.** The same point estimates on the 455 validation originals are reported next to test.
  Validation was used to choose ε in P14, so it is not held out; it only shows whether test behaves like validation.
- **Reuse.** As pre-registered above: statistics per modality and split, and the sensitivity analysis on the kept
  test rows, where (a)–(c) are recomputed descriptively. It does not change G2.
- **F4.** Per target modality: the target change and the two non-target drifts, proposed vs random, with 95% CIs.
- **Nothing else.** No per-stage, weak-match or same-video breakdown is run. CANDIDATE_SPEC §4 allows these as
  optional sensitivity analyses; neither the prompt nor G2 asks for them.

---

## P18 reporting (descriptive, not part of G3): pre-registered in P18

Written on 2026-11-03 at the start of P18, before any P18 probe was fitted and before any P18 statistic was computed.
Nothing about cross-modal probes had been computed before; the only probes fitted so far are P14's own-modality
selection probes (`results/p14_candidate_replacements/selection_probes.json`). G3 itself is the P14 section above
and is not changed here. Under supervisor decision 3 (#16, 2026-10-27), a G3 outcome of FAIL or NEEDS-JUDGEMENT is
recorded exactly as the criteria give it and reported as a negative result; it does not block.

- **Probes (frozen, train-only).** Nine ridge probes p_{m→k}, one per (m, k) ∈ {T, A, V}², each from z_m to the
  CH-SIMS label l_k: the six cross-modal probes (k ≠ m) used by G3, and the three own-modality probes (k = m).
  - Input: the stored z arrays (`features/<m>/ch_sims_<m>_z.npy`, the P14 input) of the 1,367 usable training rows;
    target: their training labels l_k. Alpha by validation MSE over {0.1, 1, 10, 100, 1000, 10000}, ties to the
    smaller alpha (`interventions.counterfactual.fit_probe`, unchanged). The final probe is refit on training rows
    only. Validation and test rows never enter a fit.
  - The architecture is fixed as linear ridge (the P14 pre-registration). No other architecture, feature subset or
    alpha grid is tried. No threshold is chosen: G3 compares CIs with 0.
  - The three own-modality probes must reproduce P14's selection probes (same alpha, coefficients equal to float
    tolerance); the run asserts this.
  - Coefficients and intercepts are saved in `results/p18_cross_modal_leakage/leakage_probes.json` with its SHA-256,
    and are not refitted afterwards. Reported per probe: alpha, validation MSE and validation Pearson r. A weak probe
    (validation r near 0) carries little modality-k information, so its leakage is small for every intervention and
    must be read next to its validation r.
- **Inputs to the probes.** Every evaluated representation (originals, proposed and random replacements, zero, mean
  and noise) goes through the same frozen normalization `common.features.normalize` of the raw pooled
  representation, as in P16. Stored z and normalized raw differ by float32 rounding only (≤ 1.5e-6).
- **Rows.** All 457 test rows for every target modality (each has a P14 candidate and a random draw).
  `candidates.csv` is checksum-verified against P14, and τ_m is recomputed from train/valid and must equal P16's
  pre-registered value.
- **Bootstrap.** One matrix of 1,000 × 457 row indices from `derive_seed(0, "bootstrap", "P18")`, shared by every
  quantity, condition and target modality. Every difference is therefore paired.
- **"Target change" column of Table 6 (descriptive).** The probe-based target change
  TC_m = mean |p_{m→m}(z_m(c)) − p_{m→m}(z_m(x))|, with the own-modality probe, in the same units as the leakage
  cells and defined for every condition, conventional ones included. For the proposed intervention it is partly
  circular: selection set the direction from p_{m→m}(z_m(x)) and required an opposite-side training label, so it is
  not independent evidence of target change (this is why G3 excludes own-modality probes). The label-based target
  change of Table 5 (P17) is the semantic-supervision measure; Table 6's notes cite it and it is not recomputed here.
- **Conventional interventions (descriptive).** Zero, mean and noise (mild, medium, severe), regenerated exactly as in
  P16 (same functions, training means and RNG seeds). Their leakage and probe target change are computed with the same
  probes and bootstrap. Table 6 shows zero, mean and noise-medium; mild and severe are in `report.md`. Also reported,
  descriptively: the paired differences Leakage_{m→k}(proposed) − Leakage_{m→k}(conventional) for conventional ∈
  {zero, mean, noise-medium}, 18 in all. They do not enter G3.
- **Validation reference.** The same point estimates on the validation originals with a candidate (455). Validation
  chose ε in P14 and the probes' alpha here, so it is not held out; it only shows whether test behaves like
  validation.
- **Reuse.** As pre-registered in the P16 section: statistics per modality and split, and the sensitivity analysis on
  the kept test rows (per-modality bootstrap `derive_seed(0, "bootstrap", "P18", "reuse-sensitivity", m)`), covering
  the proposed and random replacements and the six G3 differences, with the G3 rule recomputed descriptively. It does
  not change G3. The conventional interventions do not depend on candidates and are not repeated there.
- **Table 6.** Rows Text CF, Audio CF and Visual CF are the proposed intervention: TC_m in "Target change" and
  Leakage_{m→k} in the leakage columns, with the target's own leakage cell "—". The random replacement and then zero,
  mean and noise-medium follow as reference rows. Below: the six G3 differences. Point estimates on the 457 test rows
  with 95% percentile CIs. Table 6 belongs to the all-RQ version (supervisor decision 2).
- **Figure.** One supporting figure (Table 6 has no paper figure): per target modality, the two leakage cells and TC_m
  for the proposed, random, zero, mean and noise-medium conditions, with 95% CIs.
- **Nothing else.** No per-stage, weak-match or same-video breakdown, no signed or directional leakage, no
  normalised or composite leakage score, and no test-set probe-quality statistic.

---

## G4 (P20): is attribution stable? Pre-registered in P20

Written on 2026-11-03 at the start of P20, before any stability statistic was computed. What was already known is
listed in `analysis/STABILITY_SPEC.md` §0: P19's mean CMC and mean normalized contributions, their 5-seed mean ± std,
and their set-level ordering. No per-row ranking and no Spearman, Kendall or ranking-agreement value existed. All
definitions are in `STABILITY_SPEC.md`.

- **Question** (problem statement §10, Gate 4): "Is attribution stable?" If not satisfied: "Investigate intervention
  variance." It is tested as **H3**: the proposed counterfactual contribution is more stable across random seeds
  than the conventional interventions' (RQ3). This mirrors G1, which tested H1 against the same three conventional
  interventions.
- **Random seeds** = the 5 frozen baseline seed models (STABILITY_SPEC §1). This choice is fixed.
- **Primary statistic:** PA_I, the seed stability of the per-row modality ranking under intervention I, measured by
  pairwise ranking agreement (STABILITY_SPEC §3–§4), on the 457 test rows.
- **Comparisons:** Δ_I = PA_proposed − PA_I, for I ∈ {zero, mean, noise (medium)}. They use a paired bootstrap with
  1,000 resamples of test rows from `derive_seed(0, "bootstrap", "P20")`. "Significantly > 0 / < 0" means the 95%
  percentile CI lies entirely above / below 0.

### Outcome

- **PASS:** all three Δ_I are significantly > 0, **and** the 95% CI of PA_proposed lies entirely above 0.5.
- **FAIL:** any Δ_I is significantly < 0, **or** the 95% CI of PA_proposed does not lie entirely above 0.5. In the
  second case the proposed attribution is not shown to be more reproducible than two independent random rankings.
- **NEEDS-JUDGEMENT:** anything else. For example, no Δ_I is significantly < 0, the floor holds, and at least one
  Δ_I is not significant.

G4 blocks. Supervisor decision 3 (#16) exempts only G2 and G3, so FAIL or NEEDS-JUDGEMENT takes the BLOCKED path.

### Why this form

- **Pairwise ranking agreement as the single primary statistic:**
  - it is defined for every pair of defined rankings, ties included
  - its chance level is exactly 0.5
  - for strict rankings of three modalities, Kendall τ = 2 · PA − 1, so the gate does not hinge on a choice between
    two near-identical statistics
- **The 0.5 floor** is the analytic chance level of two independent uniformly random rankings. It is not tuned and
  not estimated from data.
- **Noise (medium)** is the reference severity of Table 3, G1 and Table 7.

### Reported alongside, not changing G4

- the same rule recomputed with Spearman ρ and Kendall τ_b
- proposed − random
- the per-seed-pair spread, the per-modality-pair agreement and the population-ranking reference
- cross-intervention agreement, set-level rankings and sample-level reproducibility (STABILITY_SPEC §5–§7)

---

## G5 (P25): does CMC relate to corruption sensitivity? Pre-registered in P24

Written on 2026-11-04 at the start of P24, together with `corruption/CORRUPTION_SPEC.md`. At that time no corrupted
representation, corrupted prediction or corruption sensitivity had been computed, and no relationship between CMC and
corruption sensitivity existed. What was already known is listed in CORRUPTION_SPEC §0: P19's mean CMCs, P20's seed
stability and P23's weight–contribution gaps.

- **Question** (problem statement §10, Gate 5): "Does CMC relate to corruption sensitivity?" If not satisfied:
  "Reconsider contribution validity." It is tested as **H4**: the proposed counterfactual contribution has a stronger
  relationship with controlled modality corruption sensitivity (RQ4). The comparators are the same three
  conventional interventions as in G1 and G4.
- **Inputs, per test row x and target modality m:**
  - CMC_m(x; I) for I ∈ {zero, mean, noise-medium, proposed}, from P19's predictions through `analysis.cmc.load`
  - CS_m(x; s) = L(y, ŷ_corr,m) − L(y, ŷ) for s ∈ {mild, medium, severe}, from P24's predictions through
    `analysis/sensitivity.py` (CORRUPTION_SPEC §4)
  - both on the same 457 test rows, with the same frozen model (primary, seed 0) and the same loss L. Signed values,
    as defined: no absolute value and no normalization.
- **Primary statistic:** ρ(I, s), the Spearman rank correlation between CMC and CS over the **1,371 (test row,
  modality) pairs** (457 rows × 3 modalities pooled), which is the prompt's "across samples/modalities". Ties get
  average ranks (Pearson correlation of the average ranks, as `scipy.stats.spearmanr`).
- **Secondary statistic:** ρ_m(I, s), the same correlation over the 457 rows of one modality m.
- **Bootstrap:** 1,000 resamples of the 457 test rows from `derive_seed(0, "bootstrap", "P25")`.
  - A resampled row brings all three of its (row, modality) pairs (cluster bootstrap by row), because the three pairs
    of a row come from the same sample.
  - The same resamples are used for every intervention, severity and statistic, so every difference is paired.
  - 95% percentile intervals. A resample in which a correlation is undefined (one input constant) is left out of that
    statistic's interval, and the number left out is reported.
- **Comparisons:** Δ(I, s) = ρ(proposed, s) − ρ(I, s) for I ∈ {zero, mean, noise-medium}, and Δ_m(I, s) likewise for
  ρ_m. "Significantly > 0 / < 0" means the 95% CI lies entirely above / below 0.

### Outcome

- **PASS:** at every severity s ∈ {mild, medium, severe},
  - **(a)** the 95% CI of ρ(proposed, s) lies entirely above 0, and
  - **(b)** all three Δ(I, s) are significantly > 0,

  **and (c)**, the secondary guard: at the medium severity, no within-modality Δ_m(I, medium) is significantly < 0
  (3 modalities × 3 interventions = 9 differences).
- **FAIL:** at any severity, the 95% CI of ρ(proposed, s) does not lie entirely above 0 (the proposed CMC is not shown
  to relate to corruption sensitivity), **or** any Δ(I, s) is significantly < 0.
- **NEEDS-JUDGEMENT:** anything else. Examples:
  - (a) holds at every severity and no Δ(I, s) is significantly < 0, but at least one Δ(I, s) is not significant
  - (a) and (b) hold, but (c) does not
  - a primary statistic is undefined

G5 blocks. Supervisor decision 3 (#16) exempts only G2 and G3, so FAIL or NEEDS-JUDGEMENT takes the BLOCKED path.

### Why this form

- **Pooled primary.** The prompt asks for the relationship "across samples/modalities". Pooling includes whether an
  intervention's modality-level ordering agrees with the corruption's, which is part of contribution validity.
- **Within-modality guard (c).** A pooled correlation can be driven by the three modality-level means alone. Guard
  (c) requires the proposed per-sample agreement within each modality not to be significantly worse than any
  conventional intervention's, as G1's secondary condition did for the k-NN shift. It is checked at the medium
  severity only, the reference severity (as noise-medium is for Table 3, G1, G4 and Table 7). That keeps it at 9
  comparisons, like G1's primary.
- **All three severities in (a) and (b).** The experiment defines three severities and Table 9 reports each.
  Requiring all three avoids picking the most favorable severity after the fact.
- **The floor 0** is the analytic null of no monotone association. It is not tuned and not estimated from data. The
  magnitude of ρ is reported as the effect size but is not part of the gate.
- **Spearman as the single primary statistic,** as the prompt asks. Kendall τ_b is reported alongside.

### Reported alongside, not changing G5

- the same rule recomputed with Kendall τ_b
- ρ_m for every intervention, modality and severity, with rules (a) and (b) recomputed within each modality
- proposed − random replacement, and noise mild and severe
- the 5-seed mean ± std of ρ(I, s), where each frozen model uses its own CMC and CS

---

## G6 (P28): does the phenomenon reproduce on MOSEI? Pre-registered in P28

Written on 2026-11-04 at the start of P28, together with `analysis/EXTERNAL_MOSEI_SPEC.md`, before any MOSEI model was
trained and before any MOSEI intervention, prediction or statistic was computed. The only MOSEI evidence seen was the
release audit (format, identity, training-row checks, clip durations; EXTERNAL_MOSEI_SPEC §0).

- **Question** (problem statement §10, Gate 6): "Does the phenomenon reproduce on MOSEI?" If not satisfied: "Narrow
  generalization claims."
- **"The phenomenon"** = the two positive findings the main paper claims on CH-SIMS (supervisor decision 7, #26):
  replacing a modality with a real training sample (i) keeps the representation closer to the natural distribution than
  zero, mean and noise (G1), and (ii) gives more seed-stable modality rankings than they do (G4). This scope was chosen
  by Saanvi on 2026-11-04, before any MOSEI result. The CH-SIMS G5 finding was negative; its rule is recomputed on
  MOSEI and reported, but it does not enter G6.
- **R1 (the G1 rule on MOSEI):** G1's criterion above, unchanged: the 9 primary paired MMD² differences
  proposed − {zero, mean, noise-medium} per modality, and the secondary k-NN condition against zero and noise-medium,
  on the 4,659 MOSEI test rows (EXTERNAL_MOSEI_SPEC §6). Outcome PASS / FAIL / NEEDS-JUDGEMENT exactly as G1 defines.
- **R2 (the G4 rule on MOSEI):** G4's criterion above, unchanged: Δ_I = PA_proposed − PA_I for I ∈ {zero, mean,
  noise-medium} and the 0.5 floor, over the 10 pairs of the 5 MOSEI concatenation seed models, on the MOSEI test rows
  (EXTERNAL_MOSEI_SPEC §8). Outcome PASS / FAIL / NEEDS-JUDGEMENT exactly as G4 defines.
- **Uncertainty:** the shared P28 bootstrap, 1,000 resamples of the test rows from `derive_seed(0, "bootstrap", "P28")`.

### Outcome

- **PASS:** R1 = PASS **and** R2 = PASS.
- **FAIL:** R1 = FAIL **or** R2 = FAIL.
- **NEEDS-JUDGEMENT:** anything else, for example one rule PASS and the other NEEDS-JUDGEMENT, or a rule that cannot be
  evaluated.

G6 blocks (CLAUDE.md, supervisor decision 7): FAIL or NEEDS-JUDGEMENT takes the BLOCKED path.

### Why this form

- Each rule is the CH-SIMS gate unchanged, so "reproduces" means the same pre-registered evidence standard on a second
  dataset. No new threshold is introduced.
- Both rules must pass, because the main paper claims both findings together.
- The proposed intervention on MOSEI uses the multimodal label in place of the missing unimodal labels
  (EXTERNAL_MOSEI_SPEC §5). G6 therefore tests the frozen intervention under that substitution, and the paper says so.

### Reported alongside, not changing G6

- the G5 rule on MOSEI (EXTERNAL_MOSEI_SPEC §11), with every ρ(I, s) and Δ(I, s)
- proposed − random replacement for shift, stability and ρ (the main paper's "not distinguishable from random" claim)
- Table 10 (WCG and CMC–corruption ρ for CH-SIMS and MOSEI), MOSEI baseline performance and the candidate stage mix
