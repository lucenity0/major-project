# RQ3 — Stability and consistency of modality attribution

Prompts: P19 (counterfactual contribution estimates), P20 (attribution stability, Gate G4), P21 (gating model), P22
(attention model), P23 (weight–contribution gap). Main paper and all-RQ version.

## Question and hypothesis

- **RQ3.** Does distribution-preserving intervention produce more stable and semantically consistent modality
  attribution than conventional intervention methods?
- **H3.** Proposed counterfactual contribution is more stable across intervention variants and random seeds.

## The answer in plain words

Partly yes, on stability.
- **The measure.** For every test recording we measured how much the frozen sentiment model's error grows when one
  part (words, voice or face) is replaced. Every method agrees that the words matter most and the voice least, except
  blanking out, which puts the face first.
- **Stability across model copies.** When the same test is repeated with five copies of the model trained from
  different random starting points, our method gives the most repeatable ordering of the three parts for each
  recording. The pre-registered gate (G4) passed. The lead over the "average value" method is small, though, and
  much of it comes from our method ordering most recordings the same way.
- **Stability across architectures.** Our method's ordering also changes least when the main model is swapped for
  the gating or attention model.
- **Learned shares.** Two simple models that learn their own shares for words, voice and face (P21, P22) agree only
  weakly with any method's numbers. Our method agrees no better than the usual methods, and by the gap measure
  slightly worse. This mostly reflects that the learned shares stay close to one third each, and learned shares are
  not a reliable reference.
- **What stays open.** Our method's estimates are not distinguishable from swapping in a random real training
  recording. "Semantically consistent" cannot be claimed in the main paper, because the human check of the
  replacements (P15) found them unsound and RQ2 was excluded.

So H3 is supported for random seeds (G4 PASS), with the caveats below. Whether the estimates are *valid* is RQ4
(P25).

## Key evidence

**Counterfactual contribution estimates** (P19, Table 7; frozen baseline, primary model, 457 test rows, mean [95%
CI]). CMC_m = L(y, ŷ_CF,m) − L(y, ŷ), positive = error increased; C_m = |CMC_m| / Σ_k |CMC_k|.

| Intervention | Text CMC | Audio CMC | Visual CMC | C (T / A / V) |
|---|---|---|---|---|
| Zero | +0.158 [+0.119, +0.199] | +0.090 [+0.059, +0.121] | +0.405 [+0.342, +0.475] | 0.30 / 0.25 / 0.45 |
| Mean | +0.139 [+0.102, +0.175] | +0.007 [+0.000, +0.013] | +0.048 [+0.027, +0.072] | 0.54 / 0.13 / 0.33 |
| Noise (medium) | +0.029 [+0.011, +0.047] | +0.009 [+0.004, +0.014] | +0.017 [+0.004, +0.030] | 0.49 / 0.17 / 0.35 |
| **Proposed** | **+0.247 [+0.199, +0.295]** | **+0.011 [+0.004, +0.017]** | **+0.107 [+0.079, +0.136]** | 0.56 / 0.10 / 0.34 |
| *Random training (reference)* | +0.212 [+0.168, +0.254] | +0.008 [−0.002, +0.017] | +0.089 [+0.062, +0.118] | 0.53 / 0.14 / 0.33 |

**H3: seed stability** (P20, Table 8). Agreement of the per-sample modality ranking (by |CMC_m|) between two of the 5
frozen seed models, mean over the 10 model pairs and 457 rows [95% CI]. Chance: ρ = τ = 0, PA = 0.5.

| Intervention | Spearman | Kendall | Ranking agreement (PA) | Proposed − this (PA) |
|---|---|---|---|---|
| Zero | 0.352 [0.320, 0.382] | 0.334 [0.304, 0.361] | 0.630 [0.616, 0.642] | +0.184 [+0.165, +0.203] |
| Mean | 0.606 [0.572, 0.639] | 0.565 [0.532, 0.596] | 0.776 [0.760, 0.791] | +0.037 [+0.020, +0.055] |
| Noise (medium) | 0.473 [0.440, 0.509] | 0.431 [0.400, 0.466] | 0.704 [0.687, 0.721] | +0.109 [+0.088, +0.131] |
| **Proposed** | **0.683 [0.653, 0.713]** | **0.641 [0.612, 0.670]** | **0.813 [0.798, 0.828]** | — |
| *Random (reference)* | 0.608 [0.579, 0.639] | 0.563 [0.535, 0.594] | 0.771 [0.757, 0.787] | +0.042 [+0.022, +0.059] |

**Learned weight against contribution** (P23, Supplementary S3). Each model's weights against its own normalized CMC,
primary model, 457 rows [95% CI]. WCG = (1/3) Σ_m |w_m − C_m|, lower = closer.

