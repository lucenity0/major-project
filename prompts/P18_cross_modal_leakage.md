**Phase 4 — Validate Semantic Minimality and Leakage** · Prompt 18 of 30 · 🚦 decision gate · 🏁 closes a supervisor checkpoint

Run on Saanvi's laptop with **`/run-prompt 18`** (see `RUNBOOK.md`). Repo rules are in `CLAUDE.md`.

## Prompt (verbatim from the protocol — run this)

> Train simple frozen unimodal probes using training data only.\
> Use them to determine whether an intervention intended to change modality m also unintentionally changes information\
> associated with the other modalities.\
> \
> Report leakage separately for text, audio, and visual targets. Avoid using the test set to tune probe architecture\
> or thresholds.

## Context

| | |
|---|---|
| Problem-statement experiment | Experiment 9 — Cross-Modal Leakage |
| Paper tables | Table 6 — Cross-modal leakage (`paper/tables/table_06_cross_modal_leakage.md`) |
| Paper figures | — |
| RQ / hypothesis | RQ2 / H2 |
| Decision gate | **Gate 3:** Is cross-modal leakage acceptably small? — *if not satisfied:* Improve candidate matching. |
| Supervisor checkpoint | **After Phase 4:** Evidence on target semantic change, non-target drift, and cross-modal leakage. |
| Depends on | P17 |

### Related experiment spec (problem statement, Experiment 9)

> Use frozen unimodal probes trained only on training data to test whether an intervention on one modality unintentionally changes non-target modality attributes. Report leakage separately.

### Notes for this step

- Probes are trained on training data only and frozen; probe architecture and thresholds come from train/validation only.
- Evaluate Decision Gate 3 against the pre-registered criterion.

### Applicable stopping rules

- **SR2.** Do not proceed if validation/test information leaks into candidate selection or parameter tuning.
- **SR3.** Do not change the intervention definition after observing test results.
- **SR4.** Do not claim causal effects unless the required causal assumptions and identification strategy are explicitly established.

> [!WARNING]
> **Hard stop.** If this gate/stopping rule is not satisfied, or no pre-registered criterion exists to judge it, take the BLOCKED path: draft PR, `status:blocked`, evidence comment with @lucenity0, and do not start the next prompt. Negative results are kept and reported, never hidden or tuned away.

## Expected outputs

- Results (machine-readable + report): `distribution_preserving_counterfactual_msa/results/p18_cross_modal_leakage/`
- Figures: `distribution_preserving_counterfactual_msa/figures/p18_cross_modal_leakage/`
- Experiment log: `paper/experiment_log/P18.md` (format in `CLAUDE.md`)
- Fill the rows this prompt owns in `paper/tables/table_06_cross_modal_leakage.md`
- Supervisor checkpoint summary: `paper/checkpoints/phase-4.md`

<details><summary>Result table skeleton — Experiment 9</summary>

| **Intervention** | **Target change** | **Text leakage ↓** | **Audio leakage ↓** | **Visual leakage ↓** |
|----|----|----|----|----|
| Text CF |  |  |  |  |
| Audio CF |  |  |  |  |
| Visual CF |  |  |  |  |

</details>

## Definition of done

- [ ] Verbatim prompt fully executed (or BLOCKED path taken with evidence)
- [ ] Outputs committed; no raw data, large feature arrays or secrets committed
- [ ] No validation/test information used for selection, thresholds or tuning
- [ ] `paper/experiment_log/P18.md` written (incl. decisions, deviations, negative results, machine/model)
- [ ] Paper table rows filled
- [ ] Filled result table posted as a comment on this issue
- [ ] PR opened with `Closes` this issue, `no-ai-attribution` check green
- [ ] Checkpoint summary written and posted on the tracker (mentions @lucenity0)
