# The Intervention Determines the Attribution

This repo holds the code, results and pre-registration record for **"The Intervention Determines the Attribution: Distribution-Preserving Natural Substitution for Stable Modality Attribution in Multimodal Sentiment Analysis"** by Rekha G S, Kayarvizhy N, Nafees and Gajalakshmi (BMS College of Engineering, Bangalore).

**Status:** complete. All 31 pre-registered steps (P00–P30) are finished and merged. Manuscript v4 is in [`paper/manuscript/`](paper/manuscript/).

## Start here

| Doc | What it holds |
|---|---|
| [paper/manuscript/](paper/manuscript/) | **The paper** (v4, .docx) and its five figures |
| [analysis/GATE_CRITERIA.md](distribution_preserving_counterfactual_msa/analysis/GATE_CRITERIA.md) | Pass/fail criteria for every hypothesis, committed before the results they judge |
| [paper/experiment_log/](paper/experiment_log/) | One log per step (P00–P30): what was run, results with CIs, decisions and the split each was chosen on, deviations, negative results |
| [paper/rq_summaries/](paper/rq_summaries/) | One page per research question: answer, evidence table, gate outcome, caveats |
| [results/p30_reproducibility_audit/](distribution_preserving_counterfactual_msa/results/p30_reproducibility_audit/) | Final audit: 49 pre-registered checks re-run (44 pass, 2 not applicable, 3 record-keeping failures that change no result) |
| [docs/](docs/) | The original problem statement and experiment protocol the study follows |

## Method in one paragraph

A simple frozen model (T+A+V concatenation over mean-pooled, z-scored features; 5 seeds, checksummed, never retrained) scores each CH-SIMS test utterance. One modality is then replaced, and the change in absolute error is that modality's **counterfactual modality contribution**, `CMC_m = L(y, ŷ_CF,m) − L(y, ŷ)`. Five replacements are compared. Three are *removal* interventions: zero, training mean and Gaussian noise. Two are *natural substitution*, where the modality is swapped for a real training utterance's representation, chosen either at random or by a **targeted rule**. The targeted rule picks the nearest training donor whose label for that modality has the opposite sentiment, whose other modalities match, and whose length is similar. Donors come from the training split only. Each intervention is judged on distribution shift (MMD², k-NN distance), seed stability of the per-utterance modality ranking, and agreement with controlled-occlusion sensitivity. All judgements use 1,000 paired bootstrap resamples and Holm correction. The method is then frozen and re-run on CMU-MOSEI.

![Overview of the evaluation framework](paper/manuscript/figures/figure1.png)

## Results

| Paper RQ | Question | Gate | Verdict |
|---|---|---|---|
| RQ1 | Do removal interventions shift the distribution, and does natural substitution avoid it? | G1 PASS | **Supported.** 66–99.9% less MMD² than zero, mean and noise (9/9 paired comparisons significant after Holm) |
| RQ2 | Are natural-substitution attributions more stable across seeds? | G4 PASS | **Supported.** Pairwise ranking agreement 0.813 [0.798, 0.828] vs 0.630–0.776 |
| RQ3 | Do contribution estimates agree better with occlusion sensitivity? | G5 FAIL | **Not supported.** No intervention is reliably better once Holm correction is applied; mean replacement is ahead at severe occlusion |
| External | Does it hold on CMU-MOSEI with the method frozen? | G6 NEEDS-JUDGEMENT | **Partly.** Shift (9/9) and stability reproduce; the visual k-NN check and behavioral agreement do not |

The intervention also decides which modality looks important. Zero masking and noise give per-utterance rankings that agree only at chance level (Spearman 0.052 [−0.015, 0.115]). Zero masking is the only intervention that ranks vision above text. Compared with a random real donor, the targeted rule adds a small stability gain (+0.042 PA) and no behavioral gain. **Every negative result is reported as recorded.** No intervention, threshold or model was changed after test results were seen.

### Numbering: paper vs repo

The repo follows the original protocol, which has four research questions. The paper reports three, and moves the semantic-minimality and leakage checks to its Appendix.

| Paper | Repo / protocol | Steps |
|---|---|---|
| RQ1, H1, G1 | RQ1, H1, G1 | P10–P13, P16 |
| RQ2, H2, G4 | RQ3, H3, G4 | P19–P23 |
| RQ3, H3, G5 | RQ4, H4, G5 | P24, P25 |
| Appendix (minimality, leakage, human inspection) | RQ2, H2, G2, G3 | P15, P17, P18 |
| External validation, G6 | G6 | P28 |

## Where each number comes from

Paths are under [`distribution_preserving_counterfactual_msa/results/`](distribution_preserving_counterfactual_msa/results/). Each folder has a `report.md` and machine-readable JSON/CSV, with figures in the matching `figures/` folder.

