# Supervisor checkpoint — after Phase 6

**Evidence required (protocol):** "Weight–contribution agreement/disagreement analysis."

**Status: present.**
- **Two comparison models (P21, P22).** A simple gating model and a simple attention model were trained with the
  frozen baseline's protocol. Their per-sample modality weights were saved, and the models are frozen.
- **The weight–contribution comparison (P23).** Each model's weights were compared with its **own** counterfactual
  contribution estimates under every intervention: WCG, Spearman, Kendall and pairwise ranking agreement, with CIs and
  5-seed summaries. A secondary block compares the weights with the frozen baseline's CMC.
- **No gate in Phase 6.** Every analysis was pre-registered as descriptive: `models/GATING_SPEC.md`,
  `models/ATTENTION_SPEC.md` and `analysis/WCG_SPEC.md`, each committed and pushed before its results.
- **Main version.** Phase 6 belongs to RQ3, which P23 completes: `paper/rq_summaries/RQ3.md`.

## Learned modality importance (P21, P22)

Sources: `paper/experiment_log/P21.md`, `P22.md`; `results/p21_gating_model/report.md`,
`results/p22_attention_model/report.md`; notes in `paper/tables/supp_s3_weight_contribution_gap.md`.

- **Gating model:** w = softmax(W_g [z_T ; z_A ; z_V]), one linear gate. **Attention model:** α = softmax over one
  additive-attention score per modality, with the scorer shared by the modalities.
- Neither has a reliability, uncertainty or trust module, an auxiliary loss or a GNN (SR6). Both use the same
  features, splits, grid, seeds and validation-only selection as the frozen baseline.

| Model | Test MAE (5 seeds) | Mean weight T / A / V (primary) | Normalised entropy | Same top modality across seeds |
|---|---|---|---|---|
| Gating | 0.413 ± 0.009 | 0.337 / 0.323 / 0.341 | 0.921 | 0.544 |
| Attention | 0.408 ± 0.005 | 0.363 / 0.283 / 0.354 | 0.970 | 0.662 |
| *Frozen baseline* | 0.399 ± 0.004 | — | — | — |

- **Both weight patterns are close to uniform.**
- **Gating:** its per-sample pattern was largely present at initialisation (P21, post-hoc).
- **Attention:** its pattern was learned in training (P22, pre-registered).
- **The two models agree on the most-weighted modality for 0.498 ± 0.034 of the test samples.**

## Weight–contribution agreement and disagreement (P23)

Source: `paper/experiment_log/P23.md`, `results/p23_weight_contribution_gap/report.md`,
`paper/tables/supp_s3_weight_contribution_gap.md`, figures F6 and F7 in `figures/p23_weight_contribution_gap/`.

- **Which CMC.** Each model's **own** CMC: P19's intervened inputs, unchanged, run through the gating and attention
  models. Saanvi, after consulting a teammate, chose this before any computation. The frozen baseline's CMC is a
  secondary block.
- **Normalization.** w_m (softmax) and C_m = |CMC_m| / Σ_k |CMC_k| both sum to 1 per sample, so they are compared
  directly. Two references are reported to separate agreement from the difference in spread (weights near 1/3, C
  from 0 to 1):
  - the WCG of equal weights
  - weights and contributions paired at random

**Primary model, 457 test rows [95% CI].**

| Model | Intervention | Spearman | Kendall | Ranking agreement | WCG | WCG of equal weights |
|---|---|---|---|---|---|---|
| Gating | Zero | +0.189 [+0.123, +0.253] | +0.181 [+0.122, +0.239] | 0.584 [0.554, 0.613] | 0.193 [0.183, 0.201] | 0.195 |
| Gating | Mean | +0.252 [+0.196, +0.307] | +0.224 [+0.172, +0.274] | 0.602 [0.577, 0.627] | 0.210 [0.201, 0.219] | 0.226 |
| Gating | Noise (medium) | +0.282 [+0.220, +0.342] | +0.252 [+0.197, +0.306] | 0.613 [0.587, 0.640] | 0.197 [0.187, 0.207] | 0.212 |
| Gating | **Proposed** | +0.179 [+0.118, +0.247] | +0.156 [+0.099, +0.216] | 0.570 [0.542, 0.598] | 0.231 [0.222, 0.240] | 0.245 |
| Attention | Zero | +0.281 [+0.222, +0.343] | +0.258 [+0.202, +0.314] | 0.621 [0.594, 0.649] | 0.198 [0.190, 0.206] | 0.215 |
| Attention | Mean | +0.351 [+0.293, +0.408] | +0.309 [+0.255, +0.363] | 0.651 [0.625, 0.676] | 0.208 [0.200, 0.216] | 0.233 |
| Attention | Noise (medium) | +0.315 [+0.254, +0.380] | +0.279 [+0.223, +0.340] | 0.633 [0.605, 0.664] | 0.186 [0.177, 0.194] | 0.204 |
| Attention | **Proposed** | +0.335 [+0.278, +0.397] | +0.309 [+0.256, +0.364] | 0.651 [0.625, 0.679] | 0.225 [0.217, 0.234] | 0.247 |

