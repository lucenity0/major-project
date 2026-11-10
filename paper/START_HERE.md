# Start here: Distribution-Preserving Counterfactual MSA study (handover)

This drive holds the complete study: the results to read, the full project to re-run or audit, and the discussion
behind every decision. All 31 steps (P00–P30) are finished. Every rule was committed to git before the results it
governs, and every negative result is reported.

## The results in one table

| Research question | Answer | Gate |
|---|---|---|
| RQ1: do zero/mean/noise create distribution artifacts, and does the proposed intervention create less? | **Supported.** 66–99.9% less shift than every conventional intervention | G1 PASS |
| RQ2: does the swap change only the target sentiment? (excluded from the main paper by the supervisor) | **Not supported.** Inspection unsound, drift reduced, visual leakage above random | G2 PASS, G3 FAIL |
| RQ3: is the attribution more stable? | **Supported across model seeds.** Ranking agreement 0.813, against 0.630–0.776 | G4 PASS |
| RQ4: does it track corruption sensitivity better? | **Not supported.** Better than zero and noise, not better than mean replacement | G5 FAIL |
| CMU-MOSEI external validation | **Partly reproduces.** Primary shift (9/9) and stability reproduce. One visual k-NN check and G5 do not | G6 NEEDS-JUDGEMENT |

**Conclusion:** replacing a modality with a real training sample, instead of zeros, the mean or noise, keeps the data
natural and makes modality rankings more stable. The targeted counterfactual selection is no better than a random
real sample on CH-SIMS (a small advantage on MOSEI). Its contribution estimates do not track corruption sensitivity
better than mean replacement.

## What is on the drive

| Folder | What it is |
|---|---|
| `Supervisor_Export_<date>/` | **Read this.** One Word file per step, grouped by research question, with figures. Also the RQ summaries, the supervisor checkpoints, the post-hoc notes and the GitHub discussion history |
| `major-project/` | The complete project: code, results, figures, logs, the frozen models, the professor's two documents (`docs/`) and the full git history (`.git`, the evidence of pre-registration timing) |
| `major-project/distribution_preserving_counterfactual_msa/data/raw/` | The datasets, if included, already in the places the code expects |
| `CHECKSUMS.txt` | SHA-256 of every large file on the drive, to check the copy |

## Where to find what

- **Each step:** `paper/experiment_log/P00.md`–`P30.md` (also as Word in the export). Each has "In plain words",
  results with CIs, decisions with the split they were chosen on, deviations, negative results and the gate outcome.
- **Answers per research question:** `paper/rq_summaries/RQ1.md`–`RQ4.md`.
- **Decisions taken during the study:** `CLAUDE.md`, section "Supervisor decisions in force". The full reasoning is
  in the GitHub discussion export (issues #16, #26 and #29 especially).
- **Post-hoc explanations (not pre-registered; they change nothing):** `paper/posthoc_notes/`. Why mean replacement
  wins G5, how to read the 90–96% inspection result, and follow-up options that need the supervisor's approval.
- **Pre-registered rules:** `distribution_preserving_counterfactual_msa/analysis/*.md`,
  `interventions/CANDIDATE_SPEC.md`, `interventions/INSPECTION_PROTOCOL.md`, `corruption/CORRUPTION_SPEC.md`.
- **Reproducibility audit:** `paper/experiment_log/P30.md`. 49 checks: 44 pass, 2 not applicable, 3 record-keeping
  failures that change no result.

## To re-run or audit

1. Python 3.12. In `major-project/distribution_preserving_counterfactual_msa/`:
   `python -m venv .venv`, then `.venv/Scripts/pip install -r requirements-lock.txt` (Windows; on macOS or Linux use
   `.venv/bin/`). The lock file pins PyTorch for CUDA 13. On a machine without an NVIDIA GPU, install the same torch
   version from the CPU index. No retraining is needed: the frozen models are included.
2. Internet access is needed once, to fetch the pinned text encoders (bert-base-chinese and bert-base-uncased, revisions
   in `config.yaml`).
3. The datasets go exactly where `config.yaml` → `datasets` says, e.g.
   `data/raw/CH-SIMS/Processed/unaligned_39.pkl`. If they are not on the drive, download them from the MMSA release
   links in `config.yaml` and check them against the SHA-256 values recorded in `results/p01_audit_ch_sims/audit.json`
   and `results/p28_external_mosei/audit.json`.
4. Tests: `.venv/Scripts/python -m pytest`.
5. Whole-study check: `.venv/Scripts/python -m experiments.p30_reproducibility_audit` re-runs the 49 pre-registered
   checks. Checks that need files not on the drive (for example the CMU-MOSEI raw clips) cannot run.

## For an AI assistant (e.g. Claude Code) opening this project

- Treat it as a **read-only audit** unless told otherwise. Do not use `/run-prompt`: every step was required to run on
  one machine, and the command refuses elsewhere by design (machine fingerprint in `ENVIRONMENT.md`).
- Follow `CLAUDE.md`. Results are never edited, and every gate outcome is final as recorded.

## Disclosures

- Every step was executed with Claude Code (model and version recorded in each log header) on one laptop, under the
  team's supervision. Decisions at gates were taken by people and are recorded in the GitHub discussion.
- CH-SIMS and CMU-MOSEI are licensed for research use and must not be redistributed further.
- The P15 Mandarin-fluent evaluator is anonymised.
