# Lab Kata · Shared-Memory Tiled GEMM、32-Bank 冲突检测与并行树形归约 (`cuda-gemm-opt`)

- **硬件要求**：Tier 0（纯 CPU + PyTorch，零 NVCC 编译门槛即可精确验证分块 GEMM 复用倍数、32-Bank 冲突与树形归约）

## Red → Green TDD Kata 流程
1. **看红灯**：`python scripts/run-labs.py --node cuda-gemm-opt --mode exercise`
2. **动手补全**：打开 `exercise.py`，独立实现：
   - `tiled_gemm_forward`：支持任意非整除 $(M, N, K)$ 的 Shared-Memory Tiled GEMM 与全局访存复用计数；
   - `count_smem_bank_conflicts` & `analyze_smem_column_access`：验证 32-Bank 广播规则与 `tile[32][32]` (32-way) vs `tile[32][33]` (0 冲突)；
   - `parallel_tree_reduce_sum`：顺序寻址并行树形归约（$O(\log_2 N)$ 步）。
3. **跑绿灯**：`python scripts/run-labs.py --node cuda-gemm-opt`
4. **故障注入演练**：`python scripts/run-labs.py --node cuda-gemm-opt --mode bugs`（复现 32-way Bank Conflict 与分块越界脏值污染）
5. **参考答案**：`python scripts/run-labs.py --node cuda-gemm-opt --mode solution`
