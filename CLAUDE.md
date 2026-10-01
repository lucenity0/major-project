# CLAUDE.md — Distribution-Preserving Counterfactual MSA study

These rules apply to every Claude Code session in this repo. They come from the professor's
two documents (`docs/problem_statement.md`, `docs/experiment_protocol.md`). Where this file and
those documents seem to disagree, **the documents win**: stop and ask.

## Ground rules (non-negotiable)

1. **No AI attribution in git history.** Commit messages, merge commits, co-author trailers,
   PR titles and PR bodies must never contain Claude/AI attribution. That means no
   `Co-Authored-By: Claude …`, no `noreply@anthropic.com` and no "🤖 Generated with Claude Code".
   Write plain messages like `P05: train text-only baseline (Refs #6)`. This applies to Saanvi's
   commits, merges and PRs, and to anyone else's. It is enforced by `.claude/settings.json`
   (`attribution` blanked), the `.githooks/commit-msg` hook (needs
   `git config core.hooksPath .githooks`), and the `no-ai-attribution` CI check. Never bypass the
   hook (`--no-verify`) and never merge a PR whose check is red.
   (Recording the model and tool *inside* `paper/experiment_log/` and `ENVIRONMENT.md` is fine and
   required. It is methodology, not attribution.)
2. **One machine.** Every prompt P00–P30 runs on Saanvi's laptop (the professor requires this).
   `/run-prompt` checks the fingerprint in `distribution_preserving_counterfactual_msa/ENVIRONMENT.md`
   against `python3 scripts/machine_fingerprint.py --short` and stops on mismatch.
3. **Standalone study.** Do not import, copy, read or reuse anything from RAMWN / TG-RAMWN,
   including code, checkpoints, reliability/uncertainty/trust/quality scores and results. Never touch
   the sibling repo `major-project-phase-2` or older "Adaptive Framework … Modality Reweighting" repos.
4. **One prompt per session, in order.** Run prompts only via `/run-prompt <N>`. Run them
   sequentially (each depends on the previous one being merged), then `/clear` before the next.

## The study in brief

Conventional modality interventions (zero masking, mean replacement, Gaussian noise) can push a
modality's representation outside its natural distribution. A frozen multimodal sentiment model's
prediction change may then reflect that artificial shift instead of the modality's semantic
contribution. The proposed method builds a **distribution-preserving counterfactual**: for target
modality m it substitutes a naturally occurring **training-set** candidate whose target-modality
sentiment attribute differs, while minimizing representation distance, non-target semantic drift
and cross-modal leakage.

Contribution estimate: `CMC_m = L(y, ŷ_CF,m) − L(y, ŷ)` (positive = error increased). The study tests
whether CMC from the proposed intervention is more stable and tracks controlled-corruption
sensitivity better than CMC from zero/mean/noise do. Research chain:
**Distribution Shift → Semantic Minimality → Cross-Modal Leakage → Attribution Stability → Behavioral Validity.**
CH-SIMS is primary (it has T/A/V unimodal labels) and CMU-MOSEI is frozen external validation.
RQ1–4, H1–4, gates and tables are listed in `docs/prompt_map.md`.

## Layout

- `distribution_preserving_counterfactual_msa/` is the research project, created by P00. All
  code, configs, results and figures live here.
  - Outputs of prompt NN go in `results/pNN_<slug>/` and `figures/pNN_<slug>/` (slug from
    `prompts/manifest.json`). Each results folder gets a machine-readable file (JSON/CSV) and a
    short `report.md`.
- `prompts/` holds the issue bodies (verbatim prompts + context), `manifest.json` (metadata) and
  `issues.json` (prompt → issue number). **Do not edit the verbatim prompt blocks.**
- `paper/experiment_log/PNN.md` is one log per prompt (format below), the primary source for writing the paper.
- `paper/tables/` holds the paper Tables 1–10 + supplementary S1–S4. Fill only the rows the current prompt owns.
- `paper/checkpoints/` holds the supervisor-checkpoint summaries.
- `docs/` has the professor's documents (markdown) and `prompt_map.md`. `content/` has the original .docx.

## Stopping rules (protocol) — any violation is a hard stop

