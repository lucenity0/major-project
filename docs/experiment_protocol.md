**Step-by-Step Experimental Protocol\
Distribution-Preserving Counterfactual Intervention for Faithful Modality Attribution in Multimodal Sentiment Analysis**

**Purpose.** This protocol is written as a sequence of executable prompts that a student can give to an AI coding assistant or use as a development checklist. The experiment must be implemented as a standalone study and must not reuse RAMWN/TG-RAMWN code, checkpoints, reliability scores, trust gates, uncertainty scores, or previous experimental results.

**Core research chain:** Distribution Shift → Semantic Minimality → Cross-Modal Leakage → Attribution Stability → Behavioral Validity.

# Phase 0 — Standalone Project Setup

## Prompt 0 — Create the standalone project

Create a completely new project named distribution_preserving_counterfactual_msa for multimodal sentiment analysis.\
Do not import or reuse any code, checkpoints, reliability scores, trust gates, uncertainty estimates, quality scores,\
or previous results from RAMWN or TG-RAMWN.\
\
Create this directory structure:\
data/raw, data/processed, data/splits, features/text, features/audio, features/visual,\
models, interventions, corruption, experiments, analysis, configs, results, figures, logs.\
\
Create requirements.txt, README.md, config.yaml, seed management, experiment logging, and a reproducible run configuration.\
Do not implement the research method yet. First make the project executable and reproducible.

## Prompt 1 — Audit CH-SIMS

Load the official CH-SIMS dataset and perform a complete dataset audit.\
Verify train/validation/test splits; text, audio, and visual modalities; multimodal labels; modality-specific annotations;\
missing values; duplicates; label ranges; segment duration; and speaker metadata where available.\
\
Do not modify the data. Save a machine-readable audit file and a human-readable audit report in results/.\
Clearly identify any ambiguity instead of guessing.

## Prompt 2 — Verify modality alignment

Verify that text, audio, and visual segments correspond to the same utterance/sample.\
Randomly inspect at least 20 samples across the dataset splits and report IDs, modality availability, and alignment status.\
Create an alignment report. Stop the experiment if alignment errors are found and do not silently repair them.

## Prompt 3 — Build a fixed feature pipeline

Implement a fixed feature-extraction pipeline for text, audio, and visual modalities.\
Document extractor/model name and version, feature dimensionality, preprocessing, normalization, temporal aggregation,\
and missing-modality handling. Create a sample-level manifest linking IDs to all modality features.\
The same preprocessing must be used for all intervention experiments.

## Prompt 4 — Check feature quality

Perform descriptive quality checks on text, audio, and visual features.\
Report dimensions, missingness, basic distributions, outliers, and representative visualizations.\
Save all statistics and figures. Do not tune the research method based on test-set observations.

# Phase 1 — Establish Frozen Baselines

## Prompt 5 — Train text-only baseline

Train a text-only sentiment model using the fixed training/validation/test protocol.\
Use the validation set for model selection and keep the test set untouched until final evaluation.\
Save checkpoint, configuration, metrics, predictions, and random seed.

## Prompt 6 — Train audio-only baseline

Train an audio-only sentiment model under the same split and evaluation protocol.\
Save checkpoint, configuration, metrics, predictions, and random seed.

## Prompt 7 — Train visual-only baseline

Train a visual-only sentiment model under the same split and evaluation protocol.\
Save checkpoint, configuration, metrics, predictions, and random seed.

## Prompt 8 — Train simple multimodal baseline

Train a simple multimodal model using feature concatenation followed by a prediction head.\
Do not use attention, modality reliability, uncertainty, trust gates, GNNs, auxiliary losses, or adaptive weighting.\
The purpose is to obtain a clean frozen multimodal baseline.

## Prompt 9 — Freeze the baseline

Select the final baseline configuration using validation data only.\
Save the frozen model checkpoint, preprocessing configuration, feature manifest, random seed, and exact evaluation script.\
From this point onward, the frozen baseline must not be retrained during intervention experiments.

# Phase 2 — Conventional Counterfactual Interventions

## Prompt 10 — Zero masking

For each modality separately, create a zero-masking intervention while keeping the other two modalities unchanged.\
For every sample, generate T-masked, A-masked, and V-masked versions.\
Run the frozen multimodal model and record predictions and loss changes.\
Do not interpret the result as causal evidence yet.

## Prompt 11 — Mean replacement

For each modality separately, replace the target modality with its training-set mean representation.\
Compute T-mean, A-mean, and V-mean interventions. Do not calculate the mean using validation or test samples.\
Run the frozen model and save predictions, losses, and intervention metadata.

## Prompt 12 — Noise intervention

