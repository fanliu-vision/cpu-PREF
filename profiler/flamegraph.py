from __future__ import annotations

import subprocess
from pathlib import Path

from profiler.manifest import update_record_outputs
from profiler.utils import load_config


def generate_flamegraph(config_path: str | Path, record: dict, output_svg: str | None = None) -> dict:
    cfg = load_config(config_path)
    output_dir = Path(cfg["output_dir"])
    flamegraph_dir = Path(cfg["flamegraph_dir"])

    perf_data = Path(record["perf_data"])
    if not perf_data.exists():
        raise FileNotFoundError(f"perf 数据文件不存在: {perf_data}")

    stackcollapse = flamegraph_dir / "stackcollapse-perf.pl"
    flamegraph = flamegraph_dir / "flamegraph.pl"

    if not stackcollapse.exists():
        raise FileNotFoundError(f"未找到 {stackcollapse}")
    if not flamegraph.exists():
        raise FileNotFoundError(f"未找到 {flamegraph}")

    folded_path = output_dir / "folded" / f"{perf_data.stem}.folded"
    svg_path = Path(output_svg) if output_svg else output_dir / "flamegraphs" / f"{perf_data.stem}.svg"

    perf_script = subprocess.run(
        [cfg["perf_path"], "script", "-i", str(perf_data)],
        check=True,
        text=True,
        capture_output=True,
    )

    collapsed = subprocess.run(
        ["perl", str(stackcollapse)],
        input=perf_script.stdout,
        check=True,
        text=True,
        capture_output=True,
    )

    folded_path.write_text(collapsed.stdout, encoding="utf-8")

    svg_result = subprocess.run(
        ["perl", str(flamegraph), str(folded_path)],
        check=True,
        text=True,
        capture_output=True,
    )
    svg_path.write_text(svg_result.stdout, encoding="utf-8")

    update_record_outputs(
        output_dir=output_dir,
        perf_data_path=str(perf_data),
        folded_path=str(folded_path),
        flamegraph_path=str(svg_path),
    )

    return {
        "perf_data": str(perf_data),
        "folded_path": str(folded_path),
        "flamegraph_path": str(svg_path),
    }