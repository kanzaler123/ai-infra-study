# Lab Kata · 64B 缓存行模拟器、分块 GEMM 与伪共享检测 (`cpp-memory-cache`)

- **硬件要求**：Tier 0（纯 Python，零 C++ 编译器依赖，Windows / Linux / macOS 全平台秒跑）
- **文件清单**：
  - `exercise.py`：你的红→绿 TDD Kata 骨架（`compute_row_major_strides`、`CacheLineSimulator`、`simulate_gemm_cache`、`detect_false_sharing`）
  - `solution.py`：参考实现（供 `--mode solution` 对照）
  - `test_correctness.py`：5 项自动化正确性测试（步长公式、LRU 64B 缓存行、行/列遍历悬崖、GEMM 分块、伪共享检测）
  - `bugs.py`：故障注入演练（2 的幂次步长组相联冲突失效 + 多核伪共享碰撞）

## Red → Green → Refactor 通关流程

```bash
# 1. 确认初始 RED [TODO]
python scripts/run-labs.py --node cpp-memory-cache

# 2. 编辑 ./labs/exercise.py，补全 64B 缓存行与分块模拟器
# 3. 再次运行直到 5/5 PASS（GREEN）
python scripts/run-labs.py --node cpp-memory-cache

# 4. 运行故障注入演练，观察 2 的幂次冲突失效与伪共享
python scripts/run-labs.py --node cpp-memory-cache --mode bugs

# 5. 对照参考答案
python scripts/run-labs.py --node cpp-memory-cache --mode solution --no-record
```

## 三阶渐进提示（卡壳再点开）

<details>
<summary>提示 1：组相联缓存的地址拆解（Line / Set / Tag）</summary>

给定字节地址 `byte_addr`：
```python
line_addr = byte_addr // self.line_size_bytes
set_idx = line_addr % self.num_sets
tag = line_addr // self.num_sets
```
每个 Set 用一个 `collections.OrderedDict` 即可 O(1) 实现 LRU：命中时 `cache_set.move_to_end(tag)`，满载驱逐时 `cache_set.popitem(last=False)`。

</details>

<details>
<summary>提示 2：为什么 `ikj` 与 `tiled` 的缓存失效远低于 `ijk`？</summary>

- `ijk` 内层沿 `k` 扫 `B[k, j]`，每次跨过一整行 `n * 4` 字节；
- `ikj` 把 `A[i, k]` 提到外层寄存器，内层沿 `j` 同步顺序扫描 `B[k, j]` 与 `C[i, j]`（双双步长 1，64B 缓存行利用率 100%）；
- `tiled` 外加 `(ii, kk, jj)` 三层步进 `block_size` 的分块循环，让小块长期留在有限容量 L1 中反复复用，不再在行尾被踢出。

</details>

<details>
<summary>提示 3：跨缓存行字段的伪共享判定</summary>

一个起始偏移 `offset`、长度 `size` 的字段可能横跨多条缓存行，其覆盖区间为 `range(offset // L, (offset + size - 1) // L + 1)`。按 `line_idx` 聚合所有触及该行的字段名，每条行内任意两两有序组合 `(a, b, line_idx)`（`a < b`）即为一处伪共享冲突。

</details>
