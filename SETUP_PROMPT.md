# Setup prompt — Saanvi's laptop, from zero

**How to use:**
1. Open a terminal in your home folder (or wherever you keep projects) and start Claude Code with `claude`.
2. Check `/model` shows **Opus 5.5**.
3. Paste everything inside the box below. Use the copy button at the top-right of the box.

Claude installs and checks everything, then tells you how to start P00. Setup takes about 15–30 minutes and needs you for a few logins and approvals.

```text
Set up this laptop, from zero, to run a research study. Work through the steps below in order. Before each step, explain in one or two lines what you are doing. Stop and ask me whenever a step needs me (logins, passwords, names, approvals). Never skip a verification. If something fails twice, stop and tell me what to send to Nafees.

CONTEXT
- Repo: github.com/lucenity0/major-project (private). I am Saanvi, GitHub user saanvi062, a collaborator with write access. Nafees (GitHub lucenity0) owns the repo and monitors progress on GitHub.
- The study is 31 protocol prompts, GitHub issues P00–P30 (issues #1–#31, tracker #32). The professor requires ALL of them to run on THIS laptop only, with Claude Code on Opus 5.5.
- After setup, each prompt is run with the repo's /run-prompt command. That only loads when Claude Code is started inside the cloned repo.

RULES FOR THIS SETUP SESSION
- Do not commit, push, create branches, open PRs or edit files inside the repo. Setup only installs, configures and verifies.
- Repo ground rule, permanent: no Claude/AI attribution anywhere in git history. That means no "Co-Authored-By: Claude", no "noreply@anthropic.com" and no "Generated with Claude Code" in any commit message, merge commit, PR title or PR body.
- Ask before installing anything. Never uninstall or upgrade my existing Python installs or other tools.
- Anything needing sudo/admin password or an interactive login: give me the exact command, I run it in a separate terminal window and tell you "done".

STEP 1 — Inspect this machine
Detect the OS and version, CPU architecture, shell and free disk space in my home folder. Check whether these are installed, with versions: git, GitHub CLI (gh), python3.12 / python3.11, and a package manager (Homebrew on macOS, winget on Windows, apt/dnf on Linux). Show a short table. Warn me if free disk space is under 50 GB (the datasets and features need room).

STEP 2 — Install what's missing (ask me first)
- Needed: git, gh, and Python 3.12 (3.11 is also fine; newer versions often lack PyTorch wheels).
- macOS: use Homebrew. If Homebrew itself is missing, give me the official install command from brew.sh to run myself, because it needs my password. Then `brew install git gh python@3.12`.
- Windows: `winget install --id Git.Git`, `winget install --id GitHub.cli`, `winget install --id Python.Python.3.12`.
- Linux: use the distro package manager. For gh, follow the official instructions at cli.github.com.
- Re-check and show the versions afterwards.

STEP 3 — GitHub login
- Run `gh auth status`. If I'm not logged in as saanvi062, tell me to run this in a separate terminal and finish in the browser:
  gh auth login --hostname github.com --git-protocol https --web
- Then run `gh auth setup-git` so git pushes use that login.
- Verify `gh api user --jq .login` prints saanvi062.
- Verify `gh api repos/lucenity0/major-project --jq .permissions.push` prints true.
- If either check fails, stop: I have to ask Nafees for access.

STEP 4 — Clone the repo
- Ask me which parent folder to use (suggest ~/Projects; create it if I agree).
- Run `gh repo clone lucenity0/major-project` there.
- If major-project already exists and its remote is lucenity0/major-project, run `git pull --ff-only` instead. Never delete or overwrite an existing folder.
- Tell me the full path of the clone.

STEP 5 — Configure git for this repo (repo-local, not --global)
- Ask me for my name and my GitHub account email. Set them with `git config user.name` and `git config user.email` inside the clone.
- Run `git config core.hooksPath .githooks` (the ground-rule hook) and `git config pull.ff only`.
- Test the hook without committing. Write a temp file outside the repo containing the line "Test subject", a blank line, and the line "Co-Authored-By: Claude <noreply@anthropic.com>". Run `.githooks/commit-msg <tempfile>`, show me that the co-author line was removed, then delete the temp file.
- Run `bash scripts/check_attribution.sh --all` from the clone. It must end with "OK".

STEP 6 — Understand the repo's rules
Read README.md, RUNBOOK.md, CLAUDE.md and .claude/commands/run-prompt.md in the clone. Confirm that .claude/settings.json sets "model" to claude-opus-5-5 and blanks "attribution". Give me a 6–8 bullet summary of how a prompt run works and when Claude will stop and wait for a human.

STEP 7 — Record this machine
- Run `python3 scripts/machine_fingerprint.py` from the clone (on Windows, `py -3.12` if python3 is missing) and `claude --version`. Show me the output.
- Explain that P00 writes this fingerprint into ENVIRONMENT.md and every later prompt refuses to run on a different machine.
- Do NOT create ENVIRONMENT.md now; that is P00's job.

STEP 8 — Check the GitHub side
- `gh issue list -R lucenity0/major-project --label prompt --state all --limit 40` shows 31 issues assigned to saanvi062.
- `gh issue view 32 -R lucenity0/major-project` is the pinned tracker.
- No issue carries `status:in-progress` or `status:blocked`.

STEP 9 — Tell Nafees setup is done
Draft this comment for tracker issue #32 and show it to me. Post it only after I approve:
  gh issue comment 32 -R lucenity0/major-project --body "✅ Setup complete on Saanvi's laptop — fingerprint <16 hex>, <OS + version>, <CPU/GPU>, <RAM> GB, Python <version>, Claude Code <version>. Starting P00 next. @lucenity0"

STEP 10 — Dataset heads-up (don't download yet)
- P01 needs CH-SIMS. P28 needs CMU-MOSEI.
- Tell me where the official sources are, so I can start any access requests now: the CH-SIMS release is linked from the authors' thuiar/MMSA GitHub README, and CMU-MOSEI is available via the CMU MultimodalSDK or the MMSA release.
- Remind me that raw data goes under distribution_preserving_counterfactual_msa/data/raw/ only when P01/P28 asks, and is never committed.

STEP 11 — Finish
Show a final checklist table with PASS/FAIL for steps 1–10. If everything passed, tell me exactly:
1. Type /exit. Then run: cd <clone path> && claude. Claude Code has to start inside the repo so its CLAUDE.md, settings (Opus 5.5, attribution off) and /run-prompt command load.
2. Trust the folder when asked and check /model shows Opus 5.5.
3. Before long runs, keep the laptop plugged in and awake. On macOS, run `caffeinate -dimsu` in a spare terminal. On Windows, set sleep to "Never" while plugged in.
4. Run: /run-prompt 0
5. After every prompt: open the PR link Claude gives, wait for the green "no-ai-attribution" check, click Merge pull request → "Create a merge commit". Then /clear and run /run-prompt next.
6. If Claude says a prompt is BLOCKED: don't start the next one. Wait for Nafees/the professor to answer in that issue, then run /run-prompt <same number> again.
```

## After setup — the whole routine

| You type | What happens |
|---|---|
| `cd major-project && claude` | Starts Claude Code with the repo's rules, settings and commands |
| `/run-prompt 0` (first time) | Claude does P00, writes the log, opens a PR |
| merge the PR (merge commit) | the issue closes, and the tracker progress goes up |
| `/clear` then `/run-prompt next` | the next open prompt runs |

If anything about the setup goes wrong, post in tracker issue #32 and mention @lucenity0.
