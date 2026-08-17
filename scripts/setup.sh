#!/usr/bin/env bash
# Replace placeholders with your details before publishing.
# Usage: ./scripts/setup.sh <github-username> "<Your Name>" <your@email>
set -euo pipefail

if [ $# -ne 3 ]; then
  echo "Usage: $0 <github-username> \"<Your Name>\" <your@email>" >&2
  exit 1
fi

USERNAME="$1"; NAME="$2"; EMAIL="$3"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

find "$ROOT" -type f \( -name '*.json' -o -name '*.md' -o -name 'LICENSE' \) \
  -not -path '*/.git/*' -print0 |
while IFS= read -r -d '' f; do
  sed -i.bak \
    -e "s|YOUR_USERNAME|${USERNAME}|g" \
    -e "s|YOUR_NAME|${NAME}|g" \
    -e "s|you@example\.com|${EMAIL}|g" "$f"
  rm -f "$f.bak"
done

echo "Placeholders replaced. Verifying..."
python3 "$ROOT/scripts/validate.py"