Create mild, medium, and severe noise interventions independently for text, audio, and visual representations.\
Set noise parameters using training-set statistics only. Keep all other modalities unchanged.\
Record the exact noise parameters, predictions, and loss changes for every condition.

## Prompt 13 — Measure distribution shift

Compare original and intervened modality representations using Maximum Mean Discrepancy (MMD) as the primary distribution-shift metric.\
Use only one additional complementary distance metric.\
Report bootstrap 95% confidence intervals. Do not yet claim that lower distribution shift proves better attribution.

# Phase 3 — Design the Distribution-Preserving Counterfactual Intervention

## Prompt 14 — Build candidate counterfactual replacements

Design a distribution-preserving replacement mechanism using naturally occurring training-set candidates.\
For a target modality, select a candidate that changes the intended modality-level sentiment attribute while minimizing\
representation distance and preserving non-target contextual characteristics as far as measurable.\
\
Do not use validation/test samples as candidate sources. Define explicit candidate-selection constraints separately for\
text, audio, and visual modalities. Do not simply replace one speaker, scene, or utterance with an unrelated sample.\
Document every constraint, distance function, threshold, and fallback rule before running the final experiment.

## Prompt 15 — Manually inspect candidate pairs

Before the full experiment, inspect 100 candidate original-counterfactual pairs per modality.\
Classify each pair as successful, partially successful, or unsuccessful using predefined criteria:\
(1) target modality semantic attribute changes,\
(2) unrelated semantic content is minimally changed,\
(3) nuisance/context differences are minimized,\
(4) no obvious cross-modal inconsistency is introduced.\
\
Save the inspection protocol and results. Do not cherry-pick examples for the final quantitative analysis.

## Prompt 16 — Compare intervention distribution shift

Compare zero masking, mean replacement, noise intervention, and the proposed distribution-preserving intervention.\
For each modality, compute MMD and one secondary distribution metric with bootstrap 95% confidence intervals.\
Produce a table comparing the four intervention types. Do not combine metrics into an arbitrary composite score.

# Phase 4 — Validate Semantic Minimality and Leakage

## Prompt 17 — Test semantic minimality

Use the modality-specific annotations available in CH-SIMS as semantic supervision.\
Measure whether the intended target-modality sentiment attribute changes after intervention and whether non-target\
modality attributes remain stable.\
\
Do not describe these annotations as causal ground truth. Report target semantic change and non-target semantic drift\
separately.

## Prompt 18 — Test cross-modal leakage

Train simple frozen unimodal probes using training data only.\
Use them to determine whether an intervention intended to change modality m also unintentionally changes information\
associated with the other modalities.\
\
Report leakage separately for text, audio, and visual targets. Avoid using the test set to tune probe architecture\
or thresholds.

# Phase 5 — Compute Counterfactual Modality Contribution

## Prompt 19 — Compute CMC

For each intervention and each target modality, compute Counterfactual Modality Contribution:\
CMC_m = L(y, prediction_counterfactual_m) - L(y, prediction_original).\
\
A positive value means the intervention increased prediction error.\
Call this a counterfactual contribution estimate. Do not call it a proven causal effect.\
Compute CMC for zero, mean, noise, and proposed distribution-preserving interventions.

## Prompt 20 — Measure attribution stability

Evaluate stability of modality attribution across intervention variants and random seeds.\
Use Spearman correlation, Kendall correlation, and pairwise ranking agreement.\
Report confidence intervals and identify whether modality rankings are stable across intervention choices.

# Phase 6 — Compare Learned Modality Importance with Counterfactual Contribution

## Prompt 21 — Train a simple gating model

Train a simple multimodal gating model that produces modality weights.\
Do not introduce reliability estimation, uncertainty modeling, trust gates, auxiliary losses, GNNs, or complex adaptive modules.\
Save per-sample modality weights for the frozen evaluation protocol.

## Prompt 22 — Train a simple attention model

Train a simple attention-based multimodal model and save its per-sample modality weights.\
Keep the architecture simple and use the same data splits and evaluation protocol.

## Prompt 23 — Compute Weight–Contribution Gap

Compare learned modality weights with normalized counterfactual contribution estimates.\
Compute:\
WCG = (1/3) \* sum_m \|w_m - C_m\|\
where w_m and C_m are normalized modality importance values.\
\
Also compute Spearman correlation, Kendall correlation, and pairwise ranking agreement.\
Do not interpret a low WCG as proof of causal faithfulness; use it as an agreement diagnostic.

# Phase 7 — Behavioral Validation with Controlled Corruption

## Prompt 24 — Create controlled modality corruption

