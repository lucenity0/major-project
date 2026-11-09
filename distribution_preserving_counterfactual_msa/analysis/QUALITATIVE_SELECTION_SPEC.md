# Qualitative example selection (P29): pre-registered rule

Written on 2026-11-09 at the start of P29. It is committed and pushed **in its own commit before any example is
selected**, and before any per-sample score of P29 is computed. The git timestamp is the evidence. P29 has no decision
gate and tests nothing. Its job is to show examples that were chosen by a fixed rule, not by how well they support a
hypothesis (Prompt 29: "Do not cherry-pick examples merely because they support the hypothesis"). Under SR3 neither
the interventions nor this rule are changed after any example has been seen. No example is dropped, swapped, added
or re-drawn after the draw.

## 0. What was already known

- **Every aggregate test result of P13–P28:** the means, CIs, gate outcomes (G1 PASS, G2 PASS, G3 FAIL, G4 PASS,
  G5 FAIL, G6 NEEDS-JUDGEMENT) and the H1–H4 verdicts.
- **Per-sample distributions, only as figures:** P16 F2 (PCA scatter), P19 F5 (per-sample CMC dots), P23 F7 (per-row
  WCG dots) and P25 F8. No list of test ids ranked by any score had been made or looked at, and no test id has been
  examined for P29.
- **P15's inspection** drew training and validation originals only (no test row), and it was closed as unsound
  (supervisor decision 1).

## 1. Data, intervention and model (all unchanged)

- **Rows:** the 457 usable CH-SIMS test rows of P16–P25 (official split, supervisor-decided exclusions applied).
  CMU-MOSEI is not used: it has no unimodal labels, and P28 froze it as external validation only.
- **Intervention:** the proposed distribution-preserving replacement, i.e. the P14 candidate in
  `results/p14_candidate_replacements/candidates.csv` (checksum asserted). It is unchanged (SR3, decision 7).
- **Comparators on the same unit (context only, never used to select):** zero, mean, noise (medium) and the random
  training replacement, regenerated exactly as in P16/P18/P19.
- **Models:** the frozen baseline's primary model (seed 0) for CMC. The gating (P21) and attention (P22) primary
  models (seed 0) for WCG, as in P23. Nothing is trained or re-run, and every number is recomputed from the stored
  predictions and checksummed inputs of the owning prompt.

## 2. Selection units and scores

A **unit** is a (test row, target modality m) pair for categories C1–C4, and a test row for C5. Each category has
its own score, computed exactly as the owning prompt computes the per-row quantity:

| Category | Owner | Unit | Score of a unit (proposed intervention) |
|---|---|---|---|
| **C1 Successful / unsuccessful intervention** | P17 (`analysis/semantic.py`) | (row, m) | **successful** if the target label's sign flips (P17's `sign_flip`, sign(0) = 0) **and** the target change \|l_m(c) − l_m(x)\| is strictly larger than each non-target drift \|l_k(c) − l_k(x)\|, k ≠ m (the per-row form of G2 condition (c)). **Unsuccessful** = every other unit. The failing part is recorded: no flip, drift ≥ target change, or both. |
| **C2 High / low CMC** | P19 (`analysis/cmc.py`) | (row, m) | CMC_m(x) = L(y, ŷ_CF,m) − L(y, ŷ), signed, frozen primary model |
| **C3 High / low distribution shift** | P13/P16 (`analysis/shift.py`) | (row, m) | Δd_5 = d_5(z_m(c)) − d_5(z_m(x)), the per-sample k-NN distance to the 1,367 training rows in z-space, with the candidate's own training row left out (SHIFT_METRICS amendment and P16 implementation note). MMD² has no per-sample form, so the secondary metric is the per-unit score. |
| **C4 High / low cross-modal leakage** | P18 (`analysis/leakage.py`) | (row, m) | the mean over the two k ≠ m of \|p_{m→k}(z_m(c)) − p_{m→k}(z_m(x))\|, with P18's nine frozen probes (refitted with P18's function and asserted equal to `leakage_probes.json`) |
| **C5 High / low weight–contribution disagreement** | P23 (`analysis/wcg.py`) | row | WCG = (1/3) Σ_m \|w_m − C_m\|, learned weights on the original row against the model's own normalized CMC under the proposed intervention. One pool per model family (gating, attention). Rows where C is undefined are left out of the pool and counted. |

