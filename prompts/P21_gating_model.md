**Phase 6 — Compare Learned Modality Importance with Counterfactual Contribution** · Prompt 21 of 30

Run on Saanvi's laptop with **`/run-prompt 21`** (see `RUNBOOK.md`). Repo rules are in `CLAUDE.md`.

## Prompt (verbatim from the protocol — run this)

> Train a simple multimodal gating model that produces modality weights.\
> Do not introduce reliability estimation, uncertainty modeling, trust gates, auxiliary losses, GNNs, or complex adaptive modules.\
> Save per-sample modality weights for the frozen evaluation protocol.

## Context

| | |
|---|---|
| Problem-statement experiment | Experiment 12 — Learned Weight vs Contribution |
| Paper tables | Supplementary S3 — Learned weight vs contribution (`paper/tables/supp_s3_weight_contribution_gap.md`) |
| Paper figures | — |
| RQ / hypothesis | RQ3 |
| Depends on | P20 |

### Related experiment spec (problem statement, Experiment 12)

> Train one simple modality-gated model and one attention-based model. Extract modality importance for every test sample. Compare learned importance with CMC using Spearman, Kendall, pairwise agreement and Weight–Contribution Gap (WCG=mean|w_m−C_m|).

### Notes for this step

- Same splits, features and evaluation protocol as the frozen baseline. Model selection uses validation data only.

### Applicable stopping rules

- **SR2.** Do not proceed if validation/test information leaks into candidate selection or parameter tuning.
- **SR6.** Do not add RAMWN/TG-RAMWN components or stack reliability, uncertainty, trust, GNN, or multiple auxiliary mechanisms into the proposed method.

## Expected outputs

- Results (machine-readable + report): `distribution_preserving_counterfactual_msa/results/p21_gating_model/`
- Figures: `distribution_preserving_counterfactual_msa/figures/p21_gating_model/`
- Experiment log: `paper/experiment_log/P21.md` (format in `CLAUDE.md`)
- Fill the rows this prompt owns in `paper/tables/supp_s3_weight_contribution_gap.md`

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
- [ ] `paper/experiment_log/P21.md` written (incl. decisions, deviations, negative results, machine/model)
- [ ] Paper table rows filled
- [ ] Filled result table posted as a comment on this issue
- [ ] PR opened with `Closes` this issue, `no-ai-attribution` check green
