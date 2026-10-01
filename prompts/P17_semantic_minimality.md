**Phase 4 — Validate Semantic Minimality and Leakage** · Prompt 17 of 30 · 🚦 decision gate

Run on Saanvi's laptop with **`/run-prompt 17`** (see `RUNBOOK.md`). Repo rules are in `CLAUDE.md`.

## Prompt (verbatim from the protocol — run this)

> Use the modality-specific annotations available in CH-SIMS as semantic supervision.\
> Measure whether the intended target-modality sentiment attribute changes after intervention and whether non-target\
> modality attributes remain stable.\
> \
> Do not describe these annotations as causal ground truth. Report target semantic change and non-target semantic drift\
> separately.

## Context

| | |
|---|---|
| Problem-statement experiment | Experiment 8 — Semantic Minimality |
| Paper tables | Table 5 — Semantic minimality (`paper/tables/table_05_semantic_minimality.md`) |
| Paper figures | F4 Target semantic change versus non-target drift |
| RQ / hypothesis | RQ2 / H2 |
| Decision gate | **Gate 2:** Does it change the target attribute with limited non-target drift? — *if not satisfied:* Redesign semantic constraints. |
| Depends on | P16 |

### Related experiment spec (problem statement, Experiment 8)

> Using CH-SIMS modality-specific annotations, measure target modality semantic change and unintended non-target semantic drift for every intervention.

### Notes for this step

- Report target semantic change and non-target drift as **separate** quantities.
- Evaluate Decision Gate 2 against the pre-registered criterion.

### Applicable stopping rules

- **SR3.** Do not change the intervention definition after observing test results.
- **SR4.** Do not claim causal effects unless the required causal assumptions and identification strategy are explicitly established.
- **SR5.** Do not use CH-SIMS modality-specific annotations as causal ground truth; use them as semantic supervision.

> [!WARNING]
> **Hard stop.** If this gate/stopping rule is not satisfied, or no pre-registered criterion exists to judge it, take the BLOCKED path: draft PR, `status:blocked`, evidence comment with @lucenity0, and do not start the next prompt. Negative results are kept and reported, never hidden or tuned away.

## Expected outputs

- Results (machine-readable + report): `distribution_preserving_counterfactual_msa/results/p17_semantic_minimality/`
- Figures: `distribution_preserving_counterfactual_msa/figures/p17_semantic_minimality/`
- Experiment log: `paper/experiment_log/P17.md` (format in `CLAUDE.md`)
- Fill the rows this prompt owns in `paper/tables/table_05_semantic_minimality.md`

<details><summary>Result table skeleton — Experiment 8</summary>

| **Intervention** | **Target change ↑** | **Text drift ↓** | **Audio drift ↓** | **Visual drift ↓** |
|----|----|----|----|----|
| Text CF |  |  |  |  |
| Audio CF |  |  |  |  |
| Visual CF |  |  |  |  |

</details>

## Definition of done

- [ ] Verbatim prompt fully executed (or BLOCKED path taken with evidence)
- [ ] Outputs committed; no raw data, large feature arrays or secrets committed
- [ ] No validation/test information used for selection, thresholds or tuning
- [ ] `paper/experiment_log/P17.md` written (incl. decisions, deviations, negative results, machine/model)
- [ ] Paper table rows filled
- [ ] Filled result table posted as a comment on this issue
- [ ] PR opened with `Closes` this issue, `no-ai-attribution` check green
