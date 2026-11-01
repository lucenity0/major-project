---
description: Run one protocol prompt (P00–P30) end to end — issue → branch → execute → log → PR
argument-hint: <prompt number 0-30 | next>
---

Run protocol prompt **$ARGUMENTS** of the study on this machine. Follow the steps below in order.
`CLAUDE.md` applies throughout, especially the ground rules: **no AI attribution in any commit or PR**,
one machine, standalone study, hard stops.

## 0. Resolve the prompt

1. `git switch main && git pull --ff-only`
2. Work out which prompt to run:
   - If `$ARGUMENTS` is an integer 0–30, use it.
   - If it is empty or `next`, run
     `gh issue list --label prompt --state open --limit 100 --json number,title,labels`.
     Then pick the lowest-numbered open prompt in manifest order. If that issue carries `status:blocked`,
     report the blocking question from its thread and stop. Otherwise say "Next up: PNN — <title>" and continue.
   - Anything else: ask Saanvi which prompt to run and stop.

   Let `KEY` = `P` + two digits (e.g. `5` → `P05`).
3. From `prompts/manifest.json` read the entry for `KEY` (title, slug, branch, depends_on, needs_human,
   gate, checkpoint, paper_tables, results_dir). From `prompts/issues.json` read `ISSUE = issues[KEY]` and
   `TRACKER = issues["tracker"]`.
4. `gh issue view ISSUE --comments`. The issue is the task. Execute the **"Prompt (verbatim …)"** block
   exactly. The Context/Notes/Outputs sections constrain how. Read earlier comments too (this may be a
   resumed or previously blocked run).

## 1. Pre-checks — if any fails, stop and tell Saanvi exactly what to fix

- **Hook:** `git config core.hooksPath` must print `.githooks`. If not, run `git config core.hooksPath .githooks`.
- **Dependencies:** each `depends_on` issue is CLOSED (`gh issue view <n> --json state`) and its work is on main.
- **Not blocked:** the issue does not carry `status:blocked`, unless Saanvi says the blocking question was resolved.
  In that case, read the resolution in the comments and follow it.
- **Same machine** (P01 onward): `python3 scripts/machine_fingerprint.py --short` must equal the fingerprint
  recorded in `distribution_preserving_counterfactual_msa/ENVIRONMENT.md`. On mismatch, stop. The professor
  requires all prompts on one machine.
- **Clean tree:** `git status` shows no unrelated uncommitted changes.

## 2. Announce the start (Nafees monitors this)

```
gh issue edit ISSUE --add-label status:in-progress
gh issue comment ISSUE --body "▶ Started KEY · machine <fingerprint> · <ISO time> · Claude Code <claude --version> · model <your model id>"
```

## 3. Branch

`git switch -c <branch>`, using the branch name from the manifest. If the branch already exists (resumed
run), switch to it, `git pull` it if it is on the remote, and continue from where the log/commits left off.

## 4. Execute the prompt

- Work inside `distribution_preserving_counterfactual_msa/`. Results go in `results_dir` and figures in
  `figures/pNN_<slug>/`. Each results folder gets a machine-readable file and a short `report.md`.
- **P00 only:** also create `distribution_preserving_counterfactual_msa/ENVIRONMENT.md` from
  `python3 scripts/machine_fingerprint.py` plus the Claude Code version and model. Put the 16-hex
  fingerprint on its own line as `Machine fingerprint: <hex>`.
- **needs-human prompts:** prepare everything Claude can do, then tell Saanvi precisely what she must do
  (which files to download and where to put them, or which sheet to fill in) and **wait** for her
  confirmation. Never fabricate human judgements.
- **Pre-registration:** if the prompt or its Notes say to define something before running, or a gate
  criterion is needed, write it, commit it on its own (`KEY: pre-register <what>`) and
  `git push -u origin <branch>` **before** producing the results it governs.
- **Long jobs:** run them in the background, write logs under `logs/`, and save checkpoints so a crash can resume.
- Commit in logical steps with plain messages: `KEY: <what changed> (Refs #ISSUE)`.
  **No trailers. No Co-Authored-By. No "Generated with".**