"High" and "low" are on the score's own signed scale: low CMC is the most negative CMC (the replacement *reduced* the
error), and low Δd_5 means the replacement sits closer to the training data than the original did.

## 3. Strata, tails and thresholds

- **Strata:** C1–C4 are stratified by target modality (text, audio, visual). C5 is stratified by model family
  (gating, attention). Each stratum is its own pool of N units (N = 457, or fewer for C5 if C is undefined on a row).
- **Tails (C2–C5):** with K = ⌈0.10 · N⌉ (K = 46 for N = 457), the **high tail** is every unit whose score is at least
  the K-th largest score of the pool, and the **low tail** every unit whose score is at most the K-th smallest. Ties at
  the boundary are all included, so a tail can hold more than K units. These are top/bottom-decile thresholds,
  relative to the pool. They are fixed here and are not tuned. Their values are recorded per stratum.
- **Classes (C1):** successful and unsuccessful, as defined in §2.
- **Why the test pool and no validation threshold:** the thresholds pick which test results are *shown*. They tune
  nothing, change no estimate and feed nothing back into the method (SR2, SR3). P19 and P23 have no validation CMC, so
  a validation threshold for C2 or C5 would need new model runs that no prompt asks for. The relative decile rule needs
  no choice made after seeing the scores.

## 4. Sampling (the draw)

- **Number per category:** k = **3 units per (stratum, pole)**. C1–C4: 3 modalities × 2 poles × 3 = 18 examples each.
  C5: 2 model families × 2 poles × 3 = 12 examples. If a pool holds fewer than 3 units, all of them are taken and the
  shortfall is recorded.
- **Draw:** uniformly at random without replacement from the tail (or class), with the pool's test ids sorted
  ascending first, so that the draw depends only on which units are in the pool:
  `numpy_rng(derive_seed(0, "P29", category, stratum, pole)).choice(sorted_ids, size=min(3, n), replace=False)`,
  with category ∈ {success, cmc, shift, leakage, wcg}, stratum ∈ {text, audio, visual} or {gating, attention}, and
  pole ∈ {successful, unsuccessful} or {high, low}. Every draw has its own seed, so one category's draw never depends
  on another's.
- **Why random within the tail and not the most extreme unit:** the single most extreme unit is the one most likely to
  be an outlier or a data artefact. A random draw from a rule-defined tail represents that tail, and it gives an
  example of every kind of unit whether or not it supports a hypothesis.
- **No de-duplication:** a unit or row drawn in two categories keeps both entries, and the overlap is reported. Removing
  duplicates would make one draw depend on another.
- **Example codes:** `<CAT>-<stratum>-<pole><i>`, e.g. `CMC-T-H1`, `WCG-ATT-L2`, with i the draw order (1–3).

## 5. Two versions (supervisor decision 4)

- **Main version (RQ1, RQ3, RQ4):** categories **C2, C3, C5**. Its records leave out target change, drift, sign flip,
  success and leakage (RQ2 quantities), as P26's main table does.
- **All-RQ version (RQ1–RQ4):** categories **C1–C5**, with every quantity. It is written to `all_rq/`.
- The draws of C2, C3 and C5 are identical in both versions (same seeds and pools). The all-RQ version only adds C1
  and C4 and the RQ2 columns.

## 6. What is recorded per selected example

- **Selection:** example code, category, stratum, pole, the unit's score, its mid-rank percentile within the pool
  (100 · (rank − 0.5) / N, average ranks for ties), the tail threshold, the tail size and the pool size.