**Agreement:**
- **Weak but real.** For every intervention and both models, the per-sample agreement is above chance (PA 0.57–0.65
  against 0.5) and above the random-pairing reference.
- **Across samples.** A sample on which a model weights a modality more tends to have a larger contribution from it
  (ρ +0.17 to +0.43 per modality).
- **Attention, set level.** The attention model's mean weights order the modalities T > V > A, as its own
  contributions do under every intervention.

**Disagreement:**
- **Barely better than equal weights.** The learned weights are closer to the contributions than equal weights by
  only 0.003–0.025 (gating under zero masking: no closer).
- **The proposed intervention does not agree better than the conventional ones.**
  - Its WCG is the largest for both models (proposed − zero / mean / noise: +0.017 to +0.040, all significant).
  - For the gating model its ranking agreement is lower than mean's and noise's.
  - It does not differ from a random training replacement.
  - Most of the WCG gap reflects its more concentrated contribution profile (text ≈ 0.55–0.60), set against weights
    that stay near 1/3. Equal weights also do worst under the proposed intervention.
- **Learned weights do not track another model's contributions.** Gating weights against the frozen baseline's CMC
  are at chance (PA 0.47–0.53). The attention model's apparent agreement comes from the shared population order.
- **The gating model's set-level order disagrees with its own contributions.** Its mean weights put visual first,
  while its contributions put text first.

**Cross-architecture consistency of CMC** (descriptive). Per-sample ranking agreement between each model's own CMC
and the frozen baseline's CMC:
- proposed 0.767 / 0.790 (gating / attention), the highest
- random 0.708 / 0.742
- mean 0.677 / 0.717
- zero 0.591 / 0.516, the lowest

Visual zero masking is strongly model-dependent: CMC +0.447 for gating, +0.033 for attention and +0.405 for the frozen
baseline.

## Gate outcomes so far

| Gate | Prompt | Outcome |
|---|---|---|
| SR1 alignment | P02 | FAIL under pre-registered criteria → resolved by supervisor decision (#3) |
| P15 inspection soundness | P15 | unsound → closed, not passed (supervisor decision, 2026-10-27, #16) |
| G1 distribution shift | P16 | **PASS** |
| G2 semantic minimality | P17 | **PASS** (recorded; audio margin narrow) |
| G3 cross-modal leakage | P18 | **FAIL** (recorded, not blocking, decision 3) |
| G4 attribution stability | P20 | **PASS** |
| — (Phase 6 has no gate) | P21–P23 | descriptive, pre-registered |

## Open concerns

1. **Learned weights are a weak reference for modality contribution.**
   - The gate's pattern was largely inherited from its initialisation (P21).
   - The two architectures disagree with each other (P22).
   - The weights are near uniform and barely beat equal weights against any intervention (P23).
   - Experiment 12 therefore cannot confirm or refute the proposed intervention. The paper should present it as an
     agreement diagnostic and say so.
2. **WCG mixes agreement with concentration.** An intervention with a flatter contribution profile gets a lower WCG
   against near-uniform weights. WCG comparisons across interventions should be read with the ranking statistics and
   the equal-weights reference. Table 10 (P28) asks for a "CH-SIMS WCG" per method; P28 will have to pre-register
   which model's WCG goes there and carry this caveat.
3. **The proposed intervention behaves like a random training replacement** in CMC (P19), agreement with learned
   weights (P23) and, nearly, stability (P20). Most of its advantage over zero, mean and noise comes from using a real
   sample rather than from the selection constraints.
4. **The cross-architecture result is a point in favour, but it is descriptive.** No random-pairing reference was
   pre-registered for it, and P20 showed that part of the proposed method's stability is population-level.
5. **Carried over:** the G3 visual leakage result, RQ2 excluded from the main paper, and P20's open concerns (small
   lead over mean, intervention variants read as choices).

## Decisions needed from the supervisor

None blocking. P24 (controlled corruption) is next. For awareness:
- whether Experiment 12 should stay in the main paper as a supplementary agreement diagnostic (Supplementary S3, as
  planned) given open concern 1
- which model's WCG should represent CH-SIMS in Table 10 (P28 will pre-register a choice unless the supervisor
  prefers one)
