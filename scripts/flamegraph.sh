#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 1 ]; then
  echo "Usage: bash scripts/flamegraph.sh \"YYYY-MM-DD HH:MM:SS\""
  exit 1
fi

TARGET_TIME="$1"
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [ -f ".venv/bin/activate" ]; then
  source .venv/bin/activate
fi

CONFIG_PATH="${CONFIG_PATH:-config/default.yaml}"

python -m profiler.cli flamegraph --config "$CONFIG_PATH" --at "$TARGET_TIME"