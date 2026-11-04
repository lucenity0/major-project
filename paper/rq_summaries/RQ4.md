# RQ4 — Behavioral validity of the counterfactual contribution

Prompts: P24 (controlled modality corruption), P25 (CMC against corruption sensitivity, Gate G5). Main paper and
all-RQ version.

**Status: Gate G5 FAIL, recorded as a negative result. H4 is not supported. The RQ4 claim is narrowed, with no
redesign** (decision by @lucenity0 on #26, 2026-11-04; decision 7 in `CLAUDE.md`).

## Question and hypothesis

- **RQ4.** Does the resulting counterfactual modality contribution better correspond to observed model sensitivity
  under controlled modality perturbations?
- **H4.** Proposed counterfactual contribution has a stronger relationship with controlled modality corruption
  sensitivity.

## The answer in plain words

**Not supported as stated.** Our method's contribution numbers do not match the damage test better than every usual
method.
- **The damage test (P24).** For each recording, one part (words, voice or face) was partly hidden: a quarter, half
  or three quarters of it. We measured how much the frozen model's error grew. Hiding words clearly hurts, and more
  so the more is hidden. Hiding the voice or face moves the predictions but barely changes the error.
- **The comparison (P25).** For every recording and part, each method's contribution number was compared with how
  much the damage hurt, using a rank correlation.
- **What came out:**
  - All four methods agree with the damage a little (correlations 0.07 to 0.30). Ours does too, clearly above zero at
    every damage level.
  - Ours agrees better than blanking out and adding noise at the medium and strong levels.
  - The "average value" method agrees better than ours at every level, and clearly better at the strongest level.
    This holds for all five model copies, with one exception at the medium level.
  - Swapping in a random real recording agrees exactly as well as ours.
- **The gate.** The pre-registered Gate 5 required ours to beat all three usual methods at every damage level. It
  fails, because the average-value method is significantly better at the strongest level.

So H4 is **not supported**. Our method's contribution numbers have some behavioral validity, more than zeros or noise,
but not more than mean replacement. The selection constraints add nothing over a random real replacement.

**The narrowed claim** (decision 7). Replacing a modality with a real training sample, instead of zeros, the mean or
noise, keeps the representation close to the natural distribution (G1) and gives more seed-stable modality rankings
(G4). However, the targeted counterfactual selection is not distinguishable from a random training replacement (P19,
P20, P25), and its contribution estimates do not track controlled-corruption sensitivity better than mean replacement
(G5).

**The caveat, always stated.** Audio and visual occlusion barely change the error (P24), so the CMC–sensitivity
relationship rests mostly on text.

## Key evidence

**Prediction degradation under temporal occlusion** (P24; test, 457 rows, primary model; mean CS = MAE change [95% CI]):

| Modality | Mild (25%) | Medium (50%) | Severe (75%) |
|---|---|---|---|
| Text | +0.035 [+0.016, +0.055] | +0.065 [+0.034, +0.094] | +0.138 [+0.102, +0.176] |
| Audio | −0.000 [−0.002, +0.001] | +0.001 [−0.002, +0.003] | +0.005 [+0.002, +0.009] |
| Visual | +0.003 [−0.001, +0.007] | +0.006 [−0.001, +0.013] | +0.006 [−0.005, +0.016] |

**H4: CMC–sensitivity Spearman** (P25, Table 9; pooled over 1,371 (test row, modality) pairs, primary model [95%
CI]; 5-seed mean ± std):

| Intervention | Mild | Medium | Severe |
|---|---|---|---|
| Zero | +0.065 [+0.015, +0.112] | +0.136 [+0.085, +0.188] | +0.151 [+0.099, +0.198] |
| Mean | **+0.157 [+0.095, +0.217]** | **+0.227 [+0.166, +0.284]** | **+0.299 [+0.243, +0.360]** |
| Noise (medium) | +0.087 [+0.026, +0.150] | +0.092 [+0.037, +0.150] | +0.098 [+0.039, +0.159] |
| **Proposed** | +0.112 [+0.050, +0.175] | +0.201 [+0.144, +0.261] | +0.235 [+0.178, +0.294] |
| *Random training (reference)* | +0.111 [+0.051, +0.166] | +0.182 [+0.128, +0.239] | +0.245 [+0.196, +0.302] |
| Proposed, 5 seeds | +0.119 ± 0.014 | +0.197 ± 0.012 | +0.218 ± 0.023 |
| Mean, 5 seeds | +0.143 ± 0.012 | +0.214 ± 0.024 | +0.261 ± 0.036 |

**Proposed − other interventions** (paired cluster bootstrap; G5 condition (b) for zero, mean and noise):

| Severity | − Zero | − Mean | − Noise (medium) | − Random (descriptive) |
|---|---|---|---|---|
| Mild | +0.047 [−0.015, +0.110] n.s. | −0.045 [−0.093, +0.003] n.s. | +0.025 [−0.060, +0.111] n.s. | +0.001 [−0.062, +0.064] n.s. |
| Medium | +0.065 [+0.005, +0.124] higher | −0.026 [−0.073, +0.019] n.s. | +0.109 [+0.029, +0.184] higher | +0.018 [−0.046, +0.084] n.s. |
| Severe | +0.084 [+0.021, +0.148] higher | **−0.064 [−0.116, −0.015] lower** | +0.138 [+0.053, +0.221] higher | −0.009 [−0.075, +0.053] n.s. |

**Within one modality** (proposed ρ_m [95% CI]):

| Severity | Text | Audio | Visual |
|---|---|---|---|
| Mild | +0.178 [+0.083, +0.263] | +0.120 [+0.024, +0.213] | −0.029 [−0.127, +0.072] |
| Medium | +0.330 [+0.240, +0.409] | +0.144 [+0.043, +0.246] | −0.036 [−0.125, +0.055] |
| Severe | +0.380 [+0.293, +0.463] | +0.081 [−0.018, +0.173] | +0.022 [−0.062, +0.114] |

At severe, proposed − mean is significantly < 0 within text (−0.071), audio (−0.113) and visual (−0.081) as well.

Sources: `paper/experiment_log/P24.md`, `P25.md`; `paper/tables/table_09_behavioral_validation.md`;
`distribution_preserving_counterfactual_msa/results/p25_cmc_vs_corruption/report.md`.

## Gate outcome

- **G5 (P25): FAIL.** The criterion was pre-registered in P24 (`analysis/GATE_CRITERIA.md`, commit `a545c4d`) before
  any corruption sensitivity existed.
  - (a) The proposed ρ CI lies above 0 at every severity. **Holds.**
  - (b) Proposed − zero, − mean and − noise must be significantly > 0 at every severity. **Not met.** Proposed − mean
    at severe is significantly < 0, which the criterion defines as FAIL.
  - (c) No within-modality difference is significantly < 0 at medium. **Holds.**
  - The same rule with Kendall τ_b also gives FAIL (descriptive).
- **G5 blocked, then resolved.** Supervisor decision 3 exempts only G2 and G3, so P25 took the BLOCKED path. The
  gate's "if not satisfied" action is *"Reconsider contribution validity."*
- **Decision (@lucenity0 on #26, 2026-11-04).** G5 stays FAIL and H4 is not supported. The RQ4 claim is narrowed (above)
  with no redesign and no v2 intervention, because a redesign could not be confirmed on test results already seen
  (SR3). P26–P30 run on the unchanged P14 intervention. G6 (P28) and every stopping rule still block.
- P24 has no gate.

## Caveats

1. **The correlations are weak for every method** (ρ ≤ 0.30) and draw mostly on text. Voice and face occlusion barely
   change the frozen model's error (P24), and within visual no method's ρ differs clearly from 0.
2. **One corruption family.** Temporal occlusion removes part of a modality. Mean replacement also removes
   information (it inserts an uninformative typical value), while the proposed and random replacements insert another
   sample's information. The corruption may therefore resemble mean replacement more in kind. This reading was not
   tested, and P24 deliberately kept the mechanisms separate. It does not change the gate outcome.
3. **Not distinguishable from a random training replacement**, as in RQ3 (P19, P20, P23). Using any real training
   sample accounts for the proposed intervention's behavior here. The selection constraints do not visibly add to it.
4. **The smaller distribution shift did not carry over.** The proposed intervention shifts the distribution much less
   than mean replacement (RQ1, G1 PASS), but relates less strongly to corruption sensitivity.
5. **The CIs hold the 5 frozen models fixed.** The 5-seed spread is reported next to them and shows the same order.
6. **Wording.** This is behavioral validation, an agreement diagnostic. It is not causal evidence (SR4), and
   corruption sensitivity is not ground truth for contribution.
