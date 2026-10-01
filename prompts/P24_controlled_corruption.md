**Phase 7 — Behavioral Validation with Controlled Corruption** · Prompt 24 of 30

Run on Saanvi's laptop with **`/run-prompt 24`** (see `RUNBOOK.md`). Repo rules are in `CLAUDE.md`.

## Prompt (verbatim from the protocol — run this)

> Create independent mild, medium, and severe corruptions for text, audio, and visual modalities.\
> Examples may include controlled perturbations appropriate to each modality, but define them before running the final\
> analysis. Keep corruption experiments separate from the counterfactual replacement mechanism.

## Context

| | |
|---|---|
| Problem-statement experiment | Experiment 13 — Controlled Modality Corruption |
| Paper tables | — |
| Paper figures | — |
| RQ / hypothesis | RQ4 / H4 |
| Depends on | P23 |

### Related experiment spec (problem statement, Experiment 13)

> Apply independent mild, medium and severe corruption to each modality. Measure prediction degradation and correlate corruption sensitivity with CMC from each intervention method. Do not tune corruption severity on the test set.

### Notes for this step

- **Pre-registration:** define every corruption and its mild/medium/severe parameters in `corruption/CORRUPTION_SPEC.md` and push it in its own commit **before** running the final analysis. Severities are never tuned on the test set.
- Pre-register the Gate 5 criterion in `analysis/GATE_CRITERIA.md` in the same commit.
- Keep this completely separate from the counterfactual replacement mechanism (no shared code paths that could leak).

### Applicable stopping rules

- **SR2.** Do not proceed if validation/test information leaks into candidate selection or parameter tuning.
- **SR3.** Do not change the intervention definition after observing test results.

## Expected outputs

- Results (machine-readable + report): `distribution_preserving_counterfactual_msa/results/p24_controlled_corruption/`
- Figures: `distribution_preserving_counterfactual_msa/figures/p24_controlled_corruption/`
- Experiment log: `paper/experiment_log/P24.md` (format in `CLAUDE.md`)

<details><summary>Result table skeleton — Experiment 13</summary>

| **Attribution method** | **Severity** | **CMC–Sensitivity Spearman ↑** |
|------------------------|--------------|--------------------------------|
| Zero                   | Mild         |                                |
| Zero                   | Medium       |                                |
| Zero                   | Severe       |                                |
| Proposed               | Mild         |                                |
| Proposed               | Medium       |                                |
| Proposed               | Severe       |                                |

</details>

## Definition of done

- [ ] Verbatim prompt fully executed (or BLOCKED path taken with evidence)
- [ ] Outputs committed; no raw data, large feature arrays or secrets committed
- [ ] No validation/test information used for selection, thresholds or tuning
- [ ] `paper/experiment_log/P24.md` written (incl. decisions, deviations, negative results, machine/model)
- [ ] Filled result table posted as a comment on this issue
- [ ] PR opened with `Closes` this issue, `no-ai-attribution` check green
