<p align="center">
  <img src="assets/hero.svg" alt="The intervention determines the attribution: the same frozen model and test utterances rank text first under every intervention except zero masking, which puts vision first." width="100%">
</p>

A multimodal sentiment model reads what someone says (text), how they say it (audio) and how they look (vision). To ask **which modality drove a prediction**, the usual move is an intervention: take one modality out, run the model again, and call the change in error that modality's contribution. The usual ways of taking it out are zeros, the training mean or added noise, and none of them is something a real speaker could produce. They push the input off the data the model was trained on, so the number may describe the model's reaction to an artificial input rather than the modality.

We compare those *removal* interventions with **natural substitution**: the modality is replaced by the representation of a real training utterance, chosen at random or by a targeted rule that flips that modality's sentiment and keeps the rest matched. Everything runs on one frozen model, under a protocol in which every criterion was committed before its result existed.

> **The short version.** Natural substitution removes 66–99.9% of the distribution shift that zero, mean and noise create, and gives the most seed-stable modality rankings. Both results hold after Holm correction and reproduce on CMU-MOSEI. The choice of intervention matters more than we expected: zero masking and noise agree only at chance level on which modality matters, and zero masking alone says vision. The targeted rule adds little over a random real donor, and no intervention agrees reliably better with occlusion sensitivity. We report all of it.

