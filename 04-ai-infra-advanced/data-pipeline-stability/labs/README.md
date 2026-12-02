# Lab Kata · Sequence Packing 块对角掩码、z-loss/Spike 检测与 Chinchilla 规划 (`data-pipeline-stability`)

- **硬件要求**：Tier 0（纯 CPU + PyTorch，离线验证 Best-Fit Sequence Packing、跨文档零泄露块对角掩码、带 `ignore_index` 的 Output z-loss、因果隔离 Loss Spike 检测器与推理感知 Scaling Laws 规划器）

## Red → Green TDD Kata 流程
1. **看红灯**：`python scripts/run-labs.py --node data-pipeline-stability --mode exercise`
2. **动手补全**：打开 `exercise.py`，独立实现：
   - `pack_sequences_best_fit`：Best-Fit Decreasing 装箱，输出 `input_ids`、`doc_ids`、按文档重置的 `position_ids`、`cu_seqlens` 及 Packing/Padding 效率对比；
   - `build_block_diagonal_causal_mask`：生成严格隔离跨文档与 Padding 位置的布尔因果掩码；
   - `compute_ce_with_z_loss`：计算标准 Cross-Entropy 与辅助 Output z-loss $\lambda_z \mathbb{E}[(\log \sum e^{z})^2]$；
   - `detect_loss_spikes`：在线因果 EWMA 异常检测（严格禁止异常步与 NaN 污染运行统计量）；
   - `plan_chinchilla_compute`：求解 Chinchilla 闭式最优点 $(N_{\text{opt}}, D_{\text{opt}})$ 以及计入 `infer_tokens` 后的推理感知最优过训方案。
3. **跑绿灯**：`python scripts/run-labs.py --node data-pipeline-stability`
4. **故障注入演练**：`python scripts/run-labs.py --node data-pipeline-stability --mode bugs`（复现漏写块对角掩码引发跨文档注意力泄露，以及异常步污染均值导致漏检）
5. **参考答案**：`python scripts/run-labs.py --node data-pipeline-stability --mode solution`

## 渐进式提示（卡壳时逐级展开）

<details><summary>Hint 1：概念与数据结构提示</summary>

- `pack_sequences_best_fit` 先把超长文档截断到 `max_seq_len`，再按文档长度从大到小排序（BFD）。维护每个槽位已存文档列表和已用长度，每次挑选剩余空间 `rem >= len(doc)` 且 `rem` 最小的槽位放入；找不到就新开槽位。
- 每个槽位中，第 $k$ 篇文档的 `doc_ids` 填 `k`、`position_ids` 填 `0, 1, ..., len(d)-1`；尾部未填满的 Padding 位置 `input_ids` 填 `pad_token_id`、`doc_ids` 填 `-1`、`position_ids` 填 `0`。
- `build_block_diagonal_causal_mask` 只需三项按位与：`(j <= i) & (doc_ids[..., :, None] == doc_ids[..., None, :]) & (doc_ids[..., :, None] >= 0)`。

</details>

<details><summary>Hint 2：核心数学与算法思路</summary>

- `compute_ce_with_z_loss`：将 `logits` 展平为 `[N, V]`、`targets` 展平为 `[N]`，有效掩码 `valid = targets != ignore_index`。`ce_loss = F.cross_entropy(logits_2d, targets_1d, ignore_index=ignore_index)`；`log_z = torch.logsumexp(logits_2d[valid], dim=-1)`；`z_loss = z_loss_weight * (log_z ** 2).mean()`。
- `detect_loss_spikes`：首步用有限值初始化 `ema_mean = loss, ema_var = 1e-4`。后续每步先判定是否 `not finite`，若 `t >= warmup_steps` 再判定 `(loss - ema_mean) > spike_z_thresh * sqrt(max(ema_var, 1e-8))` 或 `grad_norm > grad_norm_thresh`。**仅在非异常步**才更新 `ema_mean` 与 `ema_var`！
- `plan_chinchilla_compute`：
  - $G = \left(\frac{\alpha A}{\beta B}\right)^{\frac{1}{\alpha + \beta}}$，$N_{\text{opt}} = G (C/6)^{\frac{\beta}{\alpha+\beta}}$，$D_{\text{opt}} = G^{-1} (C/6)^{\frac{\alpha}{\alpha+\beta}}$。
  - 当 `infer_tokens > 0` 时，固定目标损失 $L_{\text{opt}} = E + A/N_{\text{opt}}^\alpha + B/D_{\text{opt}}^\beta$。对任意候选 $N < N_{\text{opt}}$（只要满足 $L_{\text{opt}} - E - A/N^\alpha > 0$），反解出达到相同损失所需的数据量 $D(N) = \left(\frac{B}{L_{\text{opt}} - E - A/N^\alpha}\right)^{1/\beta}$，在合理区间内最小化 $6 N D(N) + 2 N D_{\text{infer}}$ 即可！

</details>

<details><summary>Hint 3：边界条件与排坑检查</summary>

- `build_block_diagonal_causal_mask` 要同时支持 1D `[L]` 和 2D `[B, L]` 两种输入形状（可用 `doc_ids.unsqueeze(-1)` 与 `doc_ids.unsqueeze(-2)` 统一广播）。
- `pack_sequences_best_fit` 若输入空文档（长度为 0）应跳过；`cu_seqlens` 每个槽位应以 `0` 开头，包含每篇真实文档的累计结束下标（不含尾部 Padding）。
- `plan_chinchilla_compute` 当 `infer_tokens == 0` 时，`inference_opt_N == N_opt`、`inference_opt_D == D_opt`、`overtrain_ratio == 1.0`。

</details>
