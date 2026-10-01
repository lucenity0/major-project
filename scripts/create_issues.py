#!/usr/bin/env python3
"""Create the GitHub structure for the 31 protocol prompts (idempotent, stdlib + gh CLI).

Creates labels, one milestone per phase, one issue per prompt (P00–P30, assigned to the
runner), and a pinned tracker issue with every prompt attached as a sub-issue.
Writes prompts/issues.json (prompt key -> issue number). Safe to re-run: existing
labels/milestones/issues (matched by title) are reused, not duplicated.

Usage:
  python3 scripts/create_issues.py --dry-run         # print what would happen, no API calls
  python3 scripts/create_issues.py                   # create missing items
  python3 scripts/create_issues.py --update-bodies   # also re-sync bodies of existing issues from prompts/*.md
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = json.loads((ROOT / "prompts/manifest.json").read_text())
REPO = MANIFEST["repo"]
ASSIGNEE = MANIFEST["assignee"]
MONITOR = MANIFEST["monitor"]
TRACKER_TITLE = "📋 Experiment tracker — P00–P30"

LABELS = {
    "prompt": ("1d76db", "One protocol prompt (P00–P30)"),
    "needs-human": ("fbca04", "Saanvi must act (dataset access, manual inspection)"),
    "decision-gate": ("b60205", "Hard stop if the gate / stopping rule is not satisfied"),
    "critical": ("d93f0b", "Technically most sensitive step"),
    "checkpoint": ("5319e7", "Closes a supervisor checkpoint"),
    "status:in-progress": ("0e8a16", "Claude is running this prompt now"),
    "status:blocked": ("000000", "Hard stop hit; waiting for a human decision"),
    "tracker": ("c5def5", "Experiment tracker"),
}
PHASE_COLORS = ["c2e0c6", "bfdadc", "bfd4f2", "d4c5f9", "f9d0c4", "fef2c0", "e4e669", "f7c6c7", "c5def5"]
for i, color in enumerate(PHASE_COLORS):
    LABELS[f"phase-{i}"] = (color, MANIFEST["phases"][str(i)])


def gh(*args, input_text=None, check=True):
    res = subprocess.run(["gh", *args], capture_output=True, text=True, input=input_text)
    if check and res.returncode != 0:
        sys.exit(f"gh {' '.join(args)} failed:\n{res.stderr}")
    return res.stdout.strip()


def gh_json(*args):
    out = gh(*args)
    return json.loads(out) if out else None


def body_with_numbers(text, numbers):
    """Turn '| Depends on | P13 |' into '| Depends on | P13 · #14 |'."""
    def repl(m):
        keys = re.findall(r"P\d\d", m.group(1))
        return "| Depends on | " + ", ".join(f"{k} · #{numbers[k]}" if k in numbers else k for k in keys) + " |"
    return re.sub(r"^\| Depends on \| ((?:P\d\d(?:, )?)+) \|$", repl, text, flags=re.M)


def milestone_description(phase):
    prompts = [p["key"] for p in MANIFEST["prompts"] if p["phase"] == phase]
    desc = f"Prompts {prompts[0]}–{prompts[-1]}."
    for name, ck in MANIFEST["checkpoints"].items():
        if ck["closing_prompt"] in prompts:
            desc += f" Supervisor checkpoint after {name}: {ck['evidence']}"
        elif name.startswith(f"Phase {phase}–"):
            desc += f" Shares the supervisor checkpoint after {name} (closes with {ck['closing_prompt']})."
    return desc


def tracker_body(numbers):
    L = [
        "Live tracker for the Distribution-Preserving Counterfactual study. **All prompts run on Saanvi's laptop** "
        f"(@{ASSIGNEE}) with Claude Code via `/run-prompt <N>`. @{MONITOR} monitors here.",
        "",
        "Progress is shown by the sub-issues below; each prompt closes when its PR is merged. "
        "Labels: `status:in-progress` = running now, `status:blocked` = hard stop waiting for a decision, "
        "`needs-human` = Saanvi has to act.",
        "",
        "Ground rule: no Claude/AI attribution in any commit, merge or PR (enforced by hook + `no-ai-attribution` check).",
        "",
    ]
    for ph, name in MANIFEST["phases"].items():
        L.append(f"### Phase {ph} — {name}")
        L.append("")
        for p in MANIFEST["prompts"]:
            if str(p["phase"]) == ph:
                flags = "".join([" 🧑" if p["needs_human"] else "", " 🚦" if p["gate"] else "", " 🏁" if p["checkpoint"] else ""])
                L.append(f"- #{numbers.get(p['key'], '?')} {p['title']}{flags}")
        L.append("")
    L += ["### Decision gates", "", "Tick when the gate has been evaluated and reviewed.", ""]
    L.append("- [ ] **SR1** (P02) Is modality alignment correct?")
    for g, info in MANIFEST["gates"].items():
        L.append(f"- [ ] **{g}** ({info['prompt']}) {info['question']} — *if not:* {info['if_not_satisfied']}")
    L += ["", "### Supervisor checkpoints", "", "Claude posts each checkpoint summary as a comment here when the closing prompt finishes.", ""]
    for name, ck in MANIFEST["checkpoints"].items():
        L.append(f"- [ ] **After {name}** (closes with {ck['closing_prompt']}) — {ck['evidence']}")
    L += ["", "🧑 needs Saanvi · 🚦 decision gate · 🏁 closes a supervisor checkpoint", ""]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--update-bodies", action="store_true")
    args = ap.parse_args()

    milestones = sorted({(p["phase"], p["milestone"]) for p in MANIFEST["prompts"]})
    if args.dry_run:
        print(f"repo: {REPO} · assignee: {ASSIGNEE}")
        print(f"labels ({len(LABELS)}): {', '.join(LABELS)}")
        for ph, title in milestones:
            print(f"milestone: {title} — {milestone_description(ph)}")
        for p in MANIFEST["prompts"]:
            print(f"issue: {p['title']:<62} [{', '.join(p['labels'])}] → {p['milestone']}")
        print(f"issue: {TRACKER_TITLE} (pinned, {len(MANIFEST['prompts'])} sub-issues)")
        return

    # labels
    for name, (color, desc) in LABELS.items():
        gh("label", "create", name, "--color", color, "--description", desc, "--force", "-R", REPO)
    print(f"labels: {len(LABELS)} ensured")

    # milestones
    existing_ms = {m["title"] for m in gh_json("api", f"repos/{REPO}/milestones?state=all&per_page=100")}
    for ph, title in milestones:
        if title not in existing_ms:
            gh("api", f"repos/{REPO}/milestones", "-f", f"title={title}", "-f", f"description={milestone_description(ph)}")
            print(f"milestone created: {title}")

    # issues
    existing = {i["title"]: i["number"] for i in gh_json("issue", "list", "-R", REPO, "--state", "all", "--limit", "500", "--json", "number,title")}
    numbers = {}
    for p in MANIFEST["prompts"]:
        body = body_with_numbers((ROOT / p["body_file"]).read_text(), numbers)
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
            f.write(body)
        if p["title"] in existing:
            numbers[p["key"]] = existing[p["title"]]
            if args.update_bodies:
                gh("issue", "edit", str(existing[p["title"]]), "-R", REPO, "--body-file", f.name)
                print(f"updated #{existing[p['title']]} {p['title']}")
            continue
        url = gh("issue", "create", "-R", REPO, "--title", p["title"], "--body-file", f.name,
                 "--label", ",".join(p["labels"]), "--milestone", p["milestone"], "--assignee", ASSIGNEE)
        numbers[p["key"]] = int(url.rstrip("/").rsplit("/", 1)[1])
        print(f"created #{numbers[p['key']]} {p['title']}")

    # tracker
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
        f.write(tracker_body(numbers))
    if TRACKER_TITLE in existing:
        tracker = existing[TRACKER_TITLE]
        gh("issue", "edit", str(tracker), "-R", REPO, "--body-file", f.name)
    else:
        url = gh("issue", "create", "-R", REPO, "--title", TRACKER_TITLE, "--body-file", f.name, "--label", "tracker")
        tracker = int(url.rstrip("/").rsplit("/", 1)[1])
        print(f"created tracker #{tracker}")

    attached = {i["number"] for i in gh_json("api", f"repos/{REPO}/issues/{tracker}/sub_issues?per_page=100")}
    for p in MANIFEST["prompts"]:
        n = numbers[p["key"]]
        if n not in attached:
            issue_id = gh("api", f"repos/{REPO}/issues/{n}", "--jq", ".id")
            gh("api", "-X", "POST", f"repos/{REPO}/issues/{tracker}/sub_issues", "-F", f"sub_issue_id={issue_id}")
    print(f"tracker #{tracker}: {len(MANIFEST['prompts'])} sub-issues attached")
    gh("issue", "pin", str(tracker), "-R", REPO, check=False)

    out = {"tracker": tracker, **numbers}
    (ROOT / "prompts/issues.json").write_text(json.dumps(out, indent=2) + "\n")
    print("wrote prompts/issues.json")


if __name__ == "__main__":
    main()
