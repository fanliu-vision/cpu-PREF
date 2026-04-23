from __future__ import annotations

import os
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml


PROJECT_ROOT = Path(__file__).resolve().parent.parent


DEFAULT_CONFIG = {
    "mode": "pid",
    "target_pid": None,
    "sample_seconds": 15,
    "frequency": 49,
    "event": "cpu-clock",
    "perf_path": "perf",
    "output_dir": "./data",
    "flamegraph_dir": "./third_party/FlameGraph",
    "retention_segments": 50,
}


def ensure_dir(path: str | Path) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def resolve_project_path(path_str: str) -> Path:
    p = Path(path_str)
    if p.is_absolute():
        return p
    return (PROJECT_ROOT / p).resolve()


def load_config(config_path: str | Path) -> dict[str, Any]:
    config_path = Path(config_path)
    with config_path.open("r", encoding="utf-8") as f:
        user_cfg = yaml.safe_load(f) or {}

    cfg = {**DEFAULT_CONFIG, **user_cfg}
    cfg["output_dir"] = str(resolve_project_path(cfg["output_dir"]))
    cfg["flamegraph_dir"] = str(resolve_project_path(cfg["flamegraph_dir"]))

    output_dir = Path(cfg["output_dir"])
    ensure_dir(output_dir)
    ensure_dir(output_dir / "raw")
    ensure_dir(output_dir / "folded")
    ensure_dir(output_dir / "flamegraphs")

    return cfg


def run_cmd(cmd: list[str], check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd,
        check=check,
        text=True,
        capture_output=True,
    )


def parse_time_str(time_str: str) -> datetime:
    return datetime.strptime(time_str, "%Y-%m-%d %H:%M:%S")


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def segment_file_stem(dt: datetime) -> str:
    return dt.strftime("%Y%m%d_%H%M%S")


def pid_file(output_dir: str | Path) -> Path:
    return Path(output_dir) / "collector.pid"


def log_file(output_dir: str | Path) -> Path:
    return Path(output_dir) / "collector.log"


def is_process_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False