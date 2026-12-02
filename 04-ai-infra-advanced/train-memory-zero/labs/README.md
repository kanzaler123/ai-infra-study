# Lab Kata · 训练显存精确账本与 ZeRO-1/2/3 通信权衡 (`train-memory-zero`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ + PyTorch 复现 BF16 Swamping）

## Red → Green TDD Kata 流程
1. **看红灯**：`python scripts/run-labs.py --node train-memory-zero --mode exercise`
2. **动手补全**：打开 `exercise.py`，独立实现：
   - `static_training_memory_bytes`：精确核算 FP32 / BF16+AdamW 的 $16\Psi$（与带 FP32 梯度累积的 $18\Psi$）静态显存；
   - `transformer_activation_bytes`：核算标准 / Selective Checkpointing / Full Checkpointing 三档激活显存；
   - `zero_stage_ledger`：核算 DDP 与 ZeRO-1/2/3 的单卡静态显存与单步通信量（证明 ZeRO-1/2 零额外通信，ZeRO-3 增加 50% 通信）。
3. **跑绿灯**：`python scripts/run-labs.py --node train-memory-zero`
4. **故障注入演练**：`python scripts/run-labs.py --node train-memory-zero --mode bugs`（复现 7B 训练 14GB 显存误区与纯 BF16 权重更新吞没卡死）
5. **参考答案**：`python scripts/run-labs.py --node train-memory-zero --mode solution`
