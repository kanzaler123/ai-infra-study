# Lab Kata · cgroups v2 限额执行器、PID 命名空间与挂载越狱防护 (`container-primitives`)

- **硬件要求**：Tier 0（纯 Python，无需 Docker / root / Linux，Windows / macOS / Linux 全平台秒跑）
- **文件清单**：
  - `exercise.py`：你的红→绿 TDD Kata 骨架（`CgroupEnforcer`、`PidNamespace`、`validate_mount_path`）
  - `solution.py`：参考实现（供 `--mode solution` 对照）
  - `test_correctness.py`：5 项自动化正确性测试（`137` OOM、`EAGAIN` 进程上限、`124` 超时与 CFS 节流、PID 1 信号免疫、路径穿越拦截）
  - `bugs.py`：故障注入演练（忘禁 Swap 引发磁盘颠簸、无 `--init` PID 1 挂起、`startswith` 路径越狱漏洞）

## Red → Green → Refactor 通关流程

```bash
# 1. 确认初始 RED [TODO]
python scripts/run-labs.py --node container-primitives

# 2. 编辑 ./labs/exercise.py，补全 cgroups v2、PID Namespace 与挂载路径校验
# 3. 再次运行直到 5/5 PASS（GREEN）
python scripts/run-labs.py --node container-primitives

# 4. 运行故障注入演练
python scripts/run-labs.py --node container-primitives --mode bugs

# 5. 对照参考答案
python scripts/run-labs.py --node container-primitives --mode solution --no-record
```

## 三阶渐进提示（卡壳再点开）

<details>
<summary>提示 1：cgroups v2 的精确 Linux 退出码与错误码映射</summary>

- 内存超 `memory.max + memory.swap.max`：局部 OOM Killer 发送 `SIGKILL (9)` → 退出码 **`137`**（`128 + 9`）。
- 进程数超 `pids.max`：内核直接拒绝 `fork()` → 返回 `errno=11`（**`EAGAIN`**）。
- 挂钟总耗时超 `wall_timeout_ms`：外部执行器强杀超时 → 约定退出码 **`124`**（同 Linux `timeout(1)`）。

</details>

<details>
<summary>提示 2：CFS `cpu.max` 节流周期计算</summary>

当单次 `cpu_us > cpu_max_us` 且 `cpu_period_us > cpu_max_us` 时，需要跨越 `throttles = (cpu_us - 1) // cpu_max_us` 个节流边界，每次被迫等待 `wait_per_period = cpu_period_us - cpu_max_us` 微秒。真实经过的挂钟时间为 `wall_us = cpu_us + throttles * wait_per_period`。

</details>

<details>
<summary>提示 3：用 `posixpath.normpath` 彻底根治 `../` 路径穿越</summary>

绝不能用 `requested_path.startswith("/workspace")` 判断路径是否合法！必须先用 `posixpath.normpath()` 折叠所有 `.` 和 `..`，再检查规范化后的路径是否满足 `path == mount or path.startswith(mount + "/")`（注意末尾加 `"/"`，避免 `/workspace2` 绕过 `/workspace` 前缀检查）。

</details>
