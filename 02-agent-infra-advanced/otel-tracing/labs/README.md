# Lab · OTel GenAI 嵌套 Span 追踪、缓存成本核算与瀑布图剖析 (`otel-tracing`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库 `contextvars`，零外部观测集群依赖）
- **TDD Kata 工作流**：
  1. **红灯确认（Exercise）**：`python scripts/run-labs.py --node otel-tracing`（初始状态应为 `TODO`）
  2. **实现任务**：补全 `./exercise.py` 中标记 `# TODO(Kata)` 的 `format_traceparent`、`parse_traceparent`、`compute_llm_cost_summary`、`build_waterfall` 与 `GenAITracer`
  3. **对照参考实现（Solution）**：`python scripts/run-labs.py --node otel-tracing --mode solution --no-record`
  4. **生产故障演练（Bugs）**：`python scripts/run-labs.py --node otel-tracing --mode bugs`

## 实验目标
1. 基于 `contextvars.ContextVar` 实现异步并发零串树的嵌套 Span 追踪器与 W3C `traceparent` 跨进程传播。
2. 按 OTel GenAI 语义字段核算输入/缓存命中/输出 Token 与折扣后真实美元成本，量化暴露 Prefix Cache 退化。
3. 从原始 Span 列表重建嵌套耗时瀑布图（`depth`、`offset_ms`、`pct_of_total`）。
