# Lab Kata · torch.compile 图捕获、Graph Break 与算子融合 HBM 账本 (`torch-compile-stack`)

- **硬件适配**：
  - Tier 0 (纯 CPU，Windows/Linux/macOS 零 C++/Triton 编译链依赖)：使用真实 `torch._dynamo.explain`、`torch.fx.symbolic_trace` 以及确定性编译器分析器，完整验证 Graph Break 诊断、FX 算子抓取、融合 HBM 流量账本、0/1 特化重编译检测与 AOTAutograd Min-Cut 重计算规划。
- **文件清单**：
  - `exercise.py`：红→绿 TDD Kata 骨架（含 5 个 `# TODO(Kata)`）
  - `solution.py`：参考实现（供 `--mode solution` 验证）
  - `test_correctness.py`：5 项自动化正确性测试（通过 `LAB_TARGET` 切换目标）
  - `bugs.py`：生产故障注入演练（隐形 `.item()` Graph Break 碎图 + 未标记动态维度触发重编译风暴）

## Red → Green → Refactor 通关流程

```bash
# 1. 确认初始 RED [TODO]
python scripts/run-labs.py --node torch-compile-stack

# 2. 编辑 ./labs/exercise.py，补全 5 个函数
# 3. 再次运行直到 5/5 PASS（GREEN）
python scripts/run-labs.py --node torch-compile-stack

# 4. 演练 Graph Break 与动态 Shape 重编译风暴
python scripts/run-labs.py --node torch-compile-stack --mode bugs
```

## 三阶渐进提示（卡壳再点开）

<details>
<summary>提示 1：使用 `torch._dynamo.explain` 与 `torch.fx.symbolic_trace` 提取图元数据</summary>

1. 每次调用 `torch._dynamo.explain(fn)(*args)` 前先调用 `torch._dynamo.reset()` 避免跨测试缓存干扰；返回的 `ExplainOutput` 对象直接暴露 `.graph_count`、`.graph_break_count`、`.op_count` 与 `.break_reasons`（每条取 `r.reason`）。
2. `torch.fx.symbolic_trace(module)` 返回 `GraphModule`，遍历 `gm.graph.nodes` 并跳过 `node.op in ("placeholder", "output")`，用 `len(node.all_input_nodes)` 统计算子前驱依赖数。

</details>

<details>
<summary>提示 2：按 `fusible` 切分融合块并精确计算 HBM 张量搬运次数</summary>

- **Eager 模式**：第 `i` 个算子读入 `(initial_inputs if i == 0 else 1) + extra_reads` 份张量，写出 `1` 份张量。
- **Fused 模式**：将 `chain_ops` 按连续 `fusible=True` 分组；每个 `fusible=False` 的算子单独成组（充当融合屏障，如 `MatMul`）。对于每个融合组（起始索引 `start`），全组只在入口读一次前驱（`initial_inputs` 若 `start == 0` 否则 `1`），加上组内所有算子的 `extra_reads` 之和，并在出口写一次最终输出（`+1`）。

</details>

<details>
<summary>提示 3：TorchDynamo 0/1 形状特化法则与 Min-Cut 贪心重计算</summary>

1. `detect_recompilation_thrash` 中构造 Guard 签名：若维度索引 `idx` 在 `dynamic_dims` 内且 `dim >= 2`，将该维抽象为 `"SymInt"`；若 `dim in (0, 1)` 或不在 `dynamic_dims` 内，保留原整数 `dim`。维护已见签名集合 `seen`，未见则记一次重编译并记录步号，已见则计入 `cache_hits`。
2. `plan_min_cut_rematerialization` 中，先把全部算子放入保留集并求和 `saved_bytes`。若超预算，仅从 `is_cheap_pointwise=True` 的算子中按单位字节重算代价 `recompute_cost / max(1, activation_bytes)` 从小到大依次移入重算集，直到 `saved_bytes <= memory_budget_bytes`。

</details>
