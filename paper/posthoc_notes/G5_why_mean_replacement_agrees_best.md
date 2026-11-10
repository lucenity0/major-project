# Post-hoc note: why mean replacement agrees best with corruption sensitivity (G5, P25)

**Status: post-hoc, not pre-registered.** This was written after G5 was judged FAIL (P25) and after the decision on
#26. It changes no gate, verdict or number. G5 stays FAIL and H4 stays "not supported" (decision 7 in `CLAUDE.md`).
It belongs in the paper's discussion, not in the results.

Numbers: `distribution_preserving_counterfactual_msa/results/posthoc_notes/g5_mechanism.json`, produced by
`experiments/posthoc_g5_mechanism.py` from the committed P19 and P24 prediction files (primary frozen model, 457 test
rows). The script needs no labels.

## In plain words

The G5 test asks: when a method says "the model relies on this modality", does the model suffer more when that
modality is damaged? The damage used (P24) **removes information**: part of the modality is cut out and the rest is
averaged. Mean replacement also **removes information**: the modality is replaced with the training average. Both
push the model's prediction toward neutral, in the same way, so they agree best. Our intervention does something else.
It **adds information**: the modality is swapped for a real clip with the *opposite* sentiment. It answers a different
counterfactual question ("what if this modality said the opposite?" rather than "what if it were missing?"), so it
naturally agrees less with an information-removal test. On top of that, cutting frames out of audio and video barely
changes their time-averaged features, so G5 rests almost entirely on text.

## Evidence

**1. The same pattern appears without labels.** Correlation between each intervention's prediction change and the
occlusion's prediction change (signed, pooled over row × modality pairs). The order matches Table 9 (mean > proposed /
random > zero > noise), so the G5 outcome is not produced by the loss or label code:

| Intervention | Mild | Medium | Severe |
|---|---|---|---|
| Mean | 0.143 | 0.228 | **0.325** |
| Proposed | 0.119 | 0.193 | 0.277 |
| Random training | 0.095 | 0.154 | 0.257 |
| Zero | 0.073 | 0.131 | 0.113 |
| Noise (medium) | 0.068 | 0.046 | 0.037 |

**2. Removal pulls predictions toward neutral.** Text: correlation between the prediction change and the original
prediction (strongly negative = pulled toward the middle of the scale):

| Zero | Mean | Proposed | Random | Severe occlusion | Noise |
|---|---|---|---|---|---|
| −0.95 | −0.89 | −0.72 | −0.62 | −0.56 | −0.01 |

Share of (row, modality) pairs where the intervention and severe occlusion move the prediction the same way: mean
0.600, random 0.577, proposed 0.575, zero 0.562, noise 0.512.

**3. The size of the change does not favour any method.** Within each modality, |Δpred| against |Δpred| under severe
occlusion: proposed 0.225 / 0.112 / −0.039 (text / audio / visual), mean 0.232 / 0.073 / −0.022, random 0.088 / 0.095 /
0.078. An apparent advantage for the proposed method in a pooled version of this comparison came only from the
difference in scale between modalities, so it is not claimed.

**4. G5 is effectively a text test.** Mean |Δpred| under severe occlusion is 0.383 for text, but 0.035 for audio and
0.092 for visual (P24: audio and visual occlusion barely change the error). Audio and visual features are averaged
over time (FEATURE_SPEC), and a voice or face changes little within a short clip, so the average of the remaining 25%
of frames is close to the average of all of them. Text is re-encoded by BERT without the removed tokens, which changes
the meaning.

**5. Mean's advantage grows with severity** (0.143 → 0.228 → 0.325), as removing 75% of a modality approaches
removing all of its information, which is what mean replacement does.

## Suggested wording for the paper (discussion)

> "G5 compares contribution estimates with sensitivity to temporal occlusion, a corruption that removes information.
> Mean replacement also removes information and agrees best with it. The proposed intervention instead substitutes a
> natural sample with the opposite sentiment, a different counterfactual, so agreement with an information-removal
> test is not a neutral benchmark for it. A post-hoc, label-free analysis of the prediction changes supports this
> reading. Because audio and visual features are pooled over time, occlusion barely affects them, and the test rests
> mainly on text. These observations are post hoc. They do not change the pre-registered outcome: H4 is not supported."

## Code checks done at the same time

- **Formulas.** The CMC, corruption-sensitivity, Spearman/Kendall, cluster-bootstrap and G5 code matches its
  pre-registered definitions (`analysis/cmc.py`, `analysis/sensitivity.py`, `analysis/behavioral.py`,
  `corruption/occlusion.py`).
- **Same model and rows.** The original predictions in P19 and P24 are identical.
- **P27** reproduced all 401 gate values. **P30** rebuilt the predictions bit for bit.
