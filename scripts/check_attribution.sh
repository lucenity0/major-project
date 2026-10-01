#!/usr/bin/env bash
# Repo ground rule: no AI-attribution trailers in commits, merges, PR titles or PR bodies.
#
# Usage:
#   scripts/check_attribution.sh                 # commits in BASE_SHA..HEAD_SHA (CI), or origin/main..HEAD locally
#   scripts/check_attribution.sh --all           # every commit reachable from HEAD
# Env (CI): BASE_SHA, HEAD_SHA, PR_TITLE, PR_BODY
set -euo pipefail

root="$(git rev-parse --show-toplevel)"
patterns="$root/scripts/attribution_patterns.txt"
head="${HEAD_SHA:-HEAD}"
fail=0

if [[ "${1:-}" == "--all" ]]; then
  range="$head"
elif [[ -n "${BASE_SHA:-}" && ! "${BASE_SHA}" =~ ^0+$ ]]; then
  range="${BASE_SHA}..${head}"
elif git rev-parse --verify -q origin/main >/dev/null && [[ -z "${CI:-}" ]]; then
  range="origin/main..${head}"
else
  range="$head"
fi

for sha in $(git rev-list "$range"); do
  text="$(git log -1 --format='%an <%ae>%n%cn <%ce>%n%B' "$sha")"
  if hits="$(printf '%s\n' "$text" | grep -iE -f "$patterns")"; then
    echo "::error::commit $(git log -1 --format='%h %s' "$sha") contains AI attribution:"
    printf '    %s\n' "$hits"
    fail=1
  fi
done

for field in PR_TITLE PR_BODY; do
  value="${!field:-}"
  if [[ -n "$value" ]] && hits="$(printf '%s\n' "$value" | grep -iE -f "$patterns")"; then
    echo "::error::${field} contains AI attribution:"
    printf '    %s\n' "$hits"
    fail=1
  fi
done

if [[ $fail -ne 0 ]]; then
  cat <<'MSG'

Ground rule violated: remove the Claude/AI attribution lines above.
  - Make sure the hook is on:   git config core.hooksPath .githooks
  - Rewrite the branch's commits (the hook strips trailers on each):
        git rebase origin/main --exec 'git commit --amend --no-edit'
        git push --force-with-lease
  - PR text: edit the PR title/description on GitHub (the check re-runs on edit)
MSG
  exit 1
fi
echo "no-ai-attribution: OK ($(git rev-list --count "$range") commit(s) checked)"
