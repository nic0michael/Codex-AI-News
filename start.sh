#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$APP_DIR"

if [ -f app.pid ] && kill -0 "$(cat app.pid)" 2>/dev/null; then
  echo "TheLatestAiNews is already running at http://localhost:8088"
  exit 0
fi

python app.py > app.log 2>&1 &
echo "$!" > app.pid
echo "TheLatestAiNews is running at http://localhost:8088"
