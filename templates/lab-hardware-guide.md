# 动手实验四级硬件适配指南（CPU → 单卡 GPU → 云端 GPU → 多卡集群）

为避免学习路线因硬件条件受阻，本工作台的所有核心 Lab 按以下四级硬件档位做了分层适配：

| 硬件档位 | 典型配置 | 可完整运行的实验范围 | 适配方式 |
| :--- | :--- | :--- | :--- |
| **Tier 0 · 纯 CPU 笔记本** | 任意 Windows/macOS/Linux + Python 3.10+ | 全部 Agent Infra（阶段 0/1/2）、Roofline 计算器、PagedAttention 分页管理器、Continuous Batching 调度器、FlashAttention 数值等价与显存模拟、Constrained Decoding FSM | `starter.py` 与 `test_correctness.py` 默认使用标准库 / NumPy / PyTorch CPU，零 CUDA 依赖即可跑通全部逻辑正确性测试 |
| **Tier 1 · 消费级单卡 NVIDIA GPU** | RTX 3090 / 4070 / 4090 (12–24 GB VRAM) | 阶段 0~5 绝大部分性能压测：CUDA 异步计时、Roofline 微基准、Triton Softmax/RMSNorm、vLLM/SGLang 单卡并发压测、W4A16 量化拐点、FlashAttention Triton Forward、单卡小模型 GRPO | 自动检测 `torch.cuda.is_available()` 切换至 CUDA Event 计时与真实显存采样；小模型（0.5B–3B）即可复现全部系统规律 |
| **Tier 2 · 云端单卡数据中心 GPU** | A100 80GB / H100 80GB (按小时租用) | FP8 算子吞吐测试、长上下文 32K+ FlashAttention 对比、8B/14B 模型 SGLang + LMCache 卸载压测、`nsys/ncu` 硬件计数器分析 | 建议先在 Tier 0/1 把代码和单测跑通，再按小时拉起云端镜像集中跑 Benchmark 并保存 Trace 与日志 |
| **Tier 3 · 多卡 / 多机集群** | 4×/8× A100/H100 (NVLink + InfiniBand) | 真实 NCCL Ring-AllReduce、Megatron 3D 并行、DeepEP / DualPipe、真实 PD 分离集群 | 在单机环境下使用 `torch.distributed` + `gloo` 多进程验证数学梯度等价性，并用通信时间公式做定量外推 |

## 一键运行自动化验收测试

```bash
# 列出所有已内置可运行 Lab 的节点
python scripts/run-labs.py --list

# 运行指定节点实验测试，并将结果自动写入 labs/.lab-status.json（Study Studio 验收面板即时同步）
python scripts/run-labs.py --node roofline-arithmetic

# 运行全部 Lab 测试
python scripts/run-labs.py
```

> **推荐练法**：每个 Lab 的 `starter.py` 均提供可运行最小实现以便开箱验证环境与理解契约；真正掌握该节点时，建议先备份 `starter.py`，把核心算法函数清空，对照讲义从零默写并通过 `test_correctness.py` 全部用例，再运行 `benchmark.py` 记录实测数据到 `notes/`。
