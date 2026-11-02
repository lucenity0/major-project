# RQ1 — Distribution shift of modality interventions

Prompts: P10 (zero masking), P11 (mean replacement), P12 (noise), P13 (shift of the conventional interventions),
P16 (comparison with the proposed intervention, Gate G1). Main paper and all-RQ version.

## Question and hypothesis

- **RQ1.** To what extent do conventional modality interventions introduce distributional artifacts that affect
  multimodal sentiment predictions?
- **H1.** Conventional zero/mean/noise interventions introduce greater distributional deviation than the proposed
  intervention.

## The answer in plain words

The usual ways of "switching off" one modality all produce data that the model never sees in practice.
- **Zeros:** filling a modality with zeros is by far the worst, especially for voice and face.
- **Average:** replacing every sample with the average squeezes all of them onto a single point.
- **Noise:** adding noise pushes the data away from the real data, and more noise pushes it further.

The model's predictions also move when this is done, most of all with zeros: on the face modality the prediction
moves by about 1.5 points on a scale from −1 to +1. Our method instead swaps in a real recording from the training
set. It disturbs the data much less than every usual method, in every modality. Its shift is about 3 times smaller
than the closest usual method for text and voice, and about 40 times smaller for the face. So H1 is supported, and
the decision gate for this question (G1) passed. The shift of the proposed method is small but not zero. Whether the
lower shift gives a more trustworthy measure of each modality's contribution is a separate question, answered by RQ3
and RQ4.

## Key evidence

Distribution shift on the 457 CH-SIMS test rows, in the training-normalized z-space. Metrics were pre-registered in
P13 (`analysis/SHIFT_METRICS.md`). 95% CIs come from 1,000 paired bootstrap resamples (P16 seed). MMD² is the
unbiased squared Maximum Mean Discrepancy (lower = closer to the original distribution). The k-NN shift is the change
in mean distance to the 5 nearest training samples (> 0 = moved away from the training data).

| Modality | Intervention | MMD² [95% CI] | k-NN shift [95% CI] | Prediction shift [95% CI] | MAE change [95% CI] |
|---|---|---|---|---|---|
| Text | Zero | 0.4836 [0.4793, 0.4896] | +5.64 [+5.31, +5.95] | 0.410 [0.385, 0.438] | +0.158 [+0.123, +0.194] |
| Text | Mean | 0.0530 [0.0516, 0.0565] | −10.33 [−10.66, −10.02] | 0.375 [0.349, 0.400] | +0.139 [+0.103, +0.173] |
| Text | Noise (medium) | 0.0294 [0.0297, 0.0309] | +10.76 [+10.66, +10.86] | 0.202 [0.187, 0.215] | +0.029 [+0.011, +0.049] |
| Text | **Proposed** | **0.0089** [0.0085, 0.0125] | −1.73 [−2.04, −1.39] | P19 | P19 |
| Audio | Zero | 1.4531 [1.4366, 1.4709] | +9.28 [+9.19, +9.35] | 0.442 [0.431, 0.453] | +0.090 [+0.056, +0.121] |
| Audio | Mean | 0.0615 [0.0578, 0.0671] | −1.32 [−1.40, −1.24] | 0.062 [0.057, 0.066] | +0.007 [+0.000, +0.013] |
| Audio | Noise (medium) | 0.0339 [0.0324, 0.0372] | +2.39 [+2.32, +2.46] | 0.049 [0.046, 0.052] | +0.009 [+0.004, +0.014] |
| Audio | **Proposed** | **0.0115** [0.0099, 0.0158] | −0.24 [−0.32, −0.16] | P19 | P19 |
| Visual | Zero | 1.5703 [1.5490, 1.5916] | +114.66 [+114.37, +114.95] | 1.543 [1.517, 1.571] | +0.405 [+0.338, +0.472] |
| Visual | Mean | 0.0935 [0.0848, 0.1046] | −3.11 [−3.40, −2.83] | 0.200 [0.185, 0.214] | +0.048 [+0.028, +0.070] |
| Visual | Noise (medium) | 0.0852 [0.0831, 0.0901] | +17.32 [+17.14, +17.49] | 0.117 [0.108, 0.125] | +0.017 [+0.004, +0.028] |
| Visual | **Proposed** | **0.0021** [0.0014, 0.0065] | −0.59 [−0.95, −0.26] | P19 | P19 |
| All | *Valid vs test, no intervention* | −0.0002 to +0.0001 | −0.12 to +0.11 | — | — |
| All | *Random training replacement* | −0.0006 to +0.0005 | −0.14 to +0.14 | — | — |

