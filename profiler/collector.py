from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from profiler.manifest import append_record
from profiler.retention import apply_retention
from profiler.utils import (
    PROJECT_ROOT,
    is_process_alive,
    load_config,
    log_file,
    pid_file,
    run_cmd,
    segment_file_stem,
)

_STOP = False


def _handle_stop(signum, frame):
    global _STOP
    _STOP = True


def build_perf_cmd(cfg: dict, out_file: Path, pid_override: int | None = None) -> tuple[list[str], str]:
    perf_path = cfg["perf_path"]
    frequency = str(cfg["frequency"])
    sample_seconds = str(cfg["sample_seconds"])
    mode = cfg["mode"]
    event = cfg.get("event", "cpu-clock")

    cmd = [perf_path, "record", "-e", event, "-F", frequency, "-g", "-o", str(out_file)]

    if mode == "pid":
        target_pid = pid_override or cfg.get("target_pid")
        if not target_pid:
            raise ValueError("mode=pid 时必须提供 target_pid 或通过 --pid 指定。")
        cmd.extend(["-p", str(target_pid)])
        target_desc = f"pid:{target_pid}"
    elif mode == "system":
        cmd.append("-a")
        target_desc = "system"
    else:
        raise ValueError(f"不支持的 mode: {mode}")

    cmd.extend(["--", "sleep", sample_seconds])
    return cmd, target_desc


def collect_once(config_path: str | Path, pid_override: int | None = None) -> dict:
    cfg = load_config(config_path)
    output_dir = Path(cfg["output_dir"])
    start_dt = datetime.now()

    raw_dir = output_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    stem = segment_file_stem(start_dt)
    out_file = raw_dir / f"{stem}.data"

    cmd, target_desc = build_perf_cmd(cfg, out_file, pid_override=pid_override)
    run_cmd(cmd, check=True)

    end_dt = datetime.now()

    record = {
        "start_time": start_dt.isoformat(timespec="seconds"),
        "end_time": end_dt.isoformat(timespec="seconds"),
        "mode": cfg["mode"],
        "target": target_desc,
        "perf_data": str(out_file),
        "folded_path": None,
        "flamegraph_path": None,
    }
    append_record(output_dir, record)
    apply_retention(output_dir, cfg["retention_segments"])
    return record


def run_loop(config_path: str | Path, pid_override: int | None = None) -> None:
    global _STOP

    cfg = load_config(config_path)
    output_dir = Path(cfg["output_dir"])
    pid_path = pid_file(output_dir)

    signal.signal(signal.SIGTERM, _handle_stop)
    signal.signal(signal.SIGINT, _handle_stop)

    pid_path.write_text(str(os.getpid()), encoding="utf-8")

    try:
        while not _STOP:
            try:
                record = collect_once(config_path, pid_override=pid_override)
                print(f"[collector] collected: {record['perf_data']}", flush=True)
            except Exception as e:
                print(f"[collector] error: {e}", flush=True)
                time.sleep(2)
    finally:
        if pid_path.exists():
            pid_path.unlink()


def start_background(config_path: str | Path, pid_override: int | None = None) -> int:
    cfg = load_config(config_path)
    output_dir = Path(cfg["output_dir"])
    pid_path = pid_file(output_dir)

    if pid_path.exists():
        existing_pid = int(pid_path.read_text(encoding="utf-8").strip())
        if is_process_alive(existing_pid):
            raise RuntimeError(f"采集器已在运行，PID={existing_pid}")
        pid_path.unlink()

    log_path = log_file(output_dir)
    log_f = open(log_path, "a", encoding="utf-8")

    cmd = [sys.executable, "-m", "profiler.cli", "run-loop", "--config", str(config_path)]
    if pid_override:
        cmd.extend(["--pid", str(pid_override)])

    proc = subprocess.Popen(
        cmd,
        cwd=str(PROJECT_ROOT),
        stdout=log_f,
        stderr=log_f,
        start_new_session=True,
    )
    return proc.pid


def stop_background(config_path: str | Path) -> None:
    cfg = load_config(config_path)
    output_dir = Path(cfg["output_dir"])
    pid_path = pid_file(output_dir)

    if not pid_path.exists():
        raise RuntimeError("采集器未运行。")

    pid = int(pid_path.read_text(encoding="utf-8").strip())
    os.kill(pid, signal.SIGTERM)