# Table 6 — Cross-modal leakage

**Purpose:** Leakage by target/intervened modality

**Filled by:** P18 · **Source:** problem statement §6 Experiment 9

Values are copied from the owning prompt's `results/` output. Format: mean ± std (seeds) or estimate [95% CI]. Leave a cell as `—` if not applicable and explain below.

| **Intervention** | **Target change (own probe)** | **Text leakage ↓** | **Audio leakage ↓** | **Visual leakage ↓** |
|----|----|----|----|----|
| Text CF | 0.671 [0.636, 0.705] | — | 0.434 [0.409, 0.461] | 0.265 [0.248, 0.283] |
| Audio CF | 0.059 [0.054, 0.064] | 0.016 [0.015, 0.017] | — | 0.144 [0.132, 0.155] |
| Visual CF | 0.580 [0.541, 0.621] | **0.193** [0.180, 0.207] | **0.305** [0.283, 0.328] | — |
| *Text: random training replacement (reference)* | 0.524 [0.487, 0.561] | — | 0.441 [0.410, 0.471] | 0.294 [0.275, 0.313] |
| *Audio: random training replacement (reference)* | 0.077 [0.071, 0.082] | 0.023 [0.021, 0.024] | — | 0.192 [0.178, 0.206] |
| *Visual: random training replacement (reference)* | 0.486 [0.454, 0.520] | 0.174 [0.162, 0.185] | 0.266 [0.246, 0.286] | — |
| *Text: zero (descriptive)* | 0.402 [0.379, 0.426] | — | 0.335 [0.314, 0.358] | 0.218 [0.205, 0.232] |
| *Audio: zero (descriptive)* | 0.182 [0.176, 0.188] | 0.020 [0.019, 0.021] | — | 0.927 [0.911, 0.943] |
| *Visual: zero (descriptive)* | 0.459 [0.424, 0.493] | 0.124 [0.116, 0.133] | 0.421 [0.398, 0.442] | — |
| *Text: mean (descriptive)* | 0.374 [0.350, 0.400] | — | 0.299 [0.278, 0.322] | 0.198 [0.185, 0.212] |
| *Audio: mean (descriptive)* | 0.055 [0.051, 0.059] | 0.017 [0.016, 0.018] | — | 0.135 [0.125, 0.146] |
| *Visual: mean (descriptive)* | 0.334 [0.309, 0.360] | 0.118 [0.110, 0.127] | 0.187 [0.173, 0.201] | — |
| *Text: noise, medium (descriptive)* | 0.161 [0.149, 0.172] | — | 0.165 [0.153, 0.176] | 0.063 [0.059, 0.067] |
| *Audio: noise, medium (descriptive)* | 0.063 [0.058, 0.067] | 0.013 [0.012, 0.013] | — | 0.201 [0.187, 0.216] |
| *Visual: noise, medium (descriptive)* | 0.373 [0.347, 0.398] | 0.095 [0.089, 0.102] | 0.135 [0.125, 0.144] | — |

**Paired differences behind Gate G3** (proposed − random leakage; 3 of 6 hold, 2 are significant in the opposite
direction, so **G3: FAIL**, recorded and not blocking under supervisor decision 3):

| **Target m** | **Leakage into text** | **Leakage into audio** | **Leakage into visual** |
|----|----|----|----|
| Text | — | −0.006 [−0.039, +0.025] (n.s.) | −0.029 [−0.051, −0.007] ✓ |
| Audio | −0.007 [−0.009, −0.005] ✓ | — | −0.048 [−0.063, −0.034] ✓ |
| Visual | **+0.020 [+0.006, +0.034] ✗** | **+0.040 [+0.015, +0.064] ✗** | — |

✓ significantly lower than random (required). ✗ significantly higher (a FAIL condition). n.s. CI contains 0.

**Validation probes** (training-fit ridge, alpha by validation MSE): validation Pearson r of each leakage probe
z_m → l_k: text→audio 0.54, text→visual 0.48, audio→text 0.07, audio→visual 0.17, visual→text 0.23, visual→audio
0.44. Own-modality probes (target change): text 0.70, audio 0.09, visual 0.55.

## Notes

- **Definitions** (pre-registered in `analysis/GATE_CRITERIA.md`: G3 in P14, "P18 reporting" in P18 before any P18
  statistic). p_{m→k} is a frozen ridge probe from the z-scored representation z_m to the CH-SIMS label l_k, fitted
  on the 1,367 usable training rows only, alpha by validation MSE over {0.1, …, 10000}. For target modality m and each
  test original x with intervened representation y: leakage into k = mean |p_{m→k}(z_m(y)) − p_{m→k}(z_m(x))|. The
  units are predicted label units (labels in [−1, 1]).
- **"Target change (own probe)"** is mean |p_{m→m}(z_m(y)) − p_{m→m}(z_m(x))|, descriptive only. The own-modality
  probe is P14's selection probe, so for the proposed intervention this column is partly circular. The label-based
  target change is in Table 5 (P17): text 1.100, audio 0.820, visual 1.149.
- **Rows.** All 457 test rows per target modality. 95% percentile CIs from 1,000 paired bootstrap resamples of test
  rows, the same rows for every quantity and condition (`derive_seed(0, "bootstrap", "P18")`).
- **"—" cells.** A modality's own cell is its target change, shown in the first column.
- **Random training replacement** (CANDIDATE_SPEC §7) is G3's reference. **Zero, mean and noise-medium** are
  descriptive, regenerated exactly as in P16. Mild and severe noise are in the P18 report.
- **Reading the conventional rows.** A lower value does not mean that information is preserved. Mean replacement sets
  every probe to its intercept, so its "leakage" is only the original's distance from the average. The measure counts
  any change in other-modality-associated information, including the removal of information.
- **Weak probes.** Probes with validation r near 0 (audio→text 0.07, audio→visual 0.17) predict almost a constant. Their
  leakage is small for every intervention, so the two audio conditions that hold say little.
- **Reuse sensitivity** (descriptive, pre-registered in P16; 36–48 highly reused test rows excluded per modality):
  the visual differences stay significantly higher (+0.022 / +0.043), and text→visual is no longer significant. The
  rule would read FAIL, with 2 of 6 conditions holding.
- **All-RQ version only.** RQ2 is excluded from the main paper (supervisor decision 2, #16).
- Source: `distribution_preserving_counterfactual_msa/results/p18_cross_modal_leakage/` (`leakage.json`, `report.md`,
  `paired_differences.csv`, `leakage_probes.json`).
