# Lab · PagedAttention 分页显存池与 Copy-on-Write (`paged-attention`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库）
- **运行验证**：`python scripts/run-labs.py --node paged-attention`

## 实验目标
1. 实现物理块池、每请求逻辑 `BlockTable` 与引用计数回收。
2. 验证 `fork_sequence` 零拷贝共享物理块，且写入共享末尾块时正确触发 Copy-on-Write，互不污染。
3. 验证释放单条分支后共享前缀块安全存活、全部释放后零显存泄漏。
