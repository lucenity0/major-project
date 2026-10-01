# Distribution-Preserving Counterfactual Intervention for Faithful Modality Attribution in Multimodal Sentiment Analysis

Standalone experimental study. Conventional modality interventions (zero masking, mean replacement,
Gaussian noise) can push representations off the data distribution, so a prediction change may reflect
artificial shift rather than a modality's semantic contribution. This study builds a
**distribution-preserving counterfactual intervention**: a naturally occurring training-set
replacement that changes the target modality's sentiment attribute while minimizing distribution
shift, non-target semantic drift and cross-modal leakage. It then tests whether the resulting
**Counterfactual Modality Contribution** `CMC_m = L(y, ŷ_CF,m) − L(y, ŷ)` is a more reliable modality
attribution than conventional interventions give.

- **Primary dataset:** CH-SIMS (T/A/V unimodal annotations used as semantic supervision)
- **External validation:** CMU-MOSEI (method frozen after CH-SIMS)
- **Evidence chain:** Distribution Shift → Semantic Minimality → Cross-Modal Leakage → Attribution Stability → Behavioral Validity

Source documents: [problem statement](docs/problem_statement.md) · [experiment protocol](docs/experiment_protocol.md) · originals in [`content/`](content/)

## How this repo runs

The protocol's **31 prompts (P00–P30)** are GitHub issues, one per prompt, grouped into 9 phase
milestones. The professor requires every prompt to run on **one machine**, so all of them run on
Saanvi's laptop with Claude Code (Opus 5.5) via `/run-prompt <N>`.

```mermaid
flowchart LR
  I[Issue PNN<br/>verbatim prompt] --> R["/run-prompt N<br/>(Saanvi's laptop)"]
  R --> B[branch pNN-slug<br/>code + results]
  B --> L["paper/experiment_log/PNN.md<br/>paper/tables rows"]
  L --> P["PR · Closes #issue"]
  P --> C{no-ai-attribution<br/>check}
  C -->|green| M[Saanvi merges<br/>merge commit]
  M --> N[next prompt]
  R -. hard stop / gate fails .-> X["status:blocked<br/>@lucenity0 decides"]
```

- 📋 **Progress:** the pinned *Experiment tracker* issue ([label:tracker](../../issues?q=label%3Atracker)) and the [milestones](../../milestones)
- 🗺️ **What each prompt feeds:** [docs/prompt_map.md](docs/prompt_map.md) (experiment, paper table/figure, RQ/H, gate, checkpoint)
- 🚀 **New machine setup (Saanvi):** paste [SETUP_PROMPT.md](SETUP_PROMPT.md) into Claude Code
- 🏃 **Running prompts:** [RUNBOOK.md](RUNBOOK.md) · rules for Claude: [CLAUDE.md](CLAUDE.md)
- 📝 **Writing the paper:** [paper/](paper/)

### Monitoring (Nafees)

```bash
bash scripts/status.sh        # all prompts: todo / RUNNING / BLOCKED / done, open PRs, latest activity
bash scripts/status.sh 14     # one prompt's issue with all comments
```

Watch the repo on GitHub for notifications. Claude @mentions `lucenity0` on every hard stop and every
supervisor checkpoint.

## Ground rule: no AI attribution in history

No commit message, merge commit, co-author trailer, PR title or PR body may contain Claude/AI attribution
(`Co-Authored-By: Claude`, `noreply@anthropic.com`, "Generated with Claude Code"). Enforcement:

| Layer | What |
|---|---|
| `.claude/settings.json` | `attribution.commit` / `attribution.pr` blanked, so Claude Code doesn't add them |
| `.githooks/commit-msg` | strips matching lines from every commit/merge message (`git config core.hooksPath .githooks`) |
| `no-ai-attribution` CI | fails any PR (commits, title, body) or push to `main` that contains them |
| `CLAUDE.md` | rule #1 for every Claude session |

Patterns live in [`scripts/attribution_patterns.txt`](scripts/attribution_patterns.txt).
Check locally with `bash scripts/check_attribution.sh [--all]`.

## Repository layout

```
CLAUDE.md, RUNBOOK.md          rules for Claude · how Saanvi runs prompts
.claude/                       project settings (model, attribution off, permissions) + /run-prompt, /checkpoint
.githooks/commit-msg           attribution guard
.github/                       CI check, PR template
content/                       professor's original .docx files
docs/                          problem statement + protocol (markdown), prompt map
prompts/                       issue bodies P00–P30 (verbatim prompt + context), manifest.json, issues.json
paper/                         experiment logs, paper tables 1–10 + S1–S4, checkpoint summaries
scripts/                       create_issues.py, status.sh, machine_fingerprint.py, check_attribution.sh
distribution_preserving_counterfactual_msa/   the research project (created by P00)
```

Re-sync issues after editing `prompts/*.md`: `python3 scripts/create_issues.py --update-bodies` (idempotent).
