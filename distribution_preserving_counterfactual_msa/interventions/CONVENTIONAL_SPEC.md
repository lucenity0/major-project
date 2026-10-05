# Conventional interventions (P10–P12): definitions

Committed in P10 before any intervention was applied or evaluated. Under SR3 these definitions never change after
results are observed. P10 implements zero masking, P11 mean replacement and P12 Gaussian noise, exactly as written
here.

## Common rules

- **Space.** Each intervention replaces the **raw pooled representation** r_m of exactly one target modality
  m ∈ {text, audio, visual} (`features/FEATURE_SPEC.md` §6). The other two modalities are passed unchanged.
- **Model.** The frozen multimodal baseline (`FROZEN.md`). Its input is r → frozen z-score → concatenation → head.
  It is never retrained.
- **Samples.** All 457 test rows (protocol Experiment 5: "every test sample"). Training statistics come from the
  1,367 usable training rows (`common.features.usable`).
- **Models evaluated.** All 5 frozen seed models. Headline numbers use the primary model (seed 0), and the 5-seed
  mean ± std is reported alongside.
- **Saved per sample:** the original and intervened predictions of every frozen model. Losses are recomputed from
  predictions and the released labels, so P19 needs no re-run and labels are never stored in the repository.

## Definitions

| Intervention | r_m is replaced by | Parameters (training split only) |
|---|---|---|
| **Zero masking** (P10) | the zero vector 0 | none |
| **Mean replacement** (P11) | μ_m, the per-dimension mean of r_m over the training rows | μ_m is saved as an artifact with its SHA-256. It equals the mean in `features/normalization_train.json`. |
| **Gaussian noise** (P12) | r_m + ε, with ε_d ~ N(0, (s · σ_{m,d})²) independent per sample and dimension | σ_m is the per-dimension standard deviation of r_m over the training rows, as in `normalization_train.json`. Severities: **mild s = 0.5, medium s = 1.0, severe s = 2.0**. |

**Noise randomness.** One draw per sample and condition. The RNG is
`numpy.random.default_rng(derive_seed(0, "P12", modality, severity))`, drawn for the test rows in manifest order.
**Table 3 shows the medium severity.** Mild and severe are reported in the P12 results.

## Outcomes, per intervention × modality (× severity)

Let ŷ be the prediction on the original sample and ŷ' the prediction on the intervened sample.

- **Prediction shift:** the mean of |ŷ' − ŷ| over the test rows.
- **MAE change:** MAE(ŷ') − MAE(ŷ), using the MAE definition of Table 2 (MMSA: clipped to [−1, 1]).
- **Uncertainty:** a 95% bootstrap CI for both, with 1,000 resamples of test rows, on the primary model. The RNG is
  `derive_seed(0, "bootstrap", <prompt>)`.
- **Distribution shift:** computed in P13, under definitions P13 pre-registers.
- **Interpretation (SR4):** these are prediction changes under an intervention. They are not causal effects and not
  yet contribution estimates.
