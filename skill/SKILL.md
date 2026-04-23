# CPU Profiling Skill

## 1. Skill 名称

持续 CPU Profiling 与时间点回查分析

## 2. Skill 目标

将一次性的 `perf` 临时分析能力，沉淀为可持续运行、可按时间点回溯、可自动生成火焰图的标准化排障流程。

## 3. 适用场景

当服务出现以下情况时，可使用本 Skill：

- 某个时间段 CPU 异常升高
- 某个进程长期占用 CPU
- 需要回看历史时间点的热点调用栈
- 需要生成火焰图定位 CPU 热点函数
- 需要将 CPU 排障流程工程化、可重复复用

## 4. 输入

本 Skill 的典型输入包括：

- 目标进程 PID
- 问题发生时间点，例如：`2026-04-23 14:58:45`

## 5. 输出

本 Skill 的输出包括：

- 对应时间片的 `perf.data`
- 对应的 `.folded` 文件
- 对应的 `flamegraph.svg`
- `manifest.jsonl` 中的时间索引记录

## 6. 核心能力

本 Skill 提供以下能力：

1. 后台持续采样  
2. 时间分片索引管理  
3. 按时间点查询采样片段  
4. 自动生成火焰图  
5. 支持多次重复执行与复用  

## 7. 目录依赖

需要确认以下目录或文件存在：

```text
config/default.yaml
scripts/start.sh
scripts/stop.sh
scripts/status.sh
scripts/query.sh
scripts/flamegraph.sh
third_party/FlameGraph/flamegraph.pl
third_party/FlameGraph/stackcollapse-perf.pl
```
## 8. 标准操作流程
### 8.1 启动目标负载或目标进程
测试场景下，可运行压测脚本：

```bash
python tests/cpu_burn.py
```
记录输出的 worker PID。
真实场景下，不需要额外启动测试程序，而是直接定位实际业务进程的 PID。常用方式包括
```
pgrep -af service_name
ps -ef | grep service_name
```
若服务由 systemd 管理，可先查看服务状态：
```
systemctl status service_name
```
确认目标业务进程 PID 后，记录该 PID 供后续持续采样使用。
### 8.2 启动后台持续采样
```
bash scripts/start.sh --pid <worker_pid>
```
### 8.3 确认采集器状态
```
bash scripts/status.sh
```
正常情况下应看到：collector status: running
### 8.4 等待时间片生成
采集器启动后，会持续生成：

data/raw/*.data

data/manifest.jsonl

可通过以下命令查看：
```
ls data/raw
cat data/manifest.jsonl
```
### 8.5 按时间点查询
例如查询：
```
bash scripts/query.sh "2026-04-23 14:58:45"
```
### 8.6 生成火焰图
```
bash scripts/flamegraph.sh "2026-04-23 14:58:45"
```
成功后会生成：

data/folded/*.folded

data/flamegraphs/*.svg
### 8.7 火焰图分析
分析原则如下：

每个矩形表示一个调用栈帧

矩形越宽，表示该函数 CPU 占比越高

纵向表示调用深度

横向不是时间轴，只是调用栈聚合展示
### 8.8 停止采集
```
bash scripts/stop.sh
```
再检查状态：
 ```
bash scripts/status.sh
 ```
应显示：collector status: stopped
## 9. 常见问题与处理方式
### 9.1 perf 找不到
表现：

FileNotFoundError

perf not found for kernel ...

处理方式：

在 config/default.yaml 中显式指定 perf_path

在 WSL 中优先使用真实路径，例如：
```yaml
perf_path: /usr/lib/linux-tools/6.8.0-110-generic/perf
 ```
### 9.2 WSL 默认硬件事件不兼容
表现：

sys_perf_event_open() 报错

默认 cycles 事件失败

处理方式：

在配置中改用软件事件：
```yaml
event: cpu-clock
 ```
### 9.3 命令没有反应
常见原因：

cpu_burn.py 占用了当前终端

在同一个终端里同时跑压测和采样命令

处理方式：

使用两个终端：

终端 1：运行 cpu_burn.py

终端 2：执行采样、查询和火焰图命令
## 10. 适用边界
本 Skill 当前适用于：

单机环境

Linux / WSL 环境

基于 perf 的 CPU Profiling 场景

当前不覆盖：

多机统一聚合

分布式时间同步分析

Web 可视化平台化管理