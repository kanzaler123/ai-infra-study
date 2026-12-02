# Lab Kata · ZigZag Ring Attention、Aux-Free 路由均衡与 MoE 带宽模型 (`moe-cp-scaling`)

- **硬件要求**：Tier 0（纯 CPU + PyTorch，离线精确复现 Ring CP 负载均衡、DeepSeek-V3 动态偏置均衡与优惠券收集者带宽稀释）

## Red → Green TDD Kata 流程
1. **看红灯**：`python scripts/run-labs.py --node moe-cp-scaling --mode exercise`
2. **动手补全**：打开 `exercise.py`，独立实现：
   - `simulate_ring_attention_cp`：对比 Contiguous（~7× 偏斜）与 ZigZag（1.00× 完美均衡）Causal Ring Attention，并与 `F.scaled_dot_product_attention` 精确数值对齐；
   - `aux_free_router_balance`：DeepSeek-V3 Auxiliary-Loss-Free 动态偏置路由均衡；
   - `moe_decode_expert_batch_model`：$B_{\text{expert}} = B_{\text{global}} K / E$ 与优惠券收集者 HBM 激活专家数模型。
3. **跑绿灯**：`python scripts/run-labs.py --node moe-cp-scaling`
4. **故障注入演练**：`python scripts/run-labs.py --node moe-cp-scaling --mode bugs`（复现 7× Causal 负载偏斜与 MoE 路由坍塌/小 Batch 稀释）
5. **参考答案**：`python scripts/run-labs.py --node moe-cp-scaling --mode solution`