| Paper | Results folder |
|---|---|
| Table 3, 4 (data, features) | `p01_audit_ch_sims`, `p02_verify_alignment`, `p03_feature_pipeline`, `p04_feature_quality` |
| Table 5 (baselines) | `p05`–`p08` (unimodal, concatenation), `p09_freeze_baseline`, `p21_gating_model`, `p22_attention_model` |
| Table 6 (removal interventions) | `p10_zero_masking`, `p11_mean_replacement`, `p12_noise_intervention`, `p13_distribution_shift` |
| Table 7, Fig. 2 (distribution shift) | `p16_compare_distribution_shift` (donor tables in `p14_candidate_replacements`) |
| Table 8 (CMC) | `p19_compute_cmc` |
| Tables 9, 10, Fig. 3 (agreement, stability) | `p20_attribution_stability` |
| Table 11 (occlusion) | `p24_controlled_corruption` |
| Table 12, Fig. 4 (behavioral agreement) | `p25_cmc_vs_corruption`, Holm-adjusted in `p27_statistical_analysis` |
| Table 13 (learned weights) | `p23_weight_contribution_gap` |
| Tables 14, 16 (targeted vs random, hypotheses) | `p27_statistical_analysis` (with `all_rq/` for the Appendix hypothesis) |
| Table 15, Fig. 5 (CMU-MOSEI) | `p28_external_mosei` |
| Tables 17, 18, human inspection (Appendix) | `p17_semantic_minimality`, `p18_cross_modal_leakage`, `p15_manual_inspection` |
| Section 7.1 (removal vs substitution) | `posthoc_notes/g5_mechanism.json`, descriptive and computed after the gate was judged |

## Pre-registration

Every metric definition, the donor rule, the occlusion rule and every gate criterion were committed in their own commit **before** the result they govern. The git timestamps are the evidence, and every merge is a merge commit so those commits stay visible. Each step was one GitHub issue (verbatim prompt in [`prompts/`](prompts/)) closed by one PR. All 31 steps ran on one machine (fingerprint in [`ENVIRONMENT.md`](distribution_preserving_counterfactual_msa/ENVIRONMENT.md)), executed with Claude Code; each experiment log records the tool and model version. Supervisor decisions made along the way are recorded in [`CLAUDE.md`](CLAUDE.md) and on the linked issues.

## Reproduce

```bash
cd distribution_preserving_counterfactual_msa
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements-lock.txt     # pins torch 2.14.1+cu130; without an NVIDIA GPU, install torch==2.14.1 from the CPU index
python -m pytest
python -m experiments.p30_reproducibility_audit   # re-runs the 49 pre-registered checks
```

The five frozen seed models are committed (`results/p08_multimodal_concat_baseline/checkpoints/`, SHA-256 in [`FROZEN.md`](distribution_preserving_counterfactual_msa/FROZEN.md)), so nothing needs retraining. Feature arrays are not committed. `python -m experiments.p03_feature_pipeline` rebuilds them from the dataset release, and the P30 audit confirmed the rebuild is bit-identical. The pinned text encoders (bert-base-chinese, bert-base-uncased) are fetched once; their revisions are in `config.yaml`.

**Data is not redistributed.** CH-SIMS and CMU-MOSEI are licensed by their publishers. Download the MMSA releases (links in `config.yaml`), place them at the paths `config.yaml` → `datasets` gives (for example `data/raw/CH-SIMS/Processed/unaligned_39.pkl`), and check them against the SHA-256 values in `results/p01_audit_ch_sims/audit.json` and `results/p28_external_mosei/audit.json`.

## Layout

```
paper/
  manuscript/       the paper (.docx) and figures
  experiment_log/   P00.md … P30.md, one per step
  rq_summaries/     one page per research question
  tables/           paper tables as filled by each step
  checkpoints/      supervisor-checkpoint summaries
  posthoc_notes/    descriptive analyses after the gates, labelled as such
distribution_preserving_counterfactual_msa/
  interventions/    zero, mean, noise, natural substitution (random, targeted)
  analysis/         metrics, CMC, stability, leakage, inference + the pre-registered specs (*.md)
  corruption/       controlled occlusion
  models/           concatenation, gating and attention models; frozen loader (checks SHA-256)
  experiments/      one entry point per step
  results/ figures/ pNN_<slug>/ per step
  tests/
docs/               problem statement and experiment protocol
prompts/            the 31 step prompts, verbatim
scripts/            issue sync, status, attribution check, Word export
```

## Repository rules

- No raw data, processed features or caches are committed; only SHA-256 manifests.
- No AI attribution in commit messages or PRs. This is enforced by `.githooks/commit-msg` and the `no-ai-attribution` CI check.
- Results are never edited after the fact. Each gate outcome is final as recorded.
