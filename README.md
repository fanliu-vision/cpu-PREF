# cpu-profiler-skill

一个基于 Linux `perf` 的持续 CPU Profiling 工具，支持后台常驻采样、按时间点回查、自动生成火焰图，并可沉淀为可复用的 CPU 问题排查 Skill。

## 1. 项目背景

线上 CPU 异常往往具有瞬时性。如果只在问题发生后临时执行 `perf record`，很容易错过现场。  
本项目将 `perf` 封装为一个“黑匣子式”持续采样工具，使其能够在后台持续运行；当某个时间点出现 CPU 异常时，只需输入对应时间，即可快速定位当时的采样片段并生成火焰图，辅助分析根因。

## 2. 核心功能

- 按时间分片持续采样 CPU 调用栈
- 支持后台常驻运行
- 使用 `manifest.jsonl` 维护时间索引
- 支持按指定时间点查询对应采样片段
- 支持自动生成 `folded` 文件和 SVG 火焰图
- 支持采样数据保留策略（保留最近 N 个 segment）
- 支持 PID 级采样，便于聚焦目标进程

## 3. 技术方案

### 3.1 为什么选择 perf

`perf` 是 Linux 平台成熟、通用且低侵入的性能分析工具，适合做 CPU Profiling。  
本项目不重新实现底层采样器，而是在 `perf` 之上增加持续调度、时间索引、自动出图和命令封装。

### 3.2 为什么采用时间分片

本项目没有采用单个超长 `perf.data` 文件，而是采用**固定时长分片采样**。  
这样设计有 4 个好处：

1. 便于按时间点快速定位采样文件  
2. 便于轮转和清理历史数据  
3. 便于火焰图按片段生成  
4. 便于后台常驻和恢复

### 3.3 为什么使用 manifest.jsonl

每次采样完成后，会记录：

- `start_time`
- `end_time`
- `mode`
- `target`
- `perf_data`
- `folded_path`
- `flamegraph_path`

通过 `manifest.jsonl` 可以将“问题时间点”映射到“对应采样文件”，实现回查。

### 3.4 WSL 环境下的兼容性处理

本项目在 WSL Ubuntu 环境下完成验证。  
由于 WSL 下默认 `perf` 包装器可能与当前内核不完全匹配，因此配置中显式指定了真实 `perf` 路径，例如：

```yaml
perf_path: /usr/lib/linux-tools/6.8.0-110-generic/perf
 ```

## 4. 项目结构
 ```text
cpu-profiler-skill/
├─ README.md
├─ requirements.txt
├─ config/
│  └─ default.yaml
├─ bin/
│  └─ profctl
├─ profiler/
│  ├─ __init__.py
│  ├─ cli.py
│  ├─ collector.py
│  ├─ flamegraph.py
│  ├─ manifest.py
│  ├─ query.py
│  ├─ retention.py
│  └─ utils.py
├─ scripts/
│  ├─ start.sh
│  ├─ stop.sh
│  ├─ status.sh
│  ├─ query.sh
│  └─ flamegraph.sh
├─ skill/
│  └─ SKILL.md
├─ tests/
│  └─ cpu_burn.py
├─ third_party/
│  └─ FlameGraph/
├─ data/
│  ├─ raw/
│  ├─ folded/
│  ├─ flamegraphs/
│  └─ manifest.jsonl
 ```
## 5. 环境准备
### 5.1 运行环境
```
WSL Ubuntu / Linux
Python 3.10+
perf
perl
FlameGraph 脚本
 ```
### 5.2 创建虚拟环境
```
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```
### 5.3 默认配置
```
mode: pid
target_pid: null

sample_seconds: 5
frequency: 49
event: cpu-clock

perf_path: /usr/lib/linux-tools/6.8.0-110-generic/perf
output_dir: ./data
flamegraph_dir: ./third_party/FlameGraph

retention_segments: 50
```
## 6. 运行
### 6.1 单次采样
```
python -m profiler.cli collect-once --config config/default.yaml --pid <worker_pid>
```
### 6.2 按时间点查询
 ```
python -m profiler.cli query --config config/default.yaml --at "2026-04-23 14:03:08"
 ```
### 6.3 按时间点生成火焰图
```
python -m profiler.cli flamegraph --config config/default.yaml --at "2026-04-23 14:03:08"
 ```
### 6.4 启动后台服务
```
python -m profiler.cli start --config config/default.yaml --pid <worker_pid>
 ```
### 6.5 查看后台状态
 ```
python -m profiler.cli status --config config/default.yaml
```
### 6.6 停止后台服务
```
python -m profiler.cli stop --config config/default.yaml
```
## 7. 使用脚本封装
```commandline
bash scripts/start.sh --pid 22913
bash scripts/status.sh
bash scripts/query.sh "2026-04-23 14:58:45"
bash scripts/flamegraph.sh "2026-04-23 14:58:45"
bash scripts/stop.sh
```
## 8. 测试与验证
本项目使用 tests/cpu_burn.py 构造 CPU 热点场景进行验证。

### 8.1 启动压测进程
```
python tests/cpu_burn.py
```
程序会打印 worker PID，例如:
 ```
cpu_burn started. parent pid=19959
worker pid=19960
worker pid=19961
```
### 8.2 验证项
已完成验证：

1.单次采样成功

2.持续采样成功

3.manifest.jsonl 时间索引正常追加

4.按时间点查询成功

5.火焰图生成成功

6.后台启停控制成功
## 9. 火焰图说明
火焰图用于展示在指定时间片内 CPU 调用栈的聚合结果。

1.每个矩形代表一个函数调用栈帧

2.矩形越宽，表示该函数在采样中出现越频繁，即 CPU 占比越高

3.纵向表示调用深度，底部是入口，上部是更具体的执行路径

4.横轴不是时间轴，仅用于聚合同类调用栈
## 10. 已知限制
1.当前主要在 WSL Ubuntu 环境下验证

2.由于 WSL 对硬件事件支持有限，配置中使用 cpu-clock 软件事件

3.当前主要按 PID 采样，默认未做多进程聚合

4.FlameGraph 生成依赖外部脚本

5.当前版本为单机工具，尚未实现多机统一汇聚