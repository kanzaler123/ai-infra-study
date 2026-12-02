"""Stage 0A · computer-bits-mem 真实生产故障演练（Fault-Injection Drill）。

运行方式：
    python scripts/run-labs.py --node computer-bits-mem --mode bugs
"""

from __future__ import annotations

import math
import struct

from solution import simulate_bf16_round


def demo_bug_1_bf16_swamping() -> None:
    print("=" * 68)
    print("[Bug 1] 大数吃小数（Swamping）：纯 BF16 累加微小梯度导致训练完全停滞")
    print("=" * 68)

    # 在 BF16 下，16.0 附近的最小步长 ULP = 16 * 2^-7 = 0.125；半步长 = 0.0625
    # 每次加上 0.01 (< 0.0625) 会被完全舍弃！
    w_bf16 = 16.0
    w_fp32 = 16.0
    grad_step = 0.01
    steps = 1000

    for _ in range(steps):
        w_bf16 = simulate_bf16_round(w_bf16 + grad_step)
        w_fp32 = w_fp32 + grad_step

    expected = 16.0 + steps * grad_step
    print(f"  初始权重 = 16.0，连续累加 {steps} 次步长 {grad_step}（理论值应为 {expected:.2f}）：")
    print(f"  [错误前] 纯 BF16 原地累加结果:    {w_bf16:.4f}  (1000 步梯度全部被吃掉，权重纹丝不动!)")
    print(f"  [修复后] FP32 Master Weight 累加: {w_fp32:.4f}  (误差 {abs(w_fp32 - expected):.2e}，再转 BF16={simulate_bf16_round(w_fp32):.4f})\n")


def demo_bug_2_fp16_overflow_vs_bf16() -> None:
    print("=" * 68)
    print("[Bug 2] FP16 上限仅 65504 导致激活/梯度上溢 inf -> NaN，BF16 轻松扛住")
    print("=" * 68)

    def to_fp16_safe(x: float) -> float:
        try:
            return struct.unpack(">e", struct.pack(">e", x))[0]
        except OverflowError:
            return math.copysign(float("inf"), x)

    raw_activation = 100_000.0
    fp16_val = to_fp16_safe(raw_activation)
    bf16_val = simulate_bf16_round(raw_activation)

    # 模拟 LayerNorm/Softmax 里的差值计算 (val - val)
    fp16_after_sub = fp16_val - fp16_val
    bf16_after_sub = bf16_val - bf16_val

    print(f"  原始激活值 = {raw_activation:,.1f}（超过 FP16 最大有限值 65,504）")
    print(f"  [错误前] 存入 FP16 -> {fp16_val} | 再做减法 (x - x) -> {fp16_after_sub} (整层变 NaN 炸毁训练!)")
    print(f"  [修复后] 存入 BF16 -> {bf16_val:,.1f} | 再做减法 (x - x) -> {bf16_after_sub:.1f} (8 位指数稳稳扛住!)")


if __name__ == "__main__":
    demo_bug_1_bf16_swamping()
    demo_bug_2_fp16_overflow_vs_bf16()
