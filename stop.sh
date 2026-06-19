#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$APP_DIR"

if [ ! -f app.pid ]; then
  echo "TheLatestAiNews is not running."
  exit 0
fi

PID="$(cat app.pid)"
if kill -0 "$PID" 2>/dev/null; then
  kill "$PID"
  echo "Stopped TheLatestAiNews."
else
  echo "TheLatestAiNews process was not running."
fi

rm -f app.pid
