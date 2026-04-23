from __future__ import annotations

import argparse
import json
from pathlib import Path

from profiler.collector import collect_once, run_loop, start_background, stop_background
from profiler.flamegraph import generate_flamegraph
from profiler.query import query_by_time
from profiler.utils import is_process_alive, load_config, pid_file


def _print_json(data: dict) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def cmd_start(args):
    pid = args.pid
    proc_pid = start_background(args.config, pid_override=pid)
    print(f"采集器已启动，后台进程 PID={proc_pid}")


def cmd_run_loop(args):
    run_loop(args.config, pid_override=args.pid)


def cmd_stop(args):
    stop_background(args.config)
    print("已发送停止信号。")


def cmd_status(args):
    cfg = load_config(args.config)
    pfile = pid_file(cfg["output_dir"])
    if not pfile.exists():
        print("collector status: stopped")
        return

    pid = int(pfile.read_text(encoding="utf-8").strip())
    if is_process_alive(pid):
        print(f"collector status: running (PID={pid})")
    else:
        print(f"collector status: stale pid file (PID={pid})")


def cmd_collect_once(args):
    record = collect_once(args.config, pid_override=args.pid)
    _print_json(record)


def cmd_query(args):
    record = query_by_time(args.config, args.at)
    _print_json(record)


def cmd_flamegraph(args):
    record = query_by_time(args.config, args.at)
    result = generate_flamegraph(args.config, record, output_svg=args.output)
    _print_json(result)


def build_parser():
    parser = argparse.ArgumentParser(description="Continuous CPU profiling tool based on Linux perf")
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_start = subparsers.add_parser("start", help="后台启动持续采样")
    p_start.add_argument("--config", default="config/default.yaml")
    p_start.add_argument("--pid", type=int, default=None)
    p_start.set_defaults(func=cmd_start)

    p_run_loop = subparsers.add_parser("run-loop", help="内部命令：前台循环采样")
    p_run_loop.add_argument("--config", default="config/default.yaml")
    p_run_loop.add_argument("--pid", type=int, default=None)
    p_run_loop.set_defaults(func=cmd_run_loop)

    p_stop = subparsers.add_parser("stop", help="停止后台采样")
    p_stop.add_argument("--config", default="config/default.yaml")
    p_stop.set_defaults(func=cmd_stop)

    p_status = subparsers.add_parser("status", help="查看采集器状态")
    p_status.add_argument("--config", default="config/default.yaml")
    p_status.set_defaults(func=cmd_status)

    p_once = subparsers.add_parser("collect-once", help="执行一次采样")
    p_once.add_argument("--config", default="config/default.yaml")
    p_once.add_argument("--pid", type=int, default=None)
    p_once.set_defaults(func=cmd_collect_once)

    p_query = subparsers.add_parser("query", help="按时间点查询采样片段")
    p_query.add_argument("--config", default="config/default.yaml")
    p_query.add_argument("--at", required=True, help='格式: "2026-04-22 22:21:00"')
    p_query.set_defaults(func=cmd_query)

    p_fg = subparsers.add_parser("flamegraph", help="按时间点生成火焰图")
    p_fg.add_argument("--config", default="config/default.yaml")
    p_fg.add_argument("--at", required=True, help='格式: "2026-04-22 22:21:00"')
    p_fg.add_argument("--output", default=None, help="输出 svg 路径")
    p_fg.set_defaults(func=cmd_flamegraph)

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()