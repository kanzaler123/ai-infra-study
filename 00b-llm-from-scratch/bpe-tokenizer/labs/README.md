# Lab · 字节级 BPE 分词器 (`bpe-tokenizer`)

- **硬件适配**：Tier 0（纯 CPU，仅依赖 Python 标准库，零外部下载）。
- **红灯驱动流程**：
  1. 先运行 `python scripts/run-labs.py --node bpe-tokenizer --no-record`，确认 5 项单测处于 `[TODO]` 红灯状态。
  2. 编辑 `./exercise.py`，实现 `get_pair_stats`、`merge_pair` 与 `ByteLevelBPE` 类。
  3. 运行 `python scripts/run-labs.py --node bpe-tokenizer` 验收 5/5 绿灯。
  4. 运行故障注入演练 `python scripts/run-labs.py --node bpe-tokenizer --mode bugs --no-record`。

## Kata 任务清单

在 `exercise.py` 中实现：

1. `get_pair_stats(ids)`：返回相邻二元组 `(ids[i], ids[i+1])` 的频次字典。
2. `merge_pair(ids, pair, new_id)`：从左到右非重叠地把所有相邻 `pair` 替换为 `new_id`。
3. `ByteLevelBPE.train(text, vocab_size)`：
   - 校验 `vocab_size >= 256`（否则抛 `ValueError`）；
   - 初始化基础 256 字节词表，迭代最多 `vocab_size - 256` 轮；
   - 每轮选频次最高的相邻对（频次相同则取元组字典序最小者），更新 `self.merges` 与 `self.vocab`。
4. `ByteLevelBPE.encode(text)`：将 UTF-8 字节按 `self.merges` 中的**最小 Rank（最早合并 ID）**迭代合并直至无可合并配对。
5. `ByteLevelBPE.decode(ids)`：拼接所有 `self.vocab[i]` 字节后统一执行 `decode("utf-8", errors="replace")`。

## 渐进提示（卡壳时逐层展开）

<details>
<summary>提示 1：merge_pair 的游标步进</summary>

使用 `while i < len(ids):` 循环：
- 如果 `i + 1 < len(ids) and ids[i] == pair[0] and ids[i + 1] == pair[1]`：追加 `new_id` 并执行 `i += 2`；
- 否则追加 `ids[i]` 并执行 `i += 1`。

</details>

<details>
<summary>提示 2：确定性破平局写法</summary>

统计完 `stats = get_pair_stats(ids)` 后，用一行即可选出频次最高、平局时字典序最小的配对：
```python
best_pair = min(stats.items(), key=lambda kv: (-kv[1], kv[0]))[0]
```

</details>

<details>
<summary>提示 3：encode 如何严格遵循 Merge Rank 顺序</summary>

```python
ids = list(text.encode("utf-8"))
while len(ids) >= 2:
    stats = get_pair_stats(ids)
    best_pair = min(stats, key=lambda p: self.merges.get(p, float("inf")))
    if best_pair not in self.merges:
        break
    ids = merge_pair(ids, best_pair, self.merges[best_pair])
return ids
```

</details>

## 故障演练 (`bugs.py`)

`bugs.py` 注入了两个分词工程中最隐蔽的真实 Bug：
- **Bug 1（从左到右贪心编码替代最小 Merge Rank 编码）**：在嵌套规则 `(b,c)->256`, `(a,b)->257`, `(a,256)->258` 上编码 `"abc"` 时，贪心写法错失最高层完整合并。
- **Bug 2（逐 Token 解码 UTF-8 触发 `UnicodeDecodeError`）**：对被拆成多字节 Token 的中文/Emoji 逐个调用 `.decode("utf-8")` 当场崩溃，对比拼接字节后统一解码的无损还原。