- **Sources:**
  - prediction shift and MAE change: frozen baseline, primary seed, P10–P12 `results.json`
  - shift: `results/p16_compare_distribution_shift/shift.json` (conventional point estimates identical to P13)
- **Not yet available:** the proposed intervention's prediction effects are its counterfactual contribution
  estimates, computed in P19.

**H1 test (Gate G1, pre-registered in P14):** paired differences Δ MMD² = proposed − conventional.

| Versus | Text | Audio | Visual |
|---|---|---|---|
| Zero | −0.4747 [−0.4791, −0.4688] | −1.4416 [−1.4592, −1.4235] | −1.5682 [−1.5890, −1.5449] |
| Mean | −0.0441 [−0.0464, −0.0406] | −0.0500 [−0.0545, −0.0451] | −0.0914 [−0.1007, −0.0826] |
| Noise (medium) | −0.0205 [−0.0220, −0.0178] | −0.0224 [−0.0260, −0.0180] | −0.0831 [−0.0879, −0.0784] |

Effect size, as a ratio of point estimates (conventional MMD² ÷ proposed MMD²):

| Versus | Text | Audio | Visual |
|---|---:|---:|---:|
| Noise (medium) | 3.3× | 3.0× | 41× |
| Mean | 6.0× | 5.4× | 45× |
| Zero | 54× | 127× | 749× |

## Gate outcome

**G1: PASS.**
- All 9 primary differences have 95% CIs entirely below 0.
- The proposed intervention's k-NN shift is significantly lower than zero masking's and noise-medium's in every
  modality. Mean replacement is excluded from that comparison, as pre-registered, because its shift is negative by
  construction.
- **Pre-registered reuse sensitivity** (descriptive, does not change G1): excluding test originals whose candidate is
  highly reused gives the same pattern. 9 of 9 differences stay significantly < 0, and the proposed MMD² becomes
  0.0075 / 0.0089 / 0.0014.

## Caveats

1. **Lower, not zero.**
   - The proposed shift is above a random training replacement and natural validation–test variation (both ≈ 0).
   - In text and audio it is above the mildest noise level (0.0006 / 0.0011), though not in visual (0.0060).
   - Two plausible contributors (not tested separately): the deliberate change of the target sentiment, and
     candidate reuse (hubness; reuse accounts for 16–32% of the proposed MMD² in the sensitivity analysis).
2. **Centralisation.** The proposed k-NN shift is slightly negative: replacements sit a little closer to the training
   data than test originals do, probably because frequently chosen candidates are central. A random training
   replacement shows no such effect.
3. **"Affect predictions" is descriptive here.**
   - Larger shifts go together with larger prediction changes; zero masking is the extreme.
   - P10–P13 do not separate the effect of the artificial shift from the effect of removing the modality's
     information. RQ3 and RQ4 address that.
   - No causal claim is made (SR4).
4. **Lower shift is not better attribution.** That is RQ3/RQ4's question.
5. **Semantic minimality.** P15's human inspection found the replacements unsound: they change more than the target
   attribute. RQ2 is therefore excluded from the main paper, and the main paper should state this as a limitation of
   the proposed intervention.
6. **Metric notes.**
   - Near zero, the bootstrap U-statistic is biased upward, so some CIs lie above their point estimate (P13 log).
   - Visual distances are dominated by a few directions (P04).
   - A leave-one-out implementation bug in the k-NN metric was found and fixed before P16 used it; P13 is unaffected.
