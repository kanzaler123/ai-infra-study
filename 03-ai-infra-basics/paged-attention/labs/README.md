# Lab Kata · PagedAttention 分页显存池与 Copy-on-Write (`paged-attention`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库）

## Red → Green TDD Kata 流程
1. **看红灯**：`python scripts/run-labs.py --node paged-attention --mode exercise`
2. **动手补全**：打开 `exercise.py`，独立实现 `PagedKVBlockManager` 的物理块分配/回收、`allocate_sequence`、`fork_sequence`、写时复制 `append_token` 与 `free_sequence`
3. **跑绿灯**：`python scripts/run-labs.py --node paged-attention`（验证零拷贝 Fork、局部共享块 CoW、满块零拷贝扩展与 OOM 边界）
4. **故障注入演练**：`python scripts/run-labs.py --node paged-attention --mode bugs`（复现无 CoW 兄弟分支踩踏与引用计数泄漏 OOM）
5. **参考答案**：`python scripts/run-labs.py --node paged-attention --mode solution`
