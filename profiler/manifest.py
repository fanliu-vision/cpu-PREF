from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any


def manifest_path(output_dir: str | Path) -> Path:
    return Path(output_dir) / "manifest.jsonl"


def append_record(output_dir: str | Path, record: dict[str, Any]) -> None:
    path = manifest_path(output_dir)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def load_records(output_dir: str | Path) -> list[dict[str, Any]]:
    path = manifest_path(output_dir)
    if not path.exists():
        return []

    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            records.append(json.loads(line))

    records.sort(key=lambda x: x["start_time"])
    return records


def rewrite_records(output_dir: str | Path, records: list[dict[str, Any]]) -> None:
    path = manifest_path(output_dir)
    with path.open("w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")


def find_record_at(output_dir: str | Path, target_dt: datetime) -> dict[str, Any] | None:
    records = load_records(output_dir)
    for record in records:
        start_dt = datetime.fromisoformat(record["start_time"])
        end_dt = datetime.fromisoformat(record["end_time"])
        if start_dt <= target_dt <= end_dt:
            return record
    return None


def update_record_outputs(
    output_dir: str | Path,
    perf_data_path: str,
    folded_path: str | None = None,
    flamegraph_path: str | None = None,
) -> None:
    records = load_records(output_dir)
    changed = False

    for record in records:
        if record["perf_data"] == perf_data_path:
            if folded_path is not None:
                record["folded_path"] = folded_path
            if flamegraph_path is not None:
                record["flamegraph_path"] = flamegraph_path
            changed = True
            break

    if changed:
        rewrite_records(output_dir, records)