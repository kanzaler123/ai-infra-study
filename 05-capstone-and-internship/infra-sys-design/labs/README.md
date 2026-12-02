# Lab · AI Infra 定量速算库 (`infra-sys-design`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，零外部依赖）
- **Red→Green 练法**：
  1. 先运行 `python scripts/run-labs.py --node infra-sys-design` 确认红灯（`TODO`）；
  2. 打开 `exercise.py`，实现 KV 显存并发上限、Roofline 算术强度与临界批大小、Little's Law 并发、ZeRO/TP 通信分析以及集群训练卡数与 `$/1M output tokens` 成本估算器；
  3. 反复运行 `python scripts/run-labs.py --node infra-sys-design` 直到全部精度容差测试转绿；
  4. 运行故障注入演练 `python scripts/run-labs.py --node infra-sys-design --mode bugs`，观察用 MHA 误算 GQA 放大 8×、低估 ZeRO-3 通信量与用裸吞吐误估百万 Token 成本三种白板翻车事故；
  5. 参考实现位于 `solution.py`。

## 实验目标
1. 把白板口算固化为经单元测试验证的可复算定量工具库，覆盖推理显存/并发、Roofline、排队论、分布式通信与集群经济性 5 大公式家族。
2. 对 Qwen2.5-7B、Llama-3-70B 与 RTX 4090 / H100 SXM 精确核验数量级与容差边界。