Create independent mild, medium, and severe corruptions for text, audio, and visual modalities.\
Examples may include controlled perturbations appropriate to each modality, but define them before running the final\
analysis. Keep corruption experiments separate from the counterfactual replacement mechanism.

## Prompt 25 — Compare CMC with corruption sensitivity

For each modality compute corruption sensitivity:\
CS_m = L(y, prediction_corrupted_m) - L(y, prediction_original).\
\
Measure the Spearman relationship between CMC_m and CS_m across samples/modalities.\
Compare the relationship for zero, mean, noise, and proposed interventions.\
Interpret this as behavioral validation, not causal proof.

## Prompt 26 — Build the integrated intervention-quality table

Create one final table containing, for each intervention and modality:\
distribution shift, target semantic change, non-target semantic drift, cross-modal leakage,\
attribution stability, and behavioral correlation.\
\
Do not create an arbitrary single composite score. Keep each dimension separately interpretable.

# Phase 8 — Statistical Analysis and External Validation

## Prompt 27 — Statistical analysis

Use 1,000 bootstrap resamples for confidence intervals unless a preregistered alternative is justified.\
Use paired comparisons wherever the same samples are evaluated under two interventions.\
Report effect sizes, confidence intervals, and p-values where appropriate.\
Do not perform unplanned hypothesis fishing or select metrics after seeing results.

## Prompt 28 — External validation on CMU-MOSEI

After the CH-SIMS method and thresholds are frozen, repeat the core evaluation on CMU-MOSEI.\
Reproduce the baseline, conventional interventions, proposed intervention, distribution-shift analysis,\
CMC, attribution stability, and controlled corruption analysis.\
Do not retune the method using test results from CMU-MOSEI.

## Prompt 29 — Qualitative analysis

Perform qualitative analysis using predefined selection criteria:\
successful/unsuccessful intervention, high/low CMC, high/low distribution shift,\
high/low leakage, and high/low weight–contribution disagreement.\
Do not cherry-pick examples merely because they support the hypothesis.\
Save all selected examples and the selection rule.

## Prompt 30 — Reproducibility audit

Perform a final reproducibility audit.\
Check data leakage, test-set tuning, candidate leakage, inconsistent preprocessing, random seeds,\
missing experiment logs, undocumented thresholds, inconsistent feature extraction, and accidental reuse\
of previous RAMWN/TG-RAMWN artifacts.\
\
Create a final reproducibility checklist and mark every item PASS, FAIL, or NOT APPLICABLE.

# Student Stopping Rules

- Do not proceed to the next phase if data alignment is incorrect.

- Do not proceed if validation/test information leaks into candidate selection or parameter tuning.

- Do not change the intervention definition after observing test results.

- Do not claim causal effects unless the required causal assumptions and identification strategy are explicitly established.

- Do not use CH-SIMS modality-specific annotations as causal ground truth; use them as semantic supervision.

- Do not add RAMWN/TG-RAMWN components or stack reliability, uncertainty, trust, GNN, or multiple auxiliary mechanisms into the proposed method.

- Do not optimize the study around higher sentiment accuracy; the central question is whether the intervention gives a more valid modality-level attribution.

# Supervisor Checkpoints

| Checkpoint | Evidence required |
|----|----|
| After Phase 0–1 | Dataset audit, alignment report, fixed features, unimodal and multimodal baseline. |
| After Phase 2 | Evidence that conventional interventions can create measurable distribution shift. |
| After Phase 3 | Precisely defined proposed intervention and documented candidate-selection constraints. |
| After Phase 4 | Evidence on target semantic change, non-target drift, and cross-modal leakage. |
| After Phase 5 | CMC estimates and attribution stability results. |
| After Phase 6 | Weight–contribution agreement/disagreement analysis. |
| After Phase 7 | Behavioral relationship between CMC and controlled corruption sensitivity. |
| After Phase 8 | Statistical analysis, external validation, qualitative audit, and reproducibility checklist. |

# Expected Scientific Logic

The intended evidence chain is: conventional interventions may introduce distribution shift; the proposed intervention should reduce that shift while changing the intended target-modality semantic attribute; it should also minimize non-target semantic drift and cross-modal leakage; the resulting CMC estimates should be more stable across intervention conditions and show a stronger relationship with controlled behavioral sensitivity. If these conditions are not supported, the result should be reported as a negative or inconclusive finding rather than forcing the proposed method to appear successful.

# Important Implementation Note

The most technically sensitive part of this study is Prompt 14. The student must define modality-specific candidate constraints carefully. A replacement that merely changes the speaker, recording environment, topic, facial identity, or unrelated content is not automatically a valid counterfactual. The candidate-selection mechanism must therefore be documented and evaluated before the full experiment.
