# Lab Kata · Ring-AllReduce 步进仿真与 Megatron TP 精确等价 (`nccl-3d-parallel`)

- **硬件要求**：Tier 0（纯 CPU + PyTorch，进程内确定性仿真，无需多卡或 Gloo 端口即可精确验证前反向数值对齐）

## Red → Green TDD Kata 流程
1. **看红灯**：`python scripts/run-labs.py --node nccl-3d-parallel --mode exercise`
2. **动手补全**：打开 `exercise.py`，独立实现：
   - `ring_allreduce_simulate`：两阶段 Scatter-Reduce + AllGather 仿真，验证 N 卡精确求和与单卡发送字节 $2\frac{N-1}{N}\Psi$；
   - `ring_allreduce_time_s`：$\alpha$-$\beta$ 通信耗时公式；
   - `megatron_tp_mlp_forward`：列切 `w1` → 本地 `GeLU`（零通信）→ 行切 `w2` → 单次 Ring-AllReduce，前反向梯度与单卡完全等价。
3. **跑绿灯**：`python scripts/run-labs.py --node nccl-3d-parallel`
4. **故障注入演练**：`python scripts/run-labs.py --node nccl-3d-parallel --mode bugs`（复现先行切再过 GeLU 数学崩塌与 PCIe/大环延迟悬崖）
5. **参考答案**：`python scripts/run-labs.py --node nccl-3d-parallel --mode solution`
