#采样器的启动脚本
#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [ -f ".venv/bin/activate" ]; then
  source .venv/bin/activate
fi

CONFIG_PATH="${CONFIG_PATH:-config/default.yaml}"

python -m profiler.cli start --config "$CONFIG_PATH" "$@"