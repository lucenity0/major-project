#!/usr/bin/env bash
# Monitor the experiment from any machine (read-only).
#   scripts/status.sh            # table of all prompts + open PRs + blocked items
#   scripts/status.sh 14         # full view of one prompt's issue with comments
set -euo pipefail
REPO="lucenity0/major-project"
root="$(cd "$(dirname "$0")/.." && pwd)"

if [[ $# -ge 1 ]]; then
  key=$(printf 'P%02d' "$((10#$1))")
  num=$(python3 -c "import json,sys; print(json.load(open('$root/prompts/issues.json'))['$key'])")
  exec gh issue view "$num" -R "$REPO" --comments
fi

echo "== Prompts (lucenity0/major-project) =="
gh issue list -R "$REPO" --label prompt --state all --limit 100 \
  --json number,title,state,labels,updatedAt,comments \
  --jq 'sort_by(.title) | .[] |
    ([.labels[].name] | if index("status:blocked") then "BLOCKED"
       elif index("status:in-progress") then "RUNNING"
       else "" end) as $s |
    (if .state == "CLOSED" then "done" elif $s != "" then $s else "todo" end) as $st |
    "\(.title[0:5])  #\(.number|tostring|.[0:3])  \($st|.[0:8])\t\(.title[6:60])\t\(.comments|length) comments\t\(.updatedAt[0:16])"' \
  | column -t -s $'\t'

done=$(gh issue list -R "$REPO" --label prompt --state closed --limit 100 --json number --jq 'length')
echo
echo "Progress: $done / 31 prompts done"

echo
echo "== Open PRs =="
gh pr list -R "$REPO" --state open --json number,title,isDraft,headRefName,statusCheckRollup \
  --jq '.[] | "#\(.number)  \(if .isDraft then "[draft] " else "" end)\(.title)  (\(.headRefName))  checks: \([.statusCheckRollup[]?.conclusion // "pending"] | unique | join(","))"' \
  || true

echo
echo "== Blocked / needs decision =="
gh issue list -R "$REPO" --label status:blocked --state open --json number,title,url \
  --jq '.[] | "#\(.number)  \(.title)  \(.url)"' || true

echo
echo "== Latest activity on running prompt =="
running=$(gh issue list -R "$REPO" --label status:in-progress --state open --json number --jq '.[0].number // empty')
if [[ -n "$running" ]]; then
  gh issue view "$running" -R "$REPO" --json title,comments \
    --jq '"\(.title)\n" + ((.comments[-3:] // []) | map("— \(.author.login) @ \(.createdAt[0:16]): \(.body | split("\n")[0][0:140])") | join("\n"))'
else
  echo "(nothing running)"
fi
