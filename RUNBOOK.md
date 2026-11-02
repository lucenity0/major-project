# Runbook — running the prompts (Saanvi)

> **Starting from zero?** Open Claude Code in any folder and paste the prompt from
> [`SETUP_PROMPT.md`](SETUP_PROMPT.md). It installs and checks everything below for you.

All 31 prompts (P00–P30) run **on your laptop only**, one after another, through Claude Code
(Opus 5.5). Each prompt is a GitHub issue assigned to you. Claude reads the issue, does the work on a
branch, documents it and opens a PR. You review and merge. Nafees follows along on GitHub.

## One-time setup

1. **GitHub.** You're already a collaborator on `lucenity0/major-project`. Install the GitHub CLI and log in:
   ```bash
   brew install gh        # or see https://cli.github.com
   gh auth login          # GitHub.com → HTTPS → login with browser
   ```
2. **Clone and enable the ground-rule hook** (strips any Claude co-author trailer from commits):
   ```bash
   git clone https://github.com/lucenity0/major-project.git
   cd major-project
   git config core.hooksPath .githooks
   git config user.name  "<your name>"
   git config user.email "<your GitHub email>"
   ```
3. **Python.** Install Python **3.11 or 3.12** (PyTorch wheels are reliable there), e.g.
   `brew install python@3.12`. Prompt P00 creates the project's virtual environment. You don't need to set one up first.
4. **Claude Code.** Start it in the repo folder with `claude` and trust the folder when asked.
   - `/model` should show **Opus 5.5**. The repo's `.claude/settings.json` pins `claude-opus-5-5`.
   - `/permissions` shows the pre-approved git/gh commands. Anything else will ask you first.
5. **Laptop.** Keep it plugged in. Before long training runs, stop it from sleeping
   (macOS: `caffeinate -dimsu` in a spare terminal). Keep plenty of free disk for the datasets and
   features (tens of GB).

## Per-prompt routine

```
/run-prompt 0        ← Claude does the prompt, opens a PR, tells you the URL
   ↓
review the PR on GitHub, wait for the green "no-ai-attribution" check
   ↓
Merge pull request → "Create a merge commit"   (closes the issue automatically)
   ↓
/clear               ← fresh session for the next prompt
/run-prompt next     ← picks the next open prompt automatically (or give a number)
```

- Always go **in order**. `/run-prompt` refuses to start if the previous prompt's issue is still open.
- Use **"Create a merge commit"**, not squash. Pre-registration commits must stay visible in history.
- If a session crashes or you close the laptop, just run `/run-prompt N` again. It resumes on the existing branch.

## Prompts where you have to act (`needs-human`)

| Prompt | What you do |
|---|---|
| **P01** Audit CH-SIMS | Download CH-SIMS from its official release (the CH-SIMS authors' `thuiar/MMSA` GitHub README links to it; you may need to accept a licence/request form). Get both the processed features and the raw clips if offered. Put them under `distribution_preserving_counterfactual_msa/data/raw/` exactly as Claude tells you, then confirm. |
| **P15** Manual inspection | Claude prepares a sheet of 100 original→counterfactual pairs per modality, with paths to the clips. **You** read, listen and watch, then classify each pair as successful, partial or unsuccessful using the pre-written criteria. Claude must not fill these in for you. |
| **P28** CMU-MOSEI | Download CMU-MOSEI from its official source (CMU MultimodalSDK or the MMSA release), place it as instructed and confirm. |

## When Claude stops with `status:blocked`

This is intended. The protocol has hard stops (alignment errors, leakage, failed decision gates). Claude
opens a **draft** PR, labels the issue `status:blocked`, explains the evidence and mentions @lucenity0.

- **Don't** start the next prompt and **don't** merge the draft PR.
- Wait for the decision in the issue thread from Nafees or the professor. Then `/clear` and
  `/run-prompt N` again, and tell Claude what was decided.

## The supervisor's Word export (pen drive)

The professor reads the study in Word, per research question. After every prompt, Claude runs
`python3 scripts/export_supervisor.py`, which rebuilds `paper/supervisor_export/Supervisor_Export_<date>/`:

- one folder per research question (plus Foundation, Method, Paper and Checkpoints)
- one .docx per finished prompt, with that prompt's figures next to it
- a `00_README.docx`

Copy that folder to the pen drive. Anyone can rebuild it from a fresh `git pull`; it needs nothing beyond Python 3.
Don't edit the Word files by hand. Fix the log in git and re-export.

## Never

- Never run any prompt on a different computer. `/run-prompt` checks the machine fingerprint recorded in P00.
- Never commit with `--no-verify`, and never merge a PR whose `no-ai-attribution` check is red.
- Never add Claude as co-author or keep "Generated with Claude Code" lines in commits or PRs.
- Never let Claude use anything from the old RAMWN / TG-RAMWN projects.
- Never change a threshold or method after looking at test results.

## What Nafees sees

The pinned **Experiment tracker** issue gives progress across all 31 prompts and posts checkpoint summaries.
Each issue gets a "▶ Started" comment, a results comment and its PR. A `status:blocked` label
plus an @mention appears when a decision is needed.
