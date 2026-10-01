**Distribution-Preserving Counterfactual Intervention\
for Faithful Modality Attribution in Multimodal Sentiment Analysis**

*End-to-End Experimental Study and Student Implementation Guide*

Standalone study. Do not reuse RAMWN, TG-RAMWN, previous reliability/uncertainty/trust scores, checkpoints, or previous experimental results.

# 1. Problem Statement

Existing multimodal sentiment models estimate modality contribution using attention, modality weights, or intervention-based attribution. However, zero-masking, mean replacement and noise injection can create inputs outside the natural modality distribution. A resulting prediction change may therefore reflect artificial distribution shift rather than semantic modality contribution. Generative counterfactuals can reduce some OOD problems but may introduce additional semantic or generative artifacts.

Research Objective: To develop and experimentally validate a distribution-preserving counterfactual intervention framework that isolates the semantic contribution of an individual modality while minimizing out-of-distribution shift, unintended semantic changes, and cross-modal leakage.

This problem is grounded in the uploaded literature survey, which identifies the Generative Counterfactual Dilemma (faithfulness versus plausibility/OOD collapse) as a critical research gap.

# 2. Research Questions

- RQ1. To what extent do conventional modality interventions introduce distributional artifacts that affect multimodal sentiment predictions?

- RQ2. Can a distribution-preserving counterfactual intervention change the intended modality-level sentiment attribute while preserving unrelated information?

- RQ3. Does distribution-preserving intervention produce more stable and semantically consistent modality attribution than conventional intervention methods?

- RQ4. Does the resulting counterfactual modality contribution better correspond to observed model sensitivity under controlled modality perturbations?

# 3. Hypotheses

- H1: Conventional zero/mean/noise interventions introduce greater distributional deviation than the proposed intervention.

- H2: The proposed intervention changes the target modality sentiment attribute while producing smaller unintended changes in non-target modality semantics.

- H3: Proposed counterfactual contribution is more stable across intervention variants and random seeds.

- H4: Proposed counterfactual contribution has a stronger relationship with controlled modality corruption sensitivity.

# 4. Dataset Strategy

Primary dataset: CH-SIMS. It is preferred because it provides multimodal sentiment together with independent unimodal annotations for text, audio and vision. These annotations are semantic supervision, not causal ground truth.

External validation: CMU-MOSEI. Freeze the method after CH-SIMS and reproduce the protocol on MOSEI without test-set-driven redesign.

| **Dataset** | **Role** | **Purpose** |
|----|----|----|
| CH-SIMS | Primary | Develop and validate intervention and semantic/distributional properties. |
| CMU-MOSEI | External validation | Test generalization to a larger multimodal sentiment dataset. |
| CMU-MOSI | Optional | Additional robustness validation if resources permit. |

# 5. Mathematical Formulation

For X=(T,A,V), let f be the frozen multimodal predictor. For target modality m, construct a counterfactual replacement X′m.

Original: ŷ=f(T,A,V)

Counterfactual: ŷCF,m=f(X with modality m replaced by X′m)

Counterfactual Modality Contribution: CMC_m = L(y,ŷCF,m) − L(y,ŷ)

Positive CMC means the intervention increases prediction error. Use the term counterfactual contribution estimate; do not claim proven causal effect.

A valid intervention should satisfy: (1) distribution preservation, (2) semantic minimality, and (3) low cross-modal leakage.

# 6. Overall Experimental Pipeline

1.  Dataset audit

2.  Fixed T/A/V features

3.  Unimodal baselines

4.  Simple concatenation baseline

5.  Zero/mean/noise intervention analysis

6.  Distribution-preserving candidate generation

7.  Distribution-preservation validation

8.  Semantic minimality validation

9.  Cross-modal leakage analysis

10. Counterfactual contribution

11. Attribution stability

12. Learned weight vs contribution

13. Controlled modality corruption

14. Behavioral validation

15. External MOSEI validation

16. Statistical analysis

## Experiment 1 — Dataset Audit

Student implementation prompt:

