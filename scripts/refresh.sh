#!/usr/bin/env bash
set -euo pipefail

# Refresh repo list from GitHub and rebuild index.html.
# Usage: ./scripts/refresh.sh [owner]

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$DIR/.." && pwd)"
OWNER="${1:-hpcsc}"
FILE="$ROOT/topics.json"
TEMPLATE="$ROOT/index.template.html"
OUT="$ROOT/index.html"
TMP=$(mktemp)
trap 'rm -f "$TMP"' EXIT

echo "Fetching repos for $OWNER..."
gh repo list "$OWNER" --limit 500 \
  --json name,description,repositoryTopics,isFork,isPrivate,primaryLanguage,url > "$TMP"

python3 "$DIR/refresh_build.py" \
  --repos-json "$TMP" \
  --topics "$FILE" \
  --template "$TEMPLATE" \
  --output "$OUT" \
  --owner "$OWNER"

echo "Done. Open $OUT (or re-open it)."
