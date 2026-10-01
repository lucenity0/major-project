**Phase 1 — Establish Frozen Baselines** · Prompt 8 of 30

Run on Saanvi's laptop with **`/run-prompt 8`** (see `RUNBOOK.md`). Repo rules are in `CLAUDE.md`.

## Prompt (verbatim from the protocol — run this)

> Train a simple multimodal model using feature concatenation followed by a prediction head.\
> Do not use attention, modality reliability, uncertainty, trust gates, GNNs, auxiliary losses, or adaptive weighting.\
> The purpose is to obtain a clean frozen multimodal baseline.

## Context

| | |
|---|---|
| Problem-statement experiment | Experiment 4 — Multimodal Concatenation |
| Paper tables | Table 2 — Baseline performance (`paper/tables/table_02_baseline_performance.md`) |
| Paper figures | — |
| RQ / hypothesis | RQ-baseline |
| Depends on | P07 |

### Related experiment spec (problem statement, Experiment 4)

> Train a simple T+A+V concatenation model. Do not add attention, reliability, uncertainty, gates, graphs or auxiliary losses. Tune only on validation data and report five-seed test performance.

### Notes for this step

- Experiment 4 adds: tune only on validation data and report **five-seed** test performance (MAE, Pearson, Acc-2, F1).
- Plain concatenation followed by a prediction head and nothing else.

### Applicable stopping rules

- **SR2.** Do not proceed if validation/test information leaks into candidate selection or parameter tuning.
- **SR6.** Do not add RAMWN/TG-RAMWN components or stack reliability, uncertainty, trust, GNN, or multiple auxiliary mechanisms into the proposed method.
- **SR7.** Do not optimize the study around higher sentiment accuracy; the central question is whether the intervention gives a more valid modality-level attribution.

## Expected outputs

- Results (machine-readable + report): `distribution_preserving_counterfactual_msa/results/p08_multimodal_concat_baseline/`
- Figures: `distribution_preserving_counterfactual_msa/figures/p08_multimodal_concat_baseline/`
- Experiment log: `paper/experiment_log/P08.md` (format in `CLAUDE.md`)
- Fill the rows this prompt owns in `paper/tables/table_02_baseline_performance.md`

<details><summary>Result table skeleton — Experiment 4</summary>

| **Model** | **MAE ↓** | **Pearson ↑** | **Acc-2** | **F1** |
|-----------|-----------|---------------|-----------|--------|
| Text      |           |               |           |        |
| Audio     |           |               |           |        |
| Visual    |           |               |           |        |
| T+A+V     |           |               |           |        |

</details>

## Definition of done

- [ ] Verbatim prompt fully executed (or BLOCKED path taken with evidence)
- [ ] Outputs committed; no raw data, large feature arrays or secrets committed
- [ ] No validation/test information used for selection, thresholds or tuning
- [ ] `paper/experiment_log/P08.md` written (incl. decisions, deviations, negative results, machine/model)
- [ ] Paper table rows filled
- [ ] Filled result table posted as a comment on this issue
- [ ] PR opened with `Closes` this issue, `no-ai-attribution` check green