| Create a new standalone project. Do not use any previous RAMWN/TG-RAMWN code or results. Download and inspect CH-SIMS. Verify official train/validation/test splits, aligned T/A/V data, multimodal and modality-specific labels, missing values, duplicates, label ranges, and available metadata. Do not modify the official test set. |
|----|

| **Property**                   | **Result** |
|--------------------------------|------------|
| Total samples                  |            |
| Train                          |            |
| Validation                     |            |
| Test                           |            |
| Text missing                   |            |
| Audio missing                  |            |
| Visual missing                 |            |
| Duplicates                     |            |
| Multimodal label range         |            |
| Text/Audio/Visual label ranges |            |

## Experiment 2 — Fixed Feature Pipeline

Student implementation prompt:

| Create a fixed, reproducible text/audio/visual feature pipeline. Save feature version, dimensions and preprocessing. Verify alignment and missing values. Do not perform counterfactual intervention at this stage. |
|----|

| **Modality** | **Dimension** | **Samples** | **Missing** | **Mean norm** | **Std norm** |
|--------------|---------------|-------------|-------------|---------------|--------------|
| Text         |               |             |             |               |              |
| Audio        |               |             |             |               |              |
| Visual       |               |             |             |               |              |

## Experiment 3 — Unimodal Baselines

Student implementation prompt:

| Train text-only, audio-only and visual-only sentiment regression models using fixed splits/features. Tune only on validation data. Use at least five seeds and report mean and standard deviation. |
|----|

| **Model** | **MAE ↓** | **Pearson ↑** | **CI** | **Seed Std** |
|-----------|-----------|---------------|--------|--------------|
| Text      |           |               |        |              |
| Audio     |           |               |        |              |
| Visual    |           |               |        |              |

## Experiment 4 — Multimodal Concatenation

Student implementation prompt:

| Train a simple T+A+V concatenation model. Do not add attention, reliability, uncertainty, gates, graphs or auxiliary losses. Tune only on validation data and report five-seed test performance. |
|----|

| **Model** | **MAE ↓** | **Pearson ↑** | **Acc-2** | **F1** |
|-----------|-----------|---------------|-----------|--------|
| Text      |           |               |           |        |
| Audio     |           |               |           |        |
| Visual    |           |               |           |        |
| T+A+V     |           |               |           |        |

## Experiment 5 — Conventional Intervention

Student implementation prompt:

| For every test sample, intervene independently on text, audio and visual modalities using zero replacement, mean replacement and controlled Gaussian noise. Do not retrain the model. Measure distribution shift and prediction shift. Do not yet interpret prediction change as causal contribution. |
|----|

| **Intervention** | **Modality** | **Distribution Shift** | **Prediction Shift** | **MAE Change** |
|----|----|----|----|----|
| Zero | Text |  |  |  |
| Zero | Audio |  |  |  |
| Zero | Visual |  |  |  |
| Mean | Text |  |  |  |
| Mean | Audio |  |  |  |
| Mean | Visual |  |  |  |
| Noise | Text |  |  |  |
| Noise | Audio |  |  |  |
| Noise | Visual |  |  |  |

## Experiment 6 — Distribution-Preserving Candidate Generation

Student implementation prompt:

| Develop a candidate-selection algorithm using naturally occurring training-set replacements. For each target modality, identify candidates with a changed target sentiment attribute while minimizing representation distance and preserving non-target/contextual characteristics as far as measurable. Never use validation/test candidates for training-time construction. |
|----|

| **Target** | **Original ID** | **Candidate ID** | **Original label** | **CF label** | **Distance** | **Matching score** |
|----|----|----|----|----|----|----|
| Text |  |  |  |  |  |  |
| Audio |  |  |  |  |  |  |
| Visual |  |  |  |  |  |  |

## Experiment 7 — Distribution Preservation

Student implementation prompt:

| Compare zero, mean, noise and proposed interventions using a primary distribution metric such as MMD and one secondary distance metric. Report bootstrap 95% confidence intervals. |
|----|

| **Intervention** | **Text MMD ↓** | **Audio MMD ↓** | **Visual MMD ↓** | **Overall MMD ↓** |
|----|----|----|----|----|
| Zero |  |  |  |  |
| Mean |  |  |  |  |
| Noise |  |  |  |  |
| Proposed |  |  |  |  |

