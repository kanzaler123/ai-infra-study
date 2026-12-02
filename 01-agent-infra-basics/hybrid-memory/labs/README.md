# Lab · SQLite FTS5 + 纯 Python 余弦向量 + RRF 混合记忆引擎 (`hybrid-memory`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 内置 `sqlite3` FTS5，零第三方向量库、零 API Key）
- **TDD Kata 工作流**：
  1. **红灯确认（Exercise）**：`python scripts/run-labs.py --node hybrid-memory`（初始状态应为 `TODO`）
  2. **实现任务**：补全 `./exercise.py` 中标记 `# TODO(Kata)` 的 `cosine_similarity`、`rrf_fuse`、`evaluate_recall_at_k` 与 `HybridMemoryEngine` 方法
  3. **对照参考实现（Solution）**：`python scripts/run-labs.py --node hybrid-memory --mode solution --no-record`
  4. **生产故障演练（Bugs）**：`python scripts/run-labs.py --node hybrid-memory --mode bugs`

## 实验目标
1. 实现 SQLite FTS5 `bm25()` 稀疏检索（含符号安全转义与中英文分词适配）与纯 Python 余弦稠密检索。
2. 实现无参倒数排名融合 `RRF` 与 `Recall@K` 评测指标，验证混合检索在精确符号 + 语义改写查询集上超越单路。
3. 实现冲突记忆软覆盖（`supersedes_id`），防止过时事实污染检索结果。
