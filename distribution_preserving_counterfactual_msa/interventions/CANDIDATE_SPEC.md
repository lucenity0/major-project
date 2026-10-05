# Distribution-preserving counterfactual replacement (P14): specification

Committed and pushed **before** final candidates were generated, under the protocol's Important Implementation Note
and SR3. Thresholds were chosen on training and validation evidence only, in
`results/p14_candidate_replacements/spec_evidence.json` (`experiments/p14_spec_evidence.py`, which touches no test row).
Implemented in `interventions/counterfactual.py`.

## 1. What the intervention does

For an original sample x and a target modality m, the counterfactual input X′ = x with its raw pooled
representation r_m(x) replaced by r_m(c), where c is a **naturally occurring training sample**. The other two
modalities are unchanged. The frozen baseline (`FROZEN.md`) gives ŷ_CF,m = f(X′).

Because r_m(c) is a real training representation, the replacement is distribution-preserving per modality by
construction. Selection makes it change the target sentiment attribute while staying as close as possible to
r_m(x) and to x's context.

## 2. What selection may use (SR2, SR5)

| Information | Used for | Source |
|---|---|---|
| Candidates' CH-SIMS unimodal labels l_T, l_A, l_V | attribute-change and non-target constraints | **training rows only**, as semantic supervision (not ground truth) |
| Original x's unimodal attributes | direction of change, non-target constraint | **frozen probe estimates** ŝ_T, ŝ_A, ŝ_V. Never x's labels. |
| Original x's metadata | context and nuisance constraints | source video ID, token count, clip duration (P01 manifest) |
| Distances | ranking | z-space of modality m (frozen training normalization) |

- **Candidate pool:** the 1,367 usable training rows (after the committed exclusions), excluding x itself and any
  training row with an identical r_m (released duplicates). **No validation or test sample is ever a candidate.**
- **Probes:** for each modality m, a ridge regression from z_m(x) to l_m, fitted on the training rows. Alpha is
  chosen by validation MSE over {0.1, 1, 10, 100, 1000, 10000}.

| Probe | Selected alpha | Validation Pearson r |
|---|---:|---:|
| Text | 1000 | 0.703 |
| Audio | 1000 | 0.094 |
| Visual | 100 | 0.548 |

The audio probe is weak (see §6).

## 3. Constraints (per original x and target m)

| ID | Constraint | Text | Audio | Visual |
|---|---|---|---|---|
| H1 | Pool | training rows; not x; not a duplicate of x | same | same |
| H2 | **Target attribute changes** | with d = −sign(ŝ_m(x)) (and +1 if ŝ_m = 0): l_m(c) · d ≥ δ, i.e. the candidate's training label lies on the **opposite side** of x's estimated attribute by at least **δ = 0.4** (two label steps) | same | same |
| H3 | **Nuisance match** | token-count ratio tokens(c) / tokens(x) ∈ [0.5, 2] | clip-duration ratio ∈ [0.5, 2] | clip-duration ratio ∈ [0.5, 2], and c is **not** `visual_degenerate` (failed face tracking) |
| H4 | **Non-target attributes kept** | for both k ≠ m: \|l_k(c) − ŝ_k(x)\| ≤ **ε = 0.4** | same | same |
| C | **Context** | same source video as x (same film or show, so likely the same speakers and scene) is preferred | same | same |

- **Distance:** d(x, c) = ‖z_m(c) − z_m(x)‖₂ in modality m's z-space (the P13 metric space).
- **Matching score:** exp(−d² / (2σ_m²)) ∈ (0, 1], where σ_m is the P13 bandwidth (median pairwise training distance:
  text 38.68, audio 7.69, visual 26.71).

## 4. Selection rule and fallbacks (applied in order; the first non-empty stage wins)

| Stage | Pool restriction | Constraints |
|---|---|---|
| S1 | same source video | H1 + H2 + H3 + H4 |
| S2 (fallback) | any training video | H1 + H2 + H3 + H4 |
| S3 (fallback) | same source video | H1 + H2 + H3 (H4 dropped) |
| S4 (fallback) | any training video | H1 + H2 + H3 |
| S5 (fallback) | any training video | H1 + H2 (nuisance relaxed) |
| none | — | no counterfactual. The sample is logged and excluded from counterfactual analyses for that modality. |

- **Within a stage:** the candidate with the smallest d. Ties go to the lowest row index.
- **Weak match:** a flag set when d > σ_m, meaning the match is no closer than a typical random training pair. The
  candidate is kept, flagged, and reported. Main analyses use all counterfactuals; sensitivity analyses can exclude
  weak matches and fallbacks S3–S5.
- **Candidate reuse is allowed.** Each original independently gets its nearest eligible candidate, and reuse
  statistics are reported.
- **Logged per original and modality:** candidate ID, stage (fallback), distance, matching score, weak-match flag,
  direction d, and the number of eligible candidates.

## 5. Threshold choice (training and validation evidence only)

- **δ = 0.4** was fixed a priori (two label steps on the opposite side). δ = 0.6 was evaluated for information only.
- **ε = 0.4:** the smallest value in {0.4, 0.6, 0.8} for which at least 80% of validation originals are matched
  in S1 or S2 for every modality. This rule was fixed before the evidence script ran.

Validation evidence at δ = 0.4, ε = 0.4:

| Modality | Matched in S1 or S2 | Same video (S1) | Weak matches | True flip rate | Mean true target change | Mean true non-target drift | Distinct candidates / originals |
|---|---:|---:|---:|---:|---:|---:|---|
| Text | 1.00 | 0.52 | 0.18 | 0.86 | 1.05 | 0.55 | 174 / 455 |
| Audio | 0.97 | 0.34 | 0.14 | 0.67 | 0.81 | 0.49 | 118 / 455 |
| Visual | 1.00 | 0.46 | 0.21 | 0.78 | 1.14 | 0.48 | 163 / 455 |

## 6. Known limitations, stated before results

- **Weak audio probe** (validation r = 0.09). The direction of the audio change is often set by a near-uninformative
  estimate. The audio flip rate is therefore lower: 0.67 on validation.
- **Candidate reuse.** Nearest-neighbour hubness means a minority of training samples serve many originals. This may
  raise set-level MMD in P16, because repeated candidates concentrate probability mass.
- **Context is approximate.** Same source video is used as a proxy for speaker and scene; CH-SIMS has no speaker
  IDs. About half the matches are cross-video, from S2.
- **The intervention swaps pooled representations, not media.** P15's human inspection judges the actual clips.

## 7. Random training replacement (reference, not the method)

To give P16–P18 a principled null for "replacing with an unrelated sample", each original and target modality also
gets one **random** candidate.
- **Draw:** uniform from the same training pool, excluding x and its duplicates, with no constraints.
- **RNG:** `numpy.random.default_rng(derive_seed(0, "P14-random", modality))`, drawn over all usable rows in
  manifest order.
- **Storage:** saved alongside the proposed candidates, so P16–P18 use identical draws.
