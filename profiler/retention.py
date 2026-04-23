from __future__ import annotations

from pathlib import Path

from profiler.manifest import load_records, rewrite_records


def _safe_unlink(path_str: str | None) -> None:
    if not path_str:
        return
    p = Path(path_str)
    if p.exists():
        p.unlink()


def apply_retention(output_dir: str | Path, keep_segments: int) -> None:
    records = load_records(output_dir)
    if len(records) <= keep_segments:
        return

    to_delete = records[:-keep_segments]
    to_keep = records[-keep_segments:]

    for record in to_delete:
        _safe_unlink(record.get("perf_data"))
        _safe_unlink(record.get("folded_path"))
        _safe_unlink(record.get("flamegraph_path"))

    rewrite_records(output_dir, to_keep)