**Phase 1 — Establish Frozen Baselines** · Prompt 9 of 30 · 🏁 closes a supervisor checkpoint

Run on Saanvi's laptop with **`/run-prompt 9`** (see `RUNBOOK.md`). Repo rules are in `CLAUDE.md`.

## Prompt (verbatim from the protocol — run this)

> Select the final baseline configuration using validation data only.\
> Save the frozen model checkpoint, preprocessing configuration, feature manifest, random seed, and exact evaluation script.\
> From this point onward, the frozen baseline must not be retrained during intervention experiments.

## Context

| | |
|---|---|
| Problem-statement experiment | Experiment 3 — Unimodal Baselines, Experiment 4 — Multimodal Concatenation |
| Paper tables | — |
| Paper figures | — |
| RQ / hypothesis | — |
| Supervisor checkpoint | **After Phase 0–1:** Dataset audit, alignment report, fixed features, unimodal and multimodal baseline. |
| Depends on | P08 |

### Related experiment spec (problem statement, Experiment 3)

> Train text-only, audio-only and visual-only sentiment regression models using fixed splits/features. Tune only on validation data. Use at least five seeds and report mean and standard deviation.

### Related experiment spec (problem statement, Experiment 4)

> Train a simple T+A+V concatenation model. Do not add attention, reliability, uncertainty, gates, graphs or auxiliary losses. Tune only on validation data and report five-seed test performance.

### Notes for this step

- Record SHA-256 of the frozen checkpoint, preprocessing config and feature manifest in a `FROZEN.md` (or similar) so later prompts can verify they load the exact same artifacts.
- From here on, the frozen model is never retrained. Later prompts should assert the checksum before use.

### Applicable stopping rules

- **SR2.** Do not proceed if validation/test information leaks into candidate selection or parameter tuning.
- **SR3.** Do not change the intervention definition after observing test results.

## Expected outputs

- Results (machine-readable + report): `distribution_preserving_counterfactual_msa/results/p09_freeze_baseline/`
- Figures: `distribution_preserving_counterfactual_msa/figures/p09_freeze_baseline/`
- Experiment log: `paper/experiment_log/P09.md` (format in `CLAUDE.md`)
- Supervisor checkpoint summary: `paper/checkpoints/phase-0-1.md`

<details><summary>Result table skeleton — Experiment 3</summary>

| **Model** | **MAE ↓** | **Pearson ↑** | **CI** | **Seed Std** |
|-----------|-----------|---------------|--------|--------------|
| Text      |           |               |        |              |
| Audio     |           |               |        |              |
| Visual    |           |               |        |              |

</details>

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
- [ ] `paper/experiment_log/P09.md` written (incl. decisions, deviations, negative results, machine/model)
- [ ] Filled result table posted as a comment on this issue
- [ ] PR opened with `Closes` this issue, `no-ai-attribution` check green
- [ ] Checkpoint summary written and posted on the tracker (mentions @lucenity0)