## Experiment 8 — Semantic Minimality

Student implementation prompt:

| Using CH-SIMS modality-specific annotations, measure target modality semantic change and unintended non-target semantic drift for every intervention. |
|----|

| **Intervention** | **Target change ↑** | **Text drift ↓** | **Audio drift ↓** | **Visual drift ↓** |
|----|----|----|----|----|
| Text CF |  |  |  |  |
| Audio CF |  |  |  |  |
| Visual CF |  |  |  |  |

## Experiment 9 — Cross-Modal Leakage

Student implementation prompt:

| Use frozen unimodal probes trained only on training data to test whether an intervention on one modality unintentionally changes non-target modality attributes. Report leakage separately. |
|----|

| **Intervention** | **Target change** | **Text leakage ↓** | **Audio leakage ↓** | **Visual leakage ↓** |
|----|----|----|----|----|
| Text CF |  |  |  |  |
| Audio CF |  |  |  |  |
| Visual CF |  |  |  |  |

## Experiment 10 — Counterfactual Contribution

Student implementation prompt:

| Using the frozen multimodal model, compute CMC for each modality under each intervention. Report raw and normalized contributions. Do not call them proven causal effects. |
|----|

| **Intervention** | **Text CMC** | **Audio CMC** | **Visual CMC** |
|------------------|--------------|---------------|----------------|
| Zero             |              |               |                |
| Mean             |              |               |                |
| Noise            |              |               |                |
| Proposed         |              |               |                |

## Experiment 11 — Attribution Stability

Student implementation prompt:

| Compare attribution estimates across intervention methods and seeds using Spearman correlation, Kendall tau and pairwise ranking agreement. |
|----|

| **Intervention** | **Spearman ↑** | **Kendall ↑** | **Ranking agreement ↑** |
|------------------|----------------|---------------|-------------------------|
| Zero             |                |               |                         |
| Mean             |                |               |                         |
| Noise            |                |               |                         |
| Proposed         |                |               |                         |

## Experiment 12 — Learned Weight vs Contribution

Student implementation prompt:

| Train one simple modality-gated model and one attention-based model. Extract modality importance for every test sample. Compare learned importance with CMC using Spearman, Kendall, pairwise agreement and Weight–Contribution Gap (WCG=mean\|w_m−C_m\|). |
|----|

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

## Experiment 13 — Controlled Modality Corruption

Student implementation prompt:

| Apply independent mild, medium and severe corruption to each modality. Measure prediction degradation and correlate corruption sensitivity with CMC from each intervention method. Do not tune corruption severity on the test set. |
|----|

| **Attribution method** | **Severity** | **CMC–Sensitivity Spearman ↑** |
|------------------------|--------------|--------------------------------|
| Zero                   | Mild         |                                |
| Zero                   | Medium       |                                |
| Zero                   | Severe       |                                |
| Proposed               | Mild         |                                |
| Proposed               | Medium       |                                |
| Proposed               | Severe       |                                |

## Experiment 14 — Integrated Intervention Quality

Student implementation prompt:

| Report distribution shift, target semantic change, non-target drift, leakage and attribution stability together. Do not invent an arbitrary weighted composite score. |
|----|

| **Intervention** | **Distribution shift ↓** | **Target change ↑** | **Non-target drift ↓** | **Leakage ↓** | **Stability ↑** |
|----|----|----|----|----|----|
| Zero |  |  |  |  |  |
| Mean |  |  |  |  |  |
| Noise |  |  |  |  |  |
| Proposed |  |  |  |  |  |

## Experiment 15 — External MOSEI Validation

Student implementation prompt:

| Freeze the finalized CH-SIMS method. Reproduce the core evaluation on CMU-MOSEI without changing the method after observing test results. Report distribution/attribution/robustness results using the same metrics and table structures. |
|----|

