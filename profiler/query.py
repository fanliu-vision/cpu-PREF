from __future__ import annotations

from pathlib import Path

from profiler.manifest import find_record_at
from profiler.utils import load_config, parse_time_str


def query_by_time(config_path: str | Path, at_time: str) -> dict:
    cfg = load_config(config_path)
    target_dt = parse_time_str(at_time)

    record = find_record_at(cfg["output_dir"], target_dt)
    if record is None:
        raise RuntimeError(f"未找到覆盖时间点 {at_time} 的采样片段。")

    return record