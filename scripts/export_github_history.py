#!/usr/bin/env python3
"""Export the repository's GitHub discussion (every issue and pull request, with all comments and reviews) to files.

The repository is private and the supervisor does not use GitHub, but the reasoning behind every decision lives in
those threads. This writes one Markdown file per thread (for an AI assistant or a text editor) and one Word file per
thread (for the supervisor), plus an index. Read-only on GitHub; needs the GitHub CLI (`gh`), logged in.

Usage (from the repo root):
    python3 scripts/export_github_history.py --out <folder> [--redact NAME ...]

--redact replaces each given name (case-insensitive) with "[evaluator]" in every exported thread. Names are passed on
the command line only, so they are never written into the repository.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import subprocess
from pathlib import Path

_spec = importlib.util.spec_from_file_location("export_supervisor", Path(__file__).resolve().parent / "export_supervisor.py")
_docx = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_docx)
markdown_to_body, write_docx = _docx.markdown_to_body, _docx.write_docx


def gh(*args: str) -> list[dict]:
    out = subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout
    return json.loads(out)


def thread_md(kind: str, item: dict) -> str:
    labels = ", ".join(l["name"] for l in item.get("labels", []))
    head = [f"# {kind} #{item['number']}: {item['title']}", "",
            f"State: {item['state']} · Opened {item['createdAt'][:10]} by {item['author']['login']}"
            + (f" · Labels: {labels}" if labels else "")
            + (f" · Branch: {item['headRefName']}" if item.get("headRefName") else ""), "",
            "## Description", "", (item.get("body") or "(empty)").strip(), ""]
    posts = [(c["createdAt"], c["author"]["login"], "Comment", c.get("body") or "") for c in item.get("comments", [])]
    posts += [(r.get("submittedAt") or "", r["author"]["login"], f"Review ({r.get('state', '').lower()})", r.get("body") or "")
              for r in item.get("reviews", []) if (r.get("body") or "").strip()]
    for when, who, what, body in sorted(posts):
        head += [f"## {what} by {who}, {when[:16].replace('T', ' ')} UTC", "", body.strip(), ""]
    return "\n".join(head)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--redact", action="append", default=[], help="a name to replace with [evaluator]; repeatable")
    args = ap.parse_args()
    redact = [re.compile(re.escape(n), re.IGNORECASE) for n in args.redact if n.strip()]
    issues = gh("issue", "list", "--state", "all", "--limit", "500",
                "--json", "number,title,state,labels,body,comments,createdAt,author")
    prs = gh("pr", "list", "--state", "all", "--limit", "500",
             "--json", "number,title,state,labels,body,comments,reviews,createdAt,author,headRefName")
    index = ["# GitHub discussion history", "",
             "Every issue and pull request of the study repository, with all comments. Issues P00–P30 are #1–#31 and "
             "the tracker is #32. Key decision threads: #3 (alignment), #16 (P15 and the supervisor decisions), "
             "#26 (G5) and #29 (G6).", "", "| Type | # | Title | State |", "|---|---|---|---|"]
    for kind, items in (("Issue", issues), ("Pull request", prs)):
        sub = "Issues" if kind == "Issue" else "Pull_requests"
        for it in sorted(items, key=lambda x: x["number"]):
            name = f"{it['number']:03d}_{re.sub(r'[^A-Za-z0-9]+', '_', it['title']).strip('_')[:70]}"
            md = thread_md(kind, it)
            for r in redact:
                md = r.sub("[evaluator]", md)
            (args.out / "markdown" / sub).mkdir(parents=True, exist_ok=True)
            (args.out / "markdown" / sub / f"{name}.md").write_text(md, encoding="utf-8")
            write_docx(args.out / "word" / sub / f"{name}.docx", markdown_to_body(md), "Exported from the private GitHub repository.")
            title = it["title"]
            for r in redact:
                title = r.sub("[evaluator]", title)
            index.append(f"| {kind} | {it['number']} | {title.replace('|', '/')} | {it['state']} |")
    (args.out / "INDEX.md").write_text("\n".join(index) + "\n", encoding="utf-8")
    write_docx(args.out / "INDEX.docx", markdown_to_body("\n".join(index)), "Exported from the private GitHub repository.")
    print(f"Exported {len(issues)} issues and {len(prs)} pull requests to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