**[Results](#2--what-we-found)** · **[Limits](#3--where-it-does-not-help)** · **[Reproduce](#4--reproduce)** · **[Repository map](#5--repository-map)**

---

### §1 · The idea

<p align="center">
  <img src="assets/pipeline.svg" alt="One modality is either removed (zero, mean, noise) or substituted with a real training utterance (random or targeted); the frozen model is re-run and the change in error is checked for distribution shift, seed stability and occlusion agreement." width="100%">
</p>

- **A frozen model on purpose.** Text (BERT, 768-d), audio (LibROSA, 33-d) and visual (OpenFace 2.0, 706-d) features are mean-pooled, z-scored on training statistics and concatenated into a one-hidden-layer network. It is trained once with five seeds, checksummed and never retrained. With no attention or gating, the attribution cannot get tangled up with a fusion mechanism.
- **Five ways to replace modality *m*.** Removal: zero, training mean, Gaussian noise (0.5, 1 and 2 training standard deviations). Natural substitution: a random training utterance, or the **targeted** donor, which is the nearest training utterance in *m*'s space whose *m*-label has the opposite sentiment, whose other modalities match the original, and whose length is within a factor of two. Donors come from the training split only.
- **The contribution.** `CMC_m = L(y, ŷ′) − L(y, ŷ)`, where L is the absolute error: positive means the error grew when *m* was replaced. Ordering |CMC| over text, audio and visual gives a per-utterance modality ranking.
- **Three checks, fixed in advance.** Distribution shift (MMD² and distance to the nearest training points), seed stability (do five seed models give the same ranking?) and behavioral agreement (does CMC track how much the error grows when part of the modality is occluded?).

The equations, the donor algorithm and the statistics are in the paper's Section 3. The pre-registered definitions are in [`analysis/`](distribution_preserving_counterfactual_msa/analysis) (`*_SPEC.md`, `GATE_CRITERIA.md`).

---

### §2 · What we found

All numbers are on the 457 CH-SIMS test utterances, primary model, with 95% paired bootstrap intervals (1,000 resamples).

**Removal interventions shift the distribution; natural substitution does not.** MMD² between the original and the intervened representations (lower is better):

| Intervention | Text | Audio | Visual |
|---|---|---|---|
| Zero | 0.484 | 1.453 | 1.570 |
| Mean | 0.053 | 0.062 | 0.094 |
| Noise (medium) | 0.029 | 0.034 | 0.085 |
| **Targeted natural** | **0.009** | **0.012** | **0.002** |
| Random natural | 0.001 | −0.001 | −0.000 |
| *Validation vs test, no intervention* | −0.000 | 0.000 | −0.000 |

All nine targeted-vs-removal differences are significant after Holm correction (relative reduction 0.661 to 0.999). Random substitution sits at the natural floor by construction.

**The intervention decides which modality looks important.** Normalized contribution and the dataset-level ranking it implies:

| Intervention | Text | Audio | Visual | Ranking (seed models agreeing) |
|---|---|---|---|---|
| Zero | 0.301 | 0.252 | 0.447 | **V > T > A** (2 / 5) |
| Mean | 0.535 | 0.133 | 0.333 | T > V > A (5 / 5) |
| Noise | 0.485 | 0.169 | 0.346 | T > V > A (5 / 5) |
| Targeted natural | 0.561 | 0.102 | 0.337 | T > V > A (5 / 5) |
| Random natural | 0.531 | 0.138 | 0.331 | T > V > A (5 / 5) |

Per utterance, zero masking and noise rank the modalities alike only at chance level (Spearman 0.052 [−0.015, 0.115]).

**Natural substitution gives the most seed-stable rankings.**

<p align="center">
  <img src="assets/stability.svg" alt="Pairwise ranking agreement across seeds: zero 0.630, noise 0.704, random natural 0.771, mean 0.776, targeted natural 0.813." width="100%">
</p>

Targeted minus each removal intervention: +0.184 vs zero (d<sub>z</sub> 0.83), +0.109 vs noise (0.45), +0.037 vs mean (0.19), all significant after Holm correction.

**Hypotheses, as pre-registered:**

| Hypothesis | Gate | Verdict |
|---|---|---|
| H1 · natural substitution shifts the distribution less | G1 PASS | **supported** (15 / 15 tests in the required direction) |
| H2 · its attributions are more seed-stable | G4 PASS | **supported** (4 / 4) |
| H3 · its contributions agree better with occlusion sensitivity | G5 FAIL | not supported: better than zero and noise at some severities, behind mean at severe occlusion, and no difference survives Holm correction |
| Generalization to CMU-MOSEI (4,659 test utterances) | G6 NEEDS-JUDGEMENT | partial: shift (9 / 9) and stability (0.833 vs 0.691–0.771) reproduce; the visual k-NN check and behavioral agreement do not |

**What targeting adds over a random real donor:** a larger change in the target sentiment, less drift in the other modalities, and +0.042 seed stability. It adds no behavioral agreement and some visual-to-text and visual-to-audio leakage. Most of the gain comes from staying on the data distribution.

---

### §3 · Where it does not help

- **The behavioral test only works for text.** Occluding 75% of the text raises the error by +0.138; occluding audio or vision changes it by at most +0.006, because mean-pooled acoustic and facial features barely move. Agreement with occlusion therefore rests on text alone.
- **The behavioral reference is itself a removal.** Occlusion asks "what if part of *m* were gone?", which is the question zero and mean answer, not the substitution question. A substitution-type reference was not built.
- **One deliberately simple model.** Concatenation over mean-pooled features. Sequence-level and attention-based fusion models are untested.
- **Targeting is weak where the probes are weak.** The audio sentiment probe has validation r = 0.094, so audio targeting is close to random. MOSEI has no per-modality labels, so it tests a weaker variant of the rule.
- **Human inspection did not support the targeted swaps.** A Mandarin-speaking evaluator judged about 9 in 10 targeted pairs to change content, speaker or setting as well as sentiment. The criterion asked for something a real replacement cannot do by design; it is reported in full, unchanged, in the paper's Appendix.
- **CMC is a counterfactual contribution estimate for a frozen model.** We claim no causal effect, and the CH-SIMS per-modality labels serve only as semantic supervision.

---

### §4 · Reproduce

```bash
cd distribution_preserving_counterfactual_msa
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements-lock.txt      # torch 2.14.1+cu130; on a machine without an NVIDIA GPU, install torch==2.14.1 from the CPU index
python -m pytest                           # unit tests, no data needed
```

The datasets are not included (publisher licences). Get CH-SIMS v1 and CMU-MOSEI from the MMSA release (links in [`config.yaml`](distribution_preserving_counterfactual_msa/config.yaml)), place them where `config.yaml` → `datasets` says (e.g. `data/raw/CH-SIMS/Processed/unaligned_39.pkl`), and check them against the SHA-256 values in `results/p01_audit_ch_sims/audit.json` and `results/p28_external_mosei/audit.json`.

The five frozen models are committed (`results/p08_multimodal_concat_baseline/checkpoints/`) and their SHA-256 is asserted before every use ([`FROZEN.md`](distribution_preserving_counterfactual_msa/FROZEN.md)). From there, each step writes `results/<step>/` (a `report.md` plus JSON/CSV) and `figures/<step>/`. Run them in this order:

```bash
python -m experiments.p03_feature_pipeline            # pooled features from the release (Table 4)
python -m experiments.p10_zero_masking                # removal interventions (Table 6)
python -m experiments.p11_mean_replacement
python -m experiments.p12_noise_intervention
python -m experiments.p13_distribution_shift
python -m experiments.p14_candidate_replacements      # targeted and random donors
python -m experiments.p16_compare_distribution_shift  # Table 7, Fig. 2
python -m experiments.p17_semantic_minimality         # Appendix, Table 17
python -m experiments.p18_cross_modal_leakage         # Appendix, Table 18
python -m experiments.p19_compute_cmc                 # Table 8
python -m experiments.p20_attribution_stability       # Tables 9, 10, Fig. 3
python -m experiments.p21_gating_model                # reference models with learned weights
python -m experiments.p22_attention_model
python -m experiments.p23_weight_contribution_gap     # Table 13
python -m experiments.p24_controlled_corruption       # Table 11
python -m experiments.p25_cmc_vs_corruption           # Table 12, Fig. 4
python -m experiments.p26_integrated_quality_table
python -m experiments.p27_statistical_analysis        # Holm-corrected tests, Tables 14, 16
```

CMU-MOSEI, with everything above frozen (Table 15, Fig. 5):

```bash
python -m experiments.p28_mosei_audit
python -m experiments.p28_mosei_features
python -m experiments.p28_clip_durations              # ffprobe over 22,856 clips; resumes if stopped
python -m experiments.p28_train_models --family concat    # then gating, attention
python -m experiments.p28_candidates
python -m experiments.p28_predict --part interventions    # then --part corruption
python -m experiments.p28_shift
python -m experiments.p28_external_mosei
```

Seeds are fixed in `config.yaml`, and any setting can be overridden per run with `--seed` or `--set key.sub=value`. `python -m experiments.p30_reproducibility_audit` re-checks the whole study (49 checks: 44 pass, 2 not applicable, 3 record-keeping failures that change no result), including a bit-identical rebuild of the CH-SIMS features.

**The protocol in five lines** ([`docs/experiment_protocol.md`](docs/experiment_protocol.md)):
1. Official splits; train fits, validation chooses, test reports. Means, noise scales, probes and donors come from training data only.
2. Every metric, the donor rule, the occlusion rule and each pass/fail criterion were committed in their own commit before the result they govern. The git timestamps are the record.
3. The model was frozen before any intervention ran, and nothing was changed after test results were seen.
4. 1,000 paired bootstrap resamples, Holm correction per family of hypotheses, effect sizes alongside p-values, five seeds.
5. Negative results are reported as recorded.

---

### §5 · Repository map

| Path | What it holds |
|---|---|
| [`distribution_preserving_counterfactual_msa/`](distribution_preserving_counterfactual_msa) | The study: `interventions/` (zero, mean, noise, natural substitution), `corruption/` (occlusion), `models/`, `analysis/` (metrics, statistics and the pre-registered specs), `experiments/` (one entry point per step) |
| [`…/results/`](distribution_preserving_counterfactual_msa/results) | Every result behind the paper, one folder per step, each with a `report.md` |
| [`paper/experiment_log/`](paper/experiment_log) | One log per step: what was run, results with intervals, every decision and the split it was made on, deviations, negative results |
| [`paper/rq_summaries/`](paper/rq_summaries) | One page per research question |
| [`docs/`](docs) | The problem statement and experiment protocol the study follows |
| [`prompts/`](prompts) | The 31 step definitions (P00–P30), each run as one GitHub issue and closed by one pull request |

The repo follows the protocol's numbering, which has four research questions; the paper reports three. Paper RQ2 (stability) is protocol RQ3, paper RQ3 (behavioral agreement) is protocol RQ4, and protocol RQ2 (semantic minimality and leakage) is the paper's Appendix.

---

### §6 · Team

Rekha G S · Kayarvizhy N · Nafees · Gajalakshmi, Department of Computer Science and Engineering, B.M.S. College of Engineering, Bengaluru.

**Cite as:** Rekha G S, Kayarvizhy N, Nafees and Gajalakshmi. *The Intervention Determines the Attribution: Distribution-Preserving Natural Substitution for Stable Modality Attribution in Multimodal Sentiment Analysis.* B.M.S. College of Engineering, 2026.

**Data:** CH-SIMS, CMU-MOSEI, BERT and OpenFace keep their own licences and are not part of this repository.
