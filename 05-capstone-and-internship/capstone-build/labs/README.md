# Lab · 端到端 Mini Agentic Serving 融合流水线 (`capstone-build`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，零外部依赖）
- **Red→Green 练法**：
  1. 先运行 `python scripts/run-labs.py --node capstone-build` 确认红灯（`TODO`）；
  2. 打开 `exercise.py`，补全确定性前缀编译 `compile_stable_prefix`、带负载防热点的 `PrefixAwareRouter`、受限 JSON Schema 守卫 `validate_constrained_json` 与有界并发早拒流水线 `MiniAgenticServingPipeline`；
  3. 反复运行 `python scripts/run-labs.py --node capstone-build` 直到全部测试转绿；
  4. 运行故障注入演练 `python scripts/run-labs.py --node capstone-build --mode bugs`，观察未排序工具定义破坏前缀、纯亲和热点打爆单节点以及缺少 `finally` 槽位泄漏三种生产事故；
  5. 参考实现位于 `solution.py`。

## 实验目标
1. 打通“上层上下文前缀稳定哈希 → 集群前缀感知与防热点路由 → 并发早拒准入 → 下游受限 JSON 校验”四段跨层契约。
2. 验证在后端抛异常、Schema 校验失败或外部取消协程时，并发计数与 Worker 负载槽位严格归零、零泄漏。