- SR1 Do not proceed to the next phase if data alignment is incorrect.
- SR2 Do not proceed if validation/test information leaks into candidate selection or parameter tuning.
- SR3 Do not change the intervention definition after observing test results.
- SR4 Do not claim causal effects unless the required causal assumptions and identification strategy are explicitly established.
- SR5 Do not use CH-SIMS modality-specific annotations as causal ground truth; use them as semantic supervision.
- SR6 Do not add RAMWN/TG-RAMWN components or stack reliability, uncertainty, trust, GNN, or multiple auxiliary mechanisms into the proposed method.
- SR7 Do not optimize the study around higher sentiment accuracy; the central question is whether the intervention gives a more valid modality-level attribution.

## What not to add (problem statement §11)

RAMWN/TG-RAMWN components · reliability/uncertainty/trust gates · GNN/hypergraph modules for novelty ·
multiple auxiliary ranking/consistency losses · multiple new fusion architectures · several generative
models to increase complexity · any test-set-driven change.

## Method hygiene

- **Splits:** official CH-SIMS train/validation/test only. Never modify the test set.
- **Train-only statistics:** means, noise scales, normalization, candidate pools and probe training all
  come from the training split. Model selection and thresholds use validation, never test.
- **Pre-registration:** whenever a prompt says to define something before running (P13 metric
  definitions, P14 candidate spec, P15 inspection criteria, P24 corruption spec, P29 selection rule)
  and for every decision-gate criterion (`analysis/GATE_CRITERIA.md`), commit and push the definition
  **in its own commit before** producing the results it governs. The git timestamp is the evidence.
- **Frozen artifacts:** after P09 the baseline is never retrained. Assert checksums before use.
  After CH-SIMS is finished the method and thresholds are frozen for MOSEI (P28).
- **Statistics (§7):** ≥1,000 bootstrap resamples for 95% CIs. Use paired comparisons whenever the same
  samples are evaluated under two interventions. Report effect sizes, not only p-values. Use
  Spearman + Kendall for rankings. Report final performance as mean ± std over ≥5 seeds. No unplanned
  metrics or hypothesis fishing.
- **Language:** say "counterfactual contribution estimate" or "agreement diagnostic", never
  "causal effect" or "proof". CH-SIMS unimodal labels are "semantic supervision".
- **Negative results are kept** and reported (§13 Interpretation Rule). Never tune a result to make a
  gate pass.
- **Seeds:** set and record every seed. Use the project's seed utility.
- **Ambiguity:** when the data or the prompt is ambiguous, state it in the log and ask. Don't guess silently.

## Data and git hygiene

- Never commit raw datasets (`data/raw`), processed data, large feature arrays or caches. Licences
  forbid redistribution, and size matters too. Commit manifests with SHA-256 hashes instead. Small model
  checkpoints (<50 MB) may be committed. Check `git status` and file sizes before every commit.
- No secrets or tokens in the repo.
- Branch per prompt: `pNN-<slug>` (from the manifest). Commit messages start with `PNN:`.
- PRs target `main`, are titled `[PNN] <title>`, and their body contains `Closes #<issue>`. Merges are
  always **merge commits** (keeps pre-registration commits visible). Claude merges with
  `gh pr merge <n> --merge` only after the `no-ai-attribution` check is green, and never merges a draft/BLOCKED PR.

## Decision gates and hard stops

Gates G1–G6 (P16, P17, P18, P20, P25, P28) and SR1 (P02) are judged only against criteria
pre-registered in `analysis/GATE_CRITERIA.md`. Outcome is PASS, FAIL or NEEDS-JUDGEMENT (no criterion
exists, or the evidence is borderline). On FAIL, NEEDS-JUDGEMENT or any stopping-rule violation, take
the **BLOCKED path** described in `.claude/commands/run-prompt.md`. Claude never redesigns the method
by itself after a gate fails. Redesign is a human (supervisor) decision.

## Experiment log format (`paper/experiment_log/PNN.md`)

```markdown
# PNN — <title>
Issue: #<n> · PR: #<n> · Branch: pNN-<slug> · Status: DONE | BLOCKED
Ran: <ISO start> → <ISO end> · Machine fingerprint: <16 hex> · Claude Code <version> · Model: <model id>

## What was done
## Key results            (the filled result table(s), with CIs / mean ± std)
## Files produced         (paths, with one line each)
## Decisions and thresholds   (each with its justification and the split it was chosen on)
## Ambiguities and deviations from the prompt
## Negative or unexpected results
## Gate / stopping-rule outcome   (if applicable: criterion, evidence, PASS/FAIL/NEEDS-JUDGEMENT)
## Notes for the paper    (methods-section wording, caveats, figure captions)
```
