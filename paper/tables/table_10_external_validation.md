# Table 10 — External validation

**Purpose:** CH-SIMS vs MOSEI

**Filled by:** P28 · **Source:** problem statement §6 Experiment 15

Values are copied from the owning prompt's `results/` output. Format: mean ± std (seeds) or estimate [95% CI]. Leave a cell as `—` if not applicable and explain below.

**WCG ↓** (gating · attention): the Weight–Contribution Gap, the mean over test rows of (1/3) Σ_m |w_m − C_m|, primary
model, each model against its own normalized CMC [95% CI]. **ρ ↑**: the pooled Spearman between CMC_m and corruption
sensitivity CS_m over the (test row, modality) pairs at medium severity (50% of valid time steps occluded), primary
model [95% CI]. CH-SIMS: 457 test rows (P23, P25). CMU-MOSEI: 4,659 test rows, models retrained on MOSEI with the frozen
protocol (P28).

| **Method** | **CH-SIMS WCG** | **CH-SIMS CMC–Corruption ρ** | **MOSEI WCG** | **MOSEI CMC–Corruption ρ** |
|----|----|----|----|----|
| Zero | 0.193 [0.183, 0.201] · 0.198 [0.190, 0.206] | +0.136 [+0.085, +0.188] | 0.217 [0.214, 0.220] · 0.236 [0.233, 0.240] | **+0.346 [+0.331, +0.362]** |
| Mean | 0.210 [0.201, 0.219] · 0.208 [0.200, 0.216] | **+0.227 [+0.166, +0.284]** | 0.216 [0.213, 0.219] · 0.226 [0.223, 0.229] | +0.321 [+0.304, +0.339] |
| Noise | 0.197 [0.187, 0.207] · 0.186 [0.177, 0.194] | +0.092 [+0.037, +0.150] | 0.194 [0.191, 0.197] · 0.194 [0.191, 0.197] | +0.101 [+0.083, +0.120] |
| Proposed | 0.231 [0.222, 0.240] · 0.225 [0.217, 0.234] | +0.201 [+0.144, +0.261] | 0.291 [0.288, 0.295] · 0.314 [0.310, 0.318] | +0.267 [+0.249, +0.286] |
| *Random training replacement (reference)* | 0.220 [0.211, 0.230] · 0.219 [0.211, 0.228] | +0.182 [+0.128, +0.239] | 0.235 [0.231, 0.238] · 0.251 [0.247, 0.255] | +0.214 [+0.195, +0.231] |

Bold marks the highest ρ per dataset (a point comparison). Lowest WCG: on CH-SIMS, Zero for gating (0.193) and Noise
for attention (0.186); on MOSEI, Noise for both models (0.194). The paired differences are below and in Table 9.

**Proposed − other interventions on MOSEI** (ρ, medium severity, paired cluster bootstrap; "higher"/"lower" = 95% CI
entirely above/below 0): Zero −0.079 [−0.098, −0.061] lower · Mean −0.054 [−0.071, −0.037] lower · Noise (medium) +0.166
[+0.141, +0.191] higher · Random +0.053 [+0.033, +0.073] higher. On CH-SIMS (P25) the same differences were +0.065 higher,
−0.026 n.s., +0.109 higher and +0.018 n.s.

**Gate G6: NEEDS-JUDGEMENT, recorded as is** (decision on #29, 2026-11-09; CLAUDE.md decision 8). The G6 rule required
the G1 rule (R1) and the G4 rule (R2) to pass on MOSEI.
- **R2 = PASS:** pairwise ranking agreement for the proposed intervention is 0.833 [0.829, 0.837], significantly above
  zero, mean, noise and random.
- **R1 = NEEDS-JUDGEMENT:** all 9 primary MMD² comparisons are significantly lower, but the secondary k-NN check fails
  for visual proposed − zero (+2.100 [+2.080, +2.122]).

The generalization claim is narrowed accordingly (see Notes). Neither G6 rule enters this table. Its two columns are
the G5-related ρ and the WCG diagnostic, and the G5 rule does not reproduce on MOSEI either.

## Notes

- **Narrowed MOSEI claim (decision 8).**
  - On CMU-MOSEI, the primary distribution-shift result (9/9 MMD² comparisons) and seed stability (G4 rule) reproduce.
  - The secondary k-NN check fails for visual against zero masking. The post-hoc, descriptive explanation: 119 all-zero
    visual training rows in the release make a zero-masked vector coincide with real training points. This is a
    limitation of that measure on this release, not evidence that zero masking is natural.
  - Behavioral validity (the G5 rule) does not reproduce. On MOSEI the proposed ρ is significantly below zero masking
    and mean replacement at every severity.
- **MOSEI tests a weaker variant of the method.** MOSEI has no unimodal labels, so the candidate rule uses the
  multimodal label as every modality's attribute (P28 decision 1). About 90% of selections fall back to stage S4, and
  the same-video stages never fire, because the official splits are video-disjoint.
- **Proposed vs random is mixed.** It is indistinguishable on CH-SIMS (P25: ρ difference +0.018 n.s.), but on MOSEI
  there is a small significant advantage: ρ +0.053, seed stability +0.062.
- **The G5 caveat applies on both datasets.** Audio and visual occlusion barely change the error (MOSEI test, medium:
  CS text +0.038, audio +0.0013, visual +0.0003), so ρ rests mostly on text.
- **WCG:** the proposed intervention has the largest gap for both models on both datasets. The learned modality weights
  agree least with the proposed CMC, which attributes most of the error change to text (MOSEI mean normalized C_text
  0.776). WCG is a diagnostic, not a gate. On MOSEI each model is compared with its own CMC only. There is no unpaired
  reference and no frozen-baseline block (EXTERNAL_MOSEI_SPEC §9).
- **"Noise"** is noise-medium, the reference severity of Tables 3, 7, 8 and 9.
- **MOSEI specifics:**
  - labels divided by 3, onto CH-SIMS's [−1, 1]
  - models retrained with the frozen 12-config × 5-seed grid and selected on MOSEI validation (test MAE, native scale:
    concat 0.587, gating 0.577, attention 0.570)
  - visual pooled over the released `vision_lengths`, which stop at the first failed-tracking frame in about 19% of rows
  - text corruption re-encoded with the pinned `google-bert/bert-base-uncased`
- **Uncertainty:** 1,000 bootstrap resamples of test rows, `derive_seed(0, "bootstrap", "P28")` on MOSEI. ρ uses the
  cluster bootstrap by row. CH-SIMS values are copied from P23 (`results/p23_weight_contribution_gap/wcg.json`) and
  P25 (`results/p25_cmc_vs_corruption/behavioral.json`).
- **Sources:** `results/p28_external_mosei/external_mosei.json`, `external_mosei_table.csv` and `report.md`. Figure:
  `figures/p28_external_mosei/chsims_vs_mosei.png`.
- **Wording (SR4):** CMC is a counterfactual contribution estimate, and ρ is an agreement diagnostic.
