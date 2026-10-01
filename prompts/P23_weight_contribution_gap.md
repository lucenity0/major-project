**Phase 6 — Compare Learned Modality Importance with Counterfactual Contribution** · Prompt 23 of 30 · 🏁 closes a supervisor checkpoint

Run on Saanvi's laptop with **`/run-prompt 23`** (see `RUNBOOK.md`). Repo rules are in `CLAUDE.md`.

## Prompt (verbatim from the protocol — run this)

> Compare learned modality weights with normalized counterfactual contribution estimates.\
> Compute:\
> WCG = (1/3) \* sum_m \|w_m - C_m\|\
> where w_m and C_m are normalized modality importance values.\
> \
> Also compute Spearman correlation, Kendall correlation, and pairwise ranking agreement.\
> Do not interpret a low WCG as proof of causal faithfulness; use it as an agreement diagnostic.

## Context

| | |
|---|---|
| Problem-statement experiment | Experiment 12 — Learned Weight vs Contribution |
| Paper tables | Supplementary S3 — Learned weight vs contribution (`paper/tables/supp_s3_weight_contribution_gap.md`) |
| Paper figures | F6 Learned modality weight versus counterfactual contribution<br>F7 Weight–Contribution Gap distribution |
| RQ / hypothesis | RQ3 |
| Supervisor checkpoint | **After Phase 6:** Weight–contribution agreement/disagreement analysis. |
| Depends on | P22 |

### Related experiment spec (problem statement, Experiment 12)

> Train one simple modality-gated model and one attention-based model. Extract modality importance for every test sample. Compare learned importance with CMC using Spearman, Kendall, pairwise agreement and Weight–Contribution Gap (WCG=mean|w_m−C_m|).

### Notes for this step

- Low WCG is an *agreement diagnostic*, not proof of causal faithfulness.
- Document how w_m and C_m are normalized so they are comparable.

### Applicable stopping rules

- **SR4.** Do not claim causal effects unless the required causal assumptions and identification strategy are explicitly established.

## Expected outputs

- Results (machine-readable + report): `distribution_preserving_counterfactual_msa/results/p23_weight_contribution_gap/`
- Figures: `distribution_preserving_counterfactual_msa/figures/p23_weight_contribution_gap/`
- Experiment log: `paper/experiment_log/P23.md` (format in `CLAUDE.md`)
- Fill the rows this prompt owns in `paper/tables/supp_s3_weight_contribution_gap.md`
- Supervisor checkpoint summary: `paper/checkpoints/phase-6.md`

<details><summary>Result table skeleton — Experiment 12</summary>

| **Model** | **Intervention** | **Spearman ↑** | **Kendall ↑** | **WCG ↓** |
|-----------|------------------|----------------|---------------|-----------|
| Gating    | Zero             |                |               |           |
| Gating    | Mean             |                |               |           |
| Gating    | Noise            |                |               |           |
| Gating    | Proposed         |                |               |           |
| Attention | Zero             |                |               |           |
| Attention | Mean             |                |               |           |
| Attention | Noise            |                |               |           |
| Attention | Proposed         |                |               |           |

</details>

## Definition of done

- [ ] Verbatim prompt fully executed (or BLOCKED path taken with evidence)
- [ ] Outputs committed; no raw data, large feature arrays or secrets committed
- [ ] No validation/test information used for selection, thresholds or tuning
- [ ] `paper/experiment_log/P23.md` written (incl. decisions, deviations, negative results, machine/model)
- [ ] Paper table rows filled
- [ ] Filled result table posted as a comment on this issue
- [ ] PR opened with `Closes` this issue, `no-ai-attribution` check green
- [ ] Checkpoint summary written and posted on the tracker (mentions @lucenity0)
