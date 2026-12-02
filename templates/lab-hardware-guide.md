# 动手实验四级硬件适配与 Red→Green Kata 指南（Study Studio 2.0）

为保证 **0→100 全部 8 个阶段 · 55 个节点** 在任何电脑上都能立刻开练、不被显卡挡在门外，Study Studio 2.0 将全部 **55/55 内置自动化 Kata** 设计为 **Tier 0 纯 CPU 默认可跑**，并按四级硬件档位平滑扩展到真实单卡压测与多卡集群剖析：

| 硬件档位 | 典型配置 | 可完整运行的实验范围 | 适配方式 |
| :--- | :--- | :--- | :--- |
| **Tier 0 · 纯 CPU 笔记本（默认零门槛）** | 任意 Windows/macOS/Linux + Python 3.10+ | **全部 55/55 节点的核心 Red→Green Kata**：0A 工程启蒙、0B 手写微梯度/BPE/Transformer/Mini-LLM、0C 并发/容器/缓存、1–2 全套 Agent Harness/WAL/沙箱/评测、3–4 Roofline/PagedKV/Continuous Batching/FlashAttention/ZeRO/量化投机仿真、5 前缀 TTL/XGrammar FSM/GRPO Mask/定量速算/消融门禁/面试四件套 | `exercise.py`、`solution.py`、`test_correctness.py` 与 `bugs.py` 均在纯 CPU 下通过子进程隔离秒级跑通，零 CUDA 依赖、零外部大模型权重下载 |
| **Tier 1 · 消费级单卡 NVIDIA GPU** | RTX 3090 / 4070 / 4090 / 5060+ (12–24 GB VRAM) | 阶段 0C~5 真实 GPU 性能压测：CUDA Event 异步计时、Roofline 实卡带宽、Triton Softmax/RMSNorm、vLLM/SGLang 单卡并发与 Prefix Cache 消融、LMCache DRAM 卸载、W4A16 量化拐点、单卡 0.5B–1.5B LoRA 多轮 GRPO | `run-labs.py` 自动探测本机 GPU 并记录至 `labs/.lab-status.json`；讲义 `§3`/`§6` 的进阶压测脚本可用小模型在单卡完整复现全部系统规律 |
| **Tier 2 · 云端单卡数据中心 GPU** | A100 80GB / H100 80GB（按小时租用） | FP8 GEMM/Attention 吞吐实测、32K+ 长上下文 FlashAttention 对比、8B/14B 模型 SGLang + LMCache 卸载压测、`nsys`/`ncu` 硬件性能计数器剖析 | 强烈建议先在本地 Tier 0 把 55 套 Kata 单测全部跑绿，再按小时拉起云端机器集中跑 Benchmark 并保存 Trace 与 JSONL 汇总 |
| **Tier 3 · 多卡 / 多机集群** | 4×/8× A100/H100（NVLink + InfiniBand） | 真实 NCCL Ring-AllReduce、Megatron 3D 并行、DeepEP / DualPipe、生产级 Mooncake/Dynamo PD 分离集群 | 在单机多进程（`gloo`）与定量公式 Kata（`nccl-3d-parallel`、`infra-sys-design`）验证数学等价与通信临界点，再在集群侧做吞吐外推 |

---

## 一、Red→Green TDD Kata 标准四件套契约（55/55 全覆盖）

Study Studio 2.0 彻底淘汰了“直接给完整答案的 `starter.py`”，所有 55 个节点的 `labs/` 均统一升级为标准 **Red→Green + 故障注入** 四件套：

| 文件名 | 角色定位 | 运行方式与语义 |
| :--- | :--- | :--- |
| **`exercise.py`** | 你的动手作业骨架（含完整接口、类型标注、docstring 与 `NotImplementedError("TODO")`） | 默认评测目标（`LAB_TARGET=exercise`）；初始运行呈 **红灯 `[TODO]`**，补全通过后自动写入 `labs/.lab-status.json` 解锁掌握度 |
| **`test_correctness.py`** | 自动化契约单测套件（通过 `os.environ.get("LAB_TARGET", "exercise")` 动态加载被测模块） | 既验证正常边界、数值容差与并发安全，也用于 CI 校验参考实现 |
| **`solution.py`** | 官方 100% 绿灯参考实现 | 仅在 `--mode solution` 下验证或供你卡壳后对照复盘，**绝不写入 `.lab-status.json`**（确保掌握度只认你自己敲出的代码） |
| **`bugs.py`** | 真实生产故障注入演练脚本 | `--mode bugs` 下独立运行，复现 2–3 类一线真实事故（如时间戳破坏前缀、Observation 掩码泄漏、`exp` 溢出、锁内休眠堵死队列），对照参考实现印证根因 |

---

## 二、命令行与 In-Studio Lab Runner 速查

### 1. Study Studio 2.0 图形化运行（推荐日常使用）
在 Studio 2.0 节点学习台的 **「动手实验 / Kata」** 标签页中：
- 直接点击 **「运行我的 exercise.py」**（记录 `.lab-status.json` 并实时更新掌握度进度条）；
- 点击 **「运行故障注入 bugs.py」** 观察真实失效日志；
- 卡壳时点击 **「对照参考实现 solution.py」** 做 Diff 复盘。

### 2. 终端隔离运行器（`scripts/run-labs.py`）
每个 Lab 均在独立 Python 子进程中运行并带超时保护，彻底避免 `sys.modules` 污染与死循环卡死：

```bash
# 列出全部 55 个可运行 Kata 及其四件套状态
python scripts/run-labs.py --list

# 1) 默认模式（exercise）：跑你自己的代码并记录 labs/.lab-status.json
python scripts/run-labs.py --node agentic-prefix-kv
python scripts/run-labs.py --stage 05-capstone-and-internship

# 2) 参考实现校验模式（solution）：验证参考代码全绿（绝不覆盖你的个人进度）
python scripts/run-labs.py --stage 05-capstone-and-internship --mode solution --no-record

# 3) 故障注入演练模式（bugs）：跑通全部生产故障复现脚本
python scripts/run-labs.py --stage 05-capstone-and-internship --mode bugs --no-record

# 4) 渐进式集成工程枢纽盘点与端到端回归
python projects/mini-llm-stack/verify_stack.py
python projects/mini-agent-os/verify_os.py
```