| Model | Intervention | Spearman | Ranking agreement | WCG | WCG of equal weights |
|---|---|---|---|---|---|
| Gating | Zero | +0.189 [+0.123, +0.253] | 0.584 [0.554, 0.613] | 0.193 [0.183, 0.201] | 0.195 |
| Gating | Mean | +0.252 [+0.196, +0.307] | 0.602 [0.577, 0.627] | 0.210 [0.201, 0.219] | 0.226 |
| Gating | Noise (medium) | +0.282 [+0.220, +0.342] | 0.613 [0.587, 0.640] | 0.197 [0.187, 0.207] | 0.212 |
| Gating | **Proposed** | +0.179 [+0.118, +0.247] | 0.570 [0.542, 0.598] | 0.231 [0.222, 0.240] | 0.245 |
| Attention | Zero | +0.281 [+0.222, +0.343] | 0.621 [0.594, 0.649] | 0.198 [0.190, 0.206] | 0.215 |
| Attention | Mean | +0.351 [+0.293, +0.408] | 0.651 [0.625, 0.676] | 0.208 [0.200, 0.216] | 0.233 |
| Attention | Noise (medium) | +0.315 [+0.254, +0.380] | 0.633 [0.605, 0.664] | 0.186 [0.177, 0.194] | 0.204 |
| Attention | **Proposed** | +0.335 [+0.278, +0.397] | 0.651 [0.625, 0.679] | 0.225 [0.217, 0.234] | 0.247 |

- **Proposed − others, WCG:** significantly higher (further) than zero, mean and noise for both models, by +0.017 to
  +0.040. Not different from random.
- **Proposed − others, PA:** gating lower than mean (−0.033) and noise (−0.044). Attention: no significant
  difference.

**Consistency across architectures** (P23, descriptive): per-sample ranking agreement between each model's own CMC
and the frozen baseline's CMC (seed 0 vs seed 0) [95% CI].

| | Zero | Mean | Noise (medium) | Proposed | Random |
|---|---|---|---|---|---|
| Gating vs frozen | 0.591 [0.562, 0.616] | 0.677 [0.651, 0.703] | 0.608 [0.581, 0.636] | **0.767** [0.743, 0.791] | 0.708 [0.681, 0.731] |
| Attention vs frozen | 0.516 [0.491, 0.545] | 0.717 [0.694, 0.742] | 0.625 [0.597, 0.654] | **0.790** [0.768, 0.812] | 0.742 [0.717, 0.766] |

Sources: `paper/experiment_log/P19.md`, `P20.md`, `P23.md`; `paper/tables/table_07_counterfactual_contribution.md`,
`table_08_attribution_stability.md`, `supp_s3_weight_contribution_gap.md`.

## Gate outcome

- **G4 (P20): PASS.** Pre-registered in `analysis/GATE_CRITERIA.md` before any stability statistic:
  - all three PA differences (proposed − zero, − mean, − noise) are significantly > 0
  - the proposed PA's CI lies above chance (0.5)
  - Spearman and Kendall give the same result (descriptive)
- **P19, P21, P22 and P23 have no gate.** P23's weight–contribution comparison is an agreement diagnostic and was
  pre-registered as descriptive (`analysis/WCG_SPEC.md`).

## Caveats

1. **The stability lead over mean replacement is small and mostly population-level** (P20).
   - Proposed − mean is +0.037 in PA.
   - The proposed method ranks most samples T > V > A, so two *different* samples already agree on 0.697 (mean: 0.658).
   - Seed stability above that reference is similar for every intervention except zero (+0.105 to +0.118; zero
     +0.158).
   - The same may hold for the cross-architecture agreement, for which no such reference was pre-registered.
2. **Not distinguishable from a random training replacement.**
   - Proposed CMC equals random in every modality (P19).
   - It is only slightly more stable (+0.042 PA; P20).
   - It agrees with learned weights equally (P23).
   - So most of the effect comes from using any real training sample, not from the selection constraints.
3. **"Semantically consistent" is not established in the main version.** P15's inspection found the replacements
   unsound, RQ2 is excluded from the main paper (supervisor decision, #16), and P23's agreement with learned weights
   is weak for every intervention.
4. **Learned weights are a weak reference** (P21–P23).
   - The gate's per-sample pattern was largely present at initialisation (P21).
   - The two architectures agree on the most-weighted modality for only about half of the samples (P22).
   - Learned weights are barely closer to any intervention's contributions than equal weights.
   - Disagreement with them is not evidence against any intervention, and agreement would not have shown faithfulness.
5. **"Across intervention variants" was read as "across intervention choices".** The proposed selection is
   deterministic. Stability over alternative valid candidates (for example the second-nearest) was not tested, and
   would need a new pre-registration (P20, open concern 3).
6. **Three modalities give coarse per-sample rankings**, and audio is last in most samples. The CIs hold the 5 models
   fixed.
7. **Wording.** CMC is a counterfactual contribution estimate and WCG an agreement diagnostic. No causal claim is made
   (SR4).
