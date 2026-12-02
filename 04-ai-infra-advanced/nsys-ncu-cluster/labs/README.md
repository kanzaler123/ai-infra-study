# Lab Kata · Nsight Systems/Compute 四大性能反模式自动诊断诊所 (`nsys-ncu-cluster`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，无需安装 Nsight 即可掌握时间线重叠数学与 4 大性能病灶诊断规则）

## Red → Green TDD Kata 流程
1. **看红灯**：`python scripts/run-labs.py --node nsys-ncu-cluster --mode exercise`
2. **动手补全**：打开 `exercise.py`，独立实现：
   - `interval_union_duration` & `interval_overlap_duration`：精确区间并集与双指针重叠计算；
   - `diagnose_trace_antipatterns`：自动识别并定位四大经典性能反模式（`host_device_sync_stall`、`launch_bound_tiny_kernels`、`uncoalesced_hbm_low_throughput`、`unoverlapped_nccl_comm_bubble`）。
3. **跑绿灯**：`python scripts/run-labs.py --node nsys-ncu-cluster`
4. **故障注入演练**：`python scripts/run-labs.py --node nsys-ncu-cluster --mode bugs`（复现“nvidia-smi 99% 假象”与“小核气泡 + 串行 NCCL 双杀 MFU”）
5. **参考答案**：`python scripts/run-labs.py --node nsys-ncu-cluster --mode solution`
