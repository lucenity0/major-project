# Paper material

Everything needed to write the paper accumulates here as prompts complete.

| Folder | Contents | Written by |
|---|---|---|
| `manuscript/` | The paper (v4, .docx) and its five figures, as written by the authors | the authors |
| `experiment_log/PNN.md` | One log per prompt: what was done, key results, decisions and thresholds (with the split they were chosen on), deviations, negative results, gate outcome, notes for the paper, machine/model | `/run-prompt` at the end of each prompt |
| `tables/` | Paper Tables 1–10 (problem statement §8) and supplementary S1–S4, as markdown skeletons whose rows are filled by the owning prompt | owning prompts (see each file's header) |
| `checkpoints/phase-*.md` | Supervisor-checkpoint evidence summaries (protocol), also posted on the tracker issue | `/run-prompt` on P09, P13, P16, P18, P20, P23, P26, P30 |

Figures are produced under `distribution_preserving_counterfactual_msa/figures/pNN_<slug>/`. The figure → prompt
mapping (F1–F9, problem statement §9) is in [`docs/prompt_map.md`](../docs/prompt_map.md).

## Methods-section provenance

- Each prompt's exact wording is the verbatim block in `prompts/PNN_*.md` (identical to the protocol).
- The implementation for prompt NN is the merged PR that closed its issue. Pre-registered definitions
  (candidate spec, gate criteria, corruption spec, selection rules) are separate commits that predate the
  results they govern.
- All prompts ran on one machine. Its fingerprint and environment are in
  `distribution_preserving_counterfactual_msa/ENVIRONMENT.md`, and each log records the same fingerprint.

## Reporting conventions (problem statement §7, §13)

- Performance: mean ± std over ≥5 seeds. Estimates: value [95% bootstrap CI, ≥1,000 resamples].
- Paired comparisons with effect sizes. Spearman and Kendall for rankings.
- "Counterfactual contribution estimate", never "causal effect". CH-SIMS unimodal labels are semantic supervision.
- Negative and inconclusive results are reported, not dropped.
