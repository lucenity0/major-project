# Counterfactual Modality Contribution (P19): definitions

Written on 2026-11-03 at the start of P19, before any P19 prediction or statistic was computed, and committed and
pushed in its own commit before the results it governs. Under SR3 these definitions are not changed after results are
observed. P19 has no decision gate; everything below is reporting.

## What was already known

- P10–P12 reported the primary model's MAE change on the 457 test rows for zero, mean and noise (mild, medium,
  severe). It equals the mean CMC defined below (same loss, same rows, same model). Their per-sample predictions for
  all 5 frozen models are stored in `results/p10_zero_masking/`, `results/p11_mean_replacement/` and
  `results/p12_noise_intervention/` (`predictions.csv`).
- No frozen-model prediction had been computed for the proposed counterfactual or for the random training
  replacement. P14–P18 compared representations, CH-SIMS labels and probe predictions only, and never ran the
  multimodal model on a replaced input.

## 1. Loss and CMC

- y = the CH-SIMS multimodal label M of the test row, the frozen baseline's target.
- L(y, ŷ) = |clip(ŷ, −1, 1) − clip(y, −1, 1)|. This is the per-sample absolute error of the study's evaluation MAE
  (MMSA convention, Table 2; `baseline.loss: l1`) and the loss of P10–P12's "MAE change".
- ŷ = f(x), the frozen baseline on the original sample. ŷ_CF,m = f(x′), where x′ is x with the raw pooled
  representation r_m replaced by the intervention's r′_m and the other two modalities unchanged.
- **CMC_m(x) = L(y, ŷ_CF,m) − L(y, ŷ)**, per test row. Positive means the intervention increased the prediction error.
  Raw CMC is in loss units, which are label units.
- Wording (SR4): a **counterfactual contribution estimate**. It is not a causal effect and is not called one.

## 2. Interventions (definitions unchanged)

| Condition | r′_m | Source |
|---|---|---|
| Zero | 0 | `interventions/CONVENTIONAL_SPEC.md` |
| Mean | μ_m, the training mean | `CONVENTIONAL_SPEC.md`; `results/p11_mean_replacement/train_means.json`, SHA-256 checked against P11 |
| Noise mild / medium / severe | r_m + ε, s = 0.5 / 1.0 / 2.0 | `CONVENTIONAL_SPEC.md`, same RNG seeds |
| **Proposed** | r_m(c), c = the P14 candidate | `interventions/CANDIDATE_SPEC.md`; `candidates.csv`, SHA-256 checked against P14 |
| Random training replacement | r_m(c_rand) | CANDIDATE_SPEC §7; descriptive reference, not the method |

- The conventional interventions are regenerated with the same functions (`interventions/conventional.py`), the same
  training means and the same RNG seeds as P10–P12 and P16–P18.
- **Table 7's "Noise" row is the medium severity**, the reference severity of Table 3 and G1. Mild and severe are
  reported in `report.md`.

## 3. Models and rows

- **Rows:** all 457 usable test rows. Each has a P14 candidate and a random draw for every target modality; the run
  asserts this.
- **Models:** all 5 frozen seed models, with every checksum asserted (`models.frozen.FrozenBaseline.load_all`). The
  baseline is not retrained.
  - Headline numbers use the primary model (seed 0), with 95% CIs.
  - Alongside: the 5-seed mean ± std (ddof = 1) of each per-model estimate, as in P10–P12.
  - The candidates do not depend on the multimodal model, so every seed model sees the same intervened inputs.
- **Consistency checks the run asserts:**
  1. the originals reproduce P09's frozen reference predictions (`results/p09_freeze_baseline/frozen_reference_predictions.csv`)
  2. the conventional predictions reproduce P10–P12's stored predictions, to the 7 stored decimals (|difference| ≤ 1e-6)
  3. the primary model's conventional mean CMCs equal P10–P12's MAE change (|difference| ≤ 1e-6)

## 4. Normalized contribution

Per test row x, per intervention (each noise severity separately) and per model:

**C_m(x) = |CMC_m(x)| / Σ_{k ∈ {T, A, V}} |CMC_k(x)|**

- C_m ∈ [0, 1] and C_T + C_A + C_V = 1. C_m is the share of the row's total loss change, over the three
  single-modality interventions of the same kind, that comes from modality m.
- **Why this normalization:**
  1. It is scale-free. It removes the overall strength of an intervention, which differs widely between zero, mean,
     noise and the proposed replacement (P10–P12), so modality profiles can be compared across interventions.
  2. It is a non-negative per-sample importance that sums to 1, the form P23's Weight–Contribution Gap needs
     ("w_m and C_m are normalized modality importance values").
  3. The absolute value counts a modality whose replacement *reduces* the error (CMC_m < 0: the model was misled by
     that modality on that sample) as one the prediction depends on. A learned modality weight likewise measures
     reliance, whether or not the modality helps. The sign is kept in the raw CMC and in the sign shares (§5).
- **Undefined** when Σ_k |CMC_k(x)| = 0 (all three CMC exactly 0, e.g. when every prediction is clipped to the same
  bound). Such rows are excluded from that intervention's and model's normalized summaries, and their number is
  reported.
- **Summary:** the mean of C_m(x) over the defined rows. Its CI comes from the same bootstrap, with undefined rows
  excluded inside each resample.
- **No other normalization** is computed: none relative to the original loss, no softmax, no positive part.

## 5. Uncertainty and descriptive comparisons

- **Bootstrap:** one matrix of 1,000 × 457 row indices from `derive_seed(0, "bootstrap", "P19")`, shared by every
  condition, modality and quantity, so every difference is paired. 95% percentile intervals, primary model.
- **Paired differences (descriptive):** raw mean CMC, primary model, proposed − zero, proposed − mean,
  proposed − noise-medium and proposed − random, for each target modality (12 differences). "Significantly higher /
  lower" means the 95% CI lies entirely above / below 0, as in `analysis/GATE_CRITERIA.md`. These are not hypothesis
  tests: a larger or smaller CMC is not by itself better. Whether CMC from one intervention is more valid is RQ3/RQ4
  (P20, P25).
- **Per condition (descriptive):**
  - the share of rows with CMC_m > 0, < 0 and = 0
  - the mean prediction shift |ŷ_CF,m − ŷ| (CONVENTIONAL_SPEC's prediction shift)
  - the MAE of the original and intervened predictions

## 6. Outputs

- `results/p19_compute_cmc/predictions.csv`: id, model_seed, modality, condition, pred, for the originals and every
  condition, for all 5 models. Labels and per-sample losses are not stored, as in P10–P12 (the licence forbids
  redistribution).
- `analysis/cmc.py` recomputes per-sample CMC_m and C_m from those predictions and the released labels. P20, P23
  and P25 read CMC through it.
- `cmc.json` (every estimate with its CI, the 5-seed summaries, the checks), `cmc_table.csv` (long format),
  `paired_differences.csv` and `report.md`.
- **Table 7:** raw CMC (primary model, estimate [95% CI]) for Zero, Mean, Noise (medium) and Proposed, then the same
  rows for normalized C_m. Random training replacement follows as a reference row. The 5-seed mean ± std are in
  `report.md`.
- **F5:** per target modality, the distribution of per-sample raw CMC (primary model) for zero, mean, noise-medium,
  proposed and random, with the mean and its 95% CI. One supporting figure shows the mean normalized contribution
  C_m per intervention, with 95% CIs.

## 7. Not done in P19

- No Spearman, Kendall or pairwise ranking-agreement statistic, across interventions or across seeds, and no
  per-sample modality ranking. These belong to P20 and Gate G4, whose criterion P20 pre-registers.
- No validation reference, no candidate-reuse sensitivity analysis (pre-registered for P16–P18 only), no per-stage
  or weak-match breakdown, no alternative loss.
- Nothing is selected, thresholded or tuned. Test labels are used only to evaluate.
