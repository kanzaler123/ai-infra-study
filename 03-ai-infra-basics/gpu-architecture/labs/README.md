# Lab Kata · GPU SM 占用率、128B 合并访存与分块流量模型 (`gpu-architecture`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，无需 GPU 即可精确推演硬件微架构账本）

## Red → Green TDD Kata 流程
1. **看红灯**：`python scripts/run-labs.py --node gpu-architecture --mode exercise`
2. **动手补全**：打开 `exercise.py`，独立实现：
   - `calculate_sm_occupancy`：基于寄存器 / Shared Memory / Warp / Block 上限的四木桶 Occupancy 计算器；
   - `count_warp_memory_transactions`：统计 32 线程 Warp 的 128B Cache Line 与 32B Sector 事务数及合并效率；
   - `tiling_hbm_traffic_report`：验证 $T \times T$ SRAM 分块将 GEMM 片外流量精确压缩 $T$ 倍；
   - `littles_law_bytes_in_flight`：用 Little's Law 核算打满 HBM 带宽所需的在途字节数与并发事务数。
3. **跑绿灯**：`python scripts/run-labs.py --node gpu-architecture`
4. **故障注入演练**：`python scripts/run-labs.py --node gpu-architecture --mode bugs`（复现寄存器膨胀 Occupancy 断崖与跨步访存 8× 带宽暴跌）
5. **参考答案**：`python scripts/run-labs.py --node gpu-architecture --mode solution`