- **Identity:** test id, target modality, the P14 candidate id, its stage, same-video flag, matching score, weak-match
  flag and number of eligible candidates (copied from `candidates.csv`), the random candidate id, and whether the
  candidate is highly reused (P16's pre-registered τ_m rule).
- **Profile of the unit across every dimension of the version** (raw value and within-pool percentile):
  - CMC_m for proposed, with zero / mean / noise (medium) / random as context, plus the 5-seed mean and SD of the
    proposed CMC_m
  - the frozen primary model's ŷ, ŷ_CF and per-row loss before and after
  - Δd_5 for proposed and the four comparators, plus d_5 of the original and of the candidate
  - WCG of the row (gating and attention), with w_m and own C_m per modality
  - all-RQ only: success, sign flip, target change, both drifts, and leakage into each k ≠ m plus their mean (with the
    random replacement's values as context)
- **No labels and no transcripts are committed** (licence; `common/features.py`: labels are never copied into the
  repository). Derived per-row quantities of the selected examples only (CMC, loss, |Δ label|, Δd_5, leakage, WCG)
  are committed, as earlier prompts committed derived results. A **git-ignored** companion under
  `data/processed/p29_qualitative_analysis/` holds, for every selected example, the transcripts and unimodal labels of
  the original and the candidate and the raw clip paths, so that a human reader can look at and listen to them. The
  full per-unit score pools are written there too, and their SHA-256 is recorded in the committed JSON so the draw can
  be checked.

## 7. Descriptive summaries (no inference)

- **Per tail or class:** its size, threshold, and the median within-pool percentile of every other dimension of the
  version, over the whole tail and over the 3 drawn units. This only shows whether the drawn units resemble their tail
  (representativeness). It is not a test, has no CI or p-value, and supports no claim.
- **Overlap:** which units or rows were drawn in more than one category.
- **Nothing else.** No hypothesis test, no new metric used for inference, no correlation between categories, no
  comparison that P16–P27 did not already make.

## 8. Checks (asserted; a failure stops the run)

- Inputs: the checksums of `candidates.csv` (P14), P19's and P23's `predictions.csv`, P21/P22 `weights.csv`,
  `train_means.json` (P11) and P16's reuse cut-off (recomputed from train/valid). The P18 probes refitted from
  training rows must equal `leakage_probes.json`.
- Every per-unit score reproduces its owner's recorded mean over the 457 rows, to 1e-9 or tighter: P19's proposed
  CMC_m, P16's proposed k-NN shift, P18's proposed leakage per k, P17's proposed target change, drifts and flip
  rate, and P23's proposed WCG per family (own CMC, primary model).
- Each version's selection contains exactly the categories of §5, and the shared categories are identical across
  versions.

## 9. Outputs

- `results/p29_qualitative_analysis/` (main): `selection.json` (the rule's parameters, thresholds, tail sizes,
  seeds, checks, input checksums and every selected example), `selected_examples.csv` (one line per example) and
  `report.md`.
- `results/p29_qualitative_analysis/all_rq/`: the same three files for the all-RQ version.
- `figures/p29_qualitative_analysis/`:
  - **F9** per version (`f9_examples_main.png`, `f9_examples_all_rq.png`). One panel per category. For each unit
    example, the frozen model's per-row error before and after the proposed replacement, an arrow whose length is the
    CMC, annotated with the selection score. For each WCG example, the learned weights against the normalized
    contributions per modality.
  - **Selection transparency** per version (`selection_pools_main.png`, `selection_pools_all_rq.png`). Each stratum's
    full pool of scores, the tail thresholds, and the drawn units marked.

## 10. Interpretation and language

- The examples **illustrate**. They cannot support or refute H1–H4. The study's conclusions stay those of the
  pre-registered gates, worded as supervisor decisions 7 and 8 require (G5 FAIL, H4 not supported, the narrowed
  main-paper and MOSEI claims, and the G5 caveat that audio and visual occlusion barely change the error).
- CMC is a **counterfactual contribution estimate**, WCG an **agreement diagnostic**, and the CH-SIMS unimodal labels
  are **semantic supervision**, not causal ground truth (SR4, SR5). "Successful" means successful by that semantic
  supervision, not a verified causal change.
- Claude makes no content judgement of any clip or transcript (P15: human judgements are never fabricated). Reading
  and listening to the examples is left to a human with the git-ignored companion.

## Implementation note (added 2026-11-09 after the trial runs, before the canonical run)

The rule above is unchanged. Only its implementation of "strictly larger" in C1 was corrected.
- **The bug.** CH-SIMS unimodal labels lie on a 0.2 grid, but floating-point label differences are not exact: |0.8 − 0.4|
  is stored as 0.4000000000000001 and |0.6 − 0.2| as 0.39999999999999997. The trial runs compared those floats directly,
  so 11 of the 1,371 units (text 4, audio 5, visual 2), whose target change *equals* a drift, were counted as
  successful. That contradicts §2's "strictly larger".
- **The fix.** The comparison is made on the label grid: the target change must exceed each drift by more than 1e-9
  (`analysis.qualitative.LABEL_TOL`; any real difference is at least 0.2). Tested in `tests/test_qualitative.py`.
- **Consequence.** The C1 classes, and therefore the C1 draws, differ from the trial runs' draws. The trial draws are
  recorded in the P29 experiment log and the trial logs are kept. C2–C5 are not affected. No other part of the rule or
  the code that selects was changed.
