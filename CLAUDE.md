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
by itself after a gate fails. Redesign is a human (supervisor) decision. The one exception is G2/G3
(decision 3 below).

## Supervisor decisions in force (Phase 2 Review 2, 2026-10-27)

Recorded on #16 by @lucenity0. Where they differ from earlier instructions, these apply.

1. **P15 is closed, not passed.** Both inspection results stay **unsound** and are reported as a negative
   result. P14 is unchanged (the supervisor: the P14 results "are looking great alone"). The evaluator's
   ratings were checked for a reversed yes/no scale, and there is no evidence of one, so nothing was
   reversed. Never reverse, re-score or drop those ratings.
2. **RQ2 is excluded from the main paper** (the supervisor: "drop any research question that relied on
   P15"). Team decision: P17 and P18 still run in their normal order, as part of an **all-RQ version**
   kept in case the supervisor brings RQ2 back. If RQ2 is ever reported, P15 is reported with it.
3. **G2 (P17) and G3 (P18) do not block.** On FAIL or NEEDS-JUDGEMENT there, record the outcome
   exactly as the pre-registered criteria give it and report it as a negative result. The PR is then
   merged as DONE, and the next prompt may start. G1, G4, G5, G6 and every stopping rule still take the
   BLOCKED path.
4. **Two paper versions.** The *main* version covers RQ1, RQ3 and RQ4. The *all-RQ* version adds RQ2.
   P26, P27 and P29 produce both:
   - main outputs in their `results_dir`; all-RQ outputs in `results_dir/all_rq/`
   - Tables 5 and 6 are all-RQ only
   - P26's main table leaves out the target-change, drift and leakage columns
   - P27's main analysis covers H1, H3 and H4; the all-RQ analysis adds H2
   - P29's main selection leaves out the "successful/unsuccessful intervention" and "high/low leakage"
     categories
5. **The supervisor reads the study per research question, in Word, from a pen drive.** For every prompt:
   - the experiment log gets an `## In plain words` section (format below)
   - after the log is written, run `python3 scripts/export_supervisor.py`. It rebuilds the git-ignored
     `paper/supervisor_export/` with one .docx per prompt, in per-RQ folders. Never hand-edit those files.
   - a prompt that completes a research question (P16 → RQ1, P18 → RQ2, P23 → RQ3, P25 → RQ4) also writes
     `paper/rq_summaries/RQn.md`. It contains: the question and hypothesis, the answer in plain words, the
     key evidence table with CIs, the gate outcome(s), and the caveats.
6. **The order is unchanged:** P16 → P30, one prompt per session, on Saanvi's laptop.
7. **G5 FAIL (P25) is recorded, and the RQ4 claim is narrowed.** This is a team decision by @lucenity0 on #26,
   2026-11-04: the supervisor asked for the complete end result. There is no redesign and no v2 intervention (SR3).
   - G5 stays FAIL, and H4 is reported as **not supported**.
   - P26–P30 run on the unchanged P14 intervention.
   - Main-paper claim, in these terms: replacing a modality with a real training sample, instead of zeros, the mean or
     noise, keeps the representation close to the natural distribution (G1) and gives more seed-stable modality
     rankings (G4). However, the targeted counterfactual selection is not distinguishable from a random training
     replacement, and its contribution estimates do not track controlled-corruption sensitivity better than mean
     replacement (G5).
   - Always state the G5 caveat: audio and visual occlusion barely change the error (P24), so the CMC–sensitivity
     relationship rests mostly on text.
   - G6 (P28) and every stopping rule still take the BLOCKED path.
8. **G6 NEEDS-JUDGEMENT (P28) is recorded as is, and the generalization claim is narrowed.** This is a team decision by
   @lucenity0 on #29, 2026-11-09, following the gate's action "Narrow generalization claims". It is not relabelled
   PASS, and there is no re-run, exclusion or redefinition (for example, no re-run without the 119 all-zero visual
   training rows).
   - MOSEI claim, in these terms: on CMU-MOSEI, the primary distribution-shift result (9/9 MMD² comparisons) and
     seed-stability (G4 rule) reproduce. The secondary k-NN check fails for visual against zero masking. The post-hoc,
     descriptive explanation is that 119 all-zero visual training rows in the release make a zero-masked vector
     coincide with real training points. It is a limitation of that measure on this release, not evidence that zero
     masking is natural. Behavioral validity (G5 rule) does not reproduce.
   - Always state that MOSEI has no unimodal labels, so the candidate rule uses the multimodal label (P28 decision 1).
     MOSEI therefore tests a weaker variant of the method.
   - Proposed vs random is a mixed finding: indistinguishable on CH-SIMS, but a small significant advantage on MOSEI
     (stability +0.062, CMC–corruption ρ +0.053). Decision 7's "not distinguishable from a random training
     replacement" applies to CH-SIMS.

## Experiment log format (`paper/experiment_log/PNN.md`)

```markdown
# PNN — <title>
Issue: #<n> · PR: #<n> · Branch: pNN-<slug> · Status: DONE | BLOCKED
Ran: <ISO start> → <ISO end> · Machine fingerprint: <16 hex> · Claude Code <version> · Model: <model id>

## In plain words         (from P15 on: 4–6 sentences for the supervisor, no jargon — what was asked,
                          what was done, what came out, what it means for the research question)
## What was done
## Key results            (the filled result table(s), with CIs / mean ± std)
## Files produced         (paths, with one line each)
## Decisions and thresholds   (each with its justification and the split it was chosen on)
## Ambiguities and deviations from the prompt
## Negative or unexpected results
## Gate / stopping-rule outcome   (if applicable: criterion, evidence, PASS/FAIL/NEEDS-JUDGEMENT)
## Notes for the paper    (methods-section wording, caveats, figure captions)
```