| **Method** | **CH-SIMS WCG** | **CH-SIMS CMC–Corruption ρ** | **MOSEI WCG** | **MOSEI CMC–Corruption ρ** |
|----|----|----|----|----|
| Zero |  |  |  |  |
| Mean |  |  |  |  |
| Noise |  |  |  |  |
| Proposed |  |  |  |  |

# 7. Statistical Analysis Plan

- Use at least 1,000 bootstrap resamples for 95% confidence intervals.

- Use paired comparisons because the same test instances are evaluated under multiple interventions.

- Report effect sizes where appropriate, not only p-values.

- Report Spearman and Kendall correlations for ranking relationships.

- Report final model performance as mean ± standard deviation over at least five seeds.

- Never choose intervention thresholds or corruption strengths using test performance.

# 8. Main Paper Tables

| **Table** | **Purpose** | **Core content** |
|----|----|----|
| 1 | Dataset statistics | Dataset, split sizes, labels, modalities |
| 2 | Baseline performance | Unimodal and multimodal performance |
| 3 | Conventional intervention artifacts | Distribution and prediction shifts |
| 4 | Distribution preservation | MMD and secondary distance |
| 5 | Semantic minimality | Target change and non-target drift |
| 6 | Cross-modal leakage | Leakage by target/intervened modality |
| 7 | Counterfactual contribution | CMC by intervention and modality |
| 8 | Attribution stability | Spearman, Kendall, ranking agreement |
| 9 | Behavioral validation | CMC–corruption correlation and CI |
| 10 | External validation | CH-SIMS vs MOSEI |

# 9. Key Figures

- Overall framework diagram.

- Original versus intervened modality distribution.

- Distribution-shift comparison.

- Target semantic change versus non-target drift.

- Counterfactual contribution distributions.

- Learned modality weight versus counterfactual contribution.

- Weight–Contribution Gap distribution.

- Counterfactual contribution versus corruption sensitivity.

- Representative valid versus invalid counterfactual examples.

# 10. Decision Gates

| **Gate** | **Question** | **Action if not satisfied** |
|----|----|----|
| 1 | Does the proposed intervention reduce distribution shift? | Redesign intervention. |
| 2 | Does it change the target attribute with limited non-target drift? | Redesign semantic constraints. |
| 3 | Is cross-modal leakage acceptably small? | Improve candidate matching. |
| 4 | Is attribution stable? | Investigate intervention variance. |
| 5 | Does CMC relate to corruption sensitivity? | Reconsider contribution validity. |
| 6 | Does the phenomenon reproduce on MOSEI? | Narrow generalization claims. |

# 11. What Not to Add

- RAMWN/TG-RAMWN components

- Reliability/uncertainty/trust gates

- GNN/hypergraph modules solely for novelty

- Multiple auxiliary ranking/consistency losses

- Multiple new fusion architectures

- Several generative models simply to increase complexity

- Test-set-driven changes

# 12. Expected Scientific Contribution

The intended contribution is not another dynamic modality-weighting architecture. It is a distribution-preserving counterfactual intervention and rigorous validation protocol that tests whether modality attribution reflects semantic dependence rather than artifacts caused by unnatural intervention. The study evaluates distribution preservation, semantic minimality, cross-modal leakage, attribution stability and behavioral sensitivity.

The core conceptual relationship is:

Valid Counterfactual = Distribution Preservation + Semantic Minimality + Low Leakage

Valid Counterfactual → More Reliable Modality Attribution

# 13. Interpretation Rule

Do not assume the proposed intervention will outperform conventional interventions. The study is hypothesis-driven. If it does not reduce distribution shift, preserve semantic minimality, reduce leakage or improve behavioral validity, revise the intervention or narrow the research claim. Negative results must be retained and reported.

# 14. Source Basis

The research-gap framing and formal problem statements are based on the uploaded literature-survey document, which identifies distribution-preserving counterfactual intervention as Problem Statement 1 and describes its three requirements: manifold/distribution preservation, local semantic minimality and no spurious cross-modal leakage.

Dataset-specific background should be cited in the final paper from the official CH-SIMS and CMU-MOSEI publications. CH-SIMS modality-specific annotations must be treated as semantic supervision, not causal ground truth.
