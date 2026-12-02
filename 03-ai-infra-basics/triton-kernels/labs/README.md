# Lab Kata · Block-Tiled 融合 Softmax / RMSNorm 与 HBM 流量账本 (`triton-kernels`)

- **硬件要求**：Tier 0（纯 CPU + PyTorch，零 Linux-only Triton 编译依赖；逻辑与 Triton Block-level SPMD + `mask/other` + FP32 片上累加语义 100% 同构）

## Red → Green TDD Kata 流程
1. **看红灯**：`python scripts/run-labs.py --node triton-kernels --mode exercise`
2. **动手补全**：打开 `exercise.py`，独立实现：
   - `block_tiled_fused_softmax`：支持非 2 的幂维度与多块在线归约（尾部 `-inf` 填充、FP32 内部累加）+ HBM 字节统计（验证单块 4× 流量缩减）；
   - `block_tiled_fused_rmsnorm`：分块 FP32 平方和归约（免疫 FP16 离群值平方溢出）+ HBM 字节统计（验证 >3× 流量缩减）。
3. **跑绿灯**：`python scripts/run-labs.py --node triton-kernels`
4. **故障注入演练**：`python scripts/run-labs.py --node triton-kernels --mode bugs`（复现 `other=0.0` 全负数行崩溃与 FP16 平方和 `NaN` 溢出）
5. **参考答案**：`python scripts/run-labs.py --node triton-kernels --mode solution`
