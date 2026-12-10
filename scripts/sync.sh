#!/usr/bin/env bash
set -euo pipefail

# Sync repo topics from topics.json to GitHub.
# Usage:
#   ./scripts/sync.sh              # dry-run (shows what would change)
#   ./scripts/sync.sh --apply      # apply changes
#   ./scripts/sync.sh --apply --repo my-repo   # apply one repo only
#
# Requires: gh (authenticated), python3

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$DIR/.." && pwd)"
FILE="$ROOT/topics.json"
APPLY=0
ONLY=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --apply) APPLY=1; shift ;;
    --repo) ONLY="$2"; shift 2 ;;
    --file) FILE="$2"; shift 2 ;;
    -h|--help) sed -n '2,10p' "$0"; exit 0 ;;
    *) echo "unknown arg: $1" >&2; exit 1 ;;
  esac
done

if [[ ! -f "$FILE" ]]; then
  echo "file not found: $FILE" >&2
  exit 1
fi

PLAN_PY="$DIR/sync_plan.py"
OWNER=$(python3 "$PLAN_PY" owner --topics "$FILE")
TMP_CURRENT=$(mktemp)
TMP_PLAN=$(mktemp)
trap 'rm -f "$TMP_CURRENT" "$TMP_PLAN"' EXIT

# Fetch current topics from GitHub (gh calls happen here in shell).
while IFS= read -r repo; do
  [ -n "$repo" ] || continue
  names=$(gh api "repos/$OWNER/$repo/topics" -q '.names | join(",")' 2>/dev/null || echo "__ERROR__")
  python3 "$PLAN_PY" record-current --file "$TMP_CURRENT" --repo "$repo" --names "$names"
done < <(python3 "$PLAN_PY" list-repos --topics "$FILE" ${ONLY:+--repo "$ONLY"})

# Calculate and show plan.
python3 "$PLAN_PY" plan --topics "$FILE" --current "$TMP_CURRENT" ${ONLY:+--repo "$ONLY"} > "$TMP_PLAN"
python3 "$PLAN_PY" render --plan "$TMP_PLAN"

if [[ "$APPLY" != "1" ]]; then
  exit 0
fi

# Apply changes (gh calls happen here in shell).
failed=0
while IFS=$'\t' read -r repo topics; do
  [ -n "$repo" ] || continue
  if [[ -z "$topics" ]]; then
    if output=$(gh api -X PUT "repos/$OWNER/$repo/topics" -H "Accept: application/vnd.github+json" --input - <<< '{"names":[]}' 2>&1); then
      echo "$repo: applied"
    else
      echo "$repo: FAILED: $output" >&2
      failed=1
    fi
  else
    cmd=(gh api -X PUT "repos/$OWNER/$repo/topics" -H "Accept: application/vnd.github+json")
    IFS=',' read -r -a arr <<< "$topics"
    for t in "${arr[@]}"; do
      cmd+=(-f "names[]=$t")
    done
    if output=$("${cmd[@]}" 2>&1); then
      echo "$repo: applied"
    else
      echo "$repo: FAILED: $output" >&2
      failed=1
    fi
  fi
done < <(python3 "$PLAN_PY" apply-list --plan "$TMP_PLAN")

if [[ "$failed" -ne 0 ]]; then
  exit 1
fi
