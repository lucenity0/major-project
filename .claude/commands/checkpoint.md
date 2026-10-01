---
description: Write and post a supervisor-checkpoint summary (normally run automatically by /run-prompt)
argument-hint: <phase: 0-1 | 2 | 3 | 4 | 5 | 6 | 7 | 8>
---

Produce the supervisor-checkpoint summary for **Phase $ARGUMENTS**. Follow `CLAUDE.md`, including the
rule of no AI attribution in commits.

1. Read `prompts/manifest.json` → `checkpoints` and find the entry whose name matches `$ARGUMENTS`
   (e.g. `0-1` matches `Phase 0–1`). Note its `closing_prompt` and required `evidence`. Read
   `prompts/issues.json` for the tracker issue number.
2. Collect the evidence from `paper/experiment_log/P*.md` for every prompt in the phase(s), plus
   `paper/tables/`, the results folders and the issue threads (`gh issue view <n> --comments`).
3. Write `paper/checkpoints/phase-<$ARGUMENTS>.md`:
   - `# Supervisor checkpoint — after Phase $ARGUMENTS`
   - **Evidence required** (quoted from the protocol). Then, for each item: what exists, where it
     lives (links) and whether it is complete.
   - **Gate outcomes** so far (PASS / FAIL / NEEDS-JUDGEMENT with criterion and number).
   - **Negative or unexpected results**, **open concerns**, and **decisions needed from the supervisor**.
4. Commit it on the current prompt branch (`PNN: checkpoint summary phase <x>`), or on a
   `checkpoint-phase-<x>` branch with its own PR if no prompt branch is active. Push.
5. Post it: `gh issue comment <tracker> --body-file paper/checkpoints/phase-<x>.md` with the first line
   `🏁 Supervisor checkpoint — after Phase $ARGUMENTS · @lucenity0`.
6. This does **not** block the next prompt unless a hard stop was found. If one was, say so clearly
   and follow the BLOCKED path from `/run-prompt`.