- Before every commit, check that nothing in `data/raw`, `data/processed` or the large feature/cache arrays is
  staged, and that no staged file exceeds 50 MB.

## 5. Hard-stop check (BLOCKED path)

Hard-stop conditions:
- an alignment error (P02)
- validation/test information reaching candidate selection, thresholds or tuning
- being pushed toward changing the intervention after seeing test results
- any stopping-rule violation
- a decision gate that is FAIL or NEEDS-JUDGEMENT (see CLAUDE.md). **Exception:** G2 (P17) and G3 (P18) are
  recorded, not blocking (CLAUDE.md, "Supervisor decisions in force", decision 3). Write the outcome as the
  criteria give it into the log, the PR and the issue comment, and continue with section 6.
- inspection results (P15) showing the mechanism is unsound (P15 has since been closed by supervisor decision; see #16)

If any of these triggers:

1. Commit and push the evidence produced so far. Write `paper/experiment_log/KEY.md` with `Status: BLOCKED`.
2. `gh pr create --draft --base main --title "[BLOCKED] [KEY] <title>"` with a body that explains the evidence and
   says `Refs #ISSUE` (**not** "Closes").
3. `gh issue edit ISSUE --remove-label status:in-progress --add-label status:blocked`
4. `gh issue comment ISSUE` with the evidence, the decision needed (quote the gate's "if not satisfied"
   action) and `@lucenity0`.
5. Tell Saanvi: **do not start the next prompt.** Wait for a decision in the issue thread. Then end.

## 6. Document

1. Write `paper/experiment_log/KEY.md` using the exact format in `CLAUDE.md` (Status: DONE).
2. Fill the rows this prompt owns in each file under `paper/tables/` listed in `paper_tables`.
3. If the manifest entry has `checkpoint`, write `paper/checkpoints/<phase-name>.md` (e.g. `phase-0-1.md`,
   `phase-2.md`). Use the protocol's required evidence for that checkpoint as headings. Under each, list
   the concrete evidence with links to logs/results/tables, then the gate outcomes so far and open
   concerns. Do not block on it.
4. Apply the "Supervisor decisions in force" in `CLAUDE.md`:
   - the log has its `## In plain words` section
   - P26, P27 and P29 produce both the main and the all-RQ version
   - if this prompt completes a research question (P16, P18, P23, P25), write `paper/rq_summaries/RQn.md`
5. Run `python3 scripts/export_supervisor.py`. It must finish without error. The export is git-ignored, so don't
   commit it.

## 7. Ship

1. `bash scripts/check_attribution.sh`. It must print OK.
2. Commit, then `git push -u origin <branch>`.
3. Write the PR body to a temp file:
   - a 3–6 line summary
   - the key result table
   - files produced
   - decisions and deviations
   - gate outcome (if any)
   - `Closes #ISSUE`

   Then run `gh pr create --base main --title "[KEY] <title>" --body-file <tmp>`.
   No attribution lines in the title or body.
4. `gh issue comment ISSUE --body-file <tmp2>` with the filled result table and the PR link.
5. `gh issue edit ISSUE --remove-label status:in-progress`
6. If this prompt closes a checkpoint, run `gh issue comment TRACKER --body-file paper/checkpoints/<file>.md`,
   prefixed with `🏁 Supervisor checkpoint — after <phase> · @lucenity0`.

## 8. Merge and hand back to Saanvi

1. `gh pr checks <pr> --watch` and wait until **no-ai-attribution** is green. If it's red, remove the attribution,
   push again and re-check. Never bypass it.
2. `gh pr merge <pr> --merge`. Use a merge commit only: no squash, no `--body`, no trailers. This closes the issue.
   Never merge a draft or BLOCKED PR. If the merge command is not permitted on this machine, ask Saanvi to
   click **Merge pull request → "Create a merge commit"** on the PR page instead.
3. `git switch main && git pull --ff-only`
4. Run `python3 scripts/export_supervisor.py` again on the updated main. Then report in a few lines:
   - what was done
   - the headline numbers
   - any caveats
   - the PR URL
   - the export folder it printed (that folder is what goes on the supervisor's pen drive)

   Then tell her `/clear`, then `/run-prompt next`.
