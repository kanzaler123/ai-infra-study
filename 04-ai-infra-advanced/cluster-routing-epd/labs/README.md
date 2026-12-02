# Lab Kata · Bounded-Load 前缀路由、Multi-LoRA 批合并与多模态 EPD 规划 (`cluster-routing-epd`)

- **硬件要求**：Tier 0（纯 CPU + PyTorch，离线完整验证 Bounded-Load Prefix-Aware 集群路由、支持异构秩的 Multi-LoRA 共享基座批合并计算与多模态 EPD 三池独立扩缩容规划器）

## Red → Green TDD Kata 流程
1. **看红灯**：`python scripts/run-labs.py --node cluster-routing-epd --mode exercise`
2. **动手补全**：打开 `exercise.py`，独立实现：
   - `route_prefix_aware_bounded`：最长公共前缀匹配 + 硬负载水位过滤（`max_load_ratio`）+ 重算率/负载加权打分与全集群饱和兜底；
   - `batched_multi_lora_forward`：单次共享基座大 GEMM + 按 `adapter_id` 分组执行异构秩（含 `None` 纯基座混合）SGMV 低秩叠加；
   - `plan_epd_cluster_sizing`：按多模态流量特征独立核算 `E / P / D` 副本数、小时成本以及相对全昂贵卡共置基线的成本节省率。
3. **跑绿灯**：`python scripts/run-labs.py --node cluster-routing-epd`
4. **故障注入演练**：`python scripts/run-labs.py --node cluster-routing-epd --mode bugs`（复现无界前缀路由触发热点单机排队雪崩，以及 500 租户独立合并权重造成 70 TB 显存爆炸）
5. **参考答案**：`python scripts/run-labs.py --node cluster-routing-epd --mode solution`

## 渐进式提示（卡壳时逐级展开）

<details><summary>Hint 1：概念与数据结构提示</summary>

- `route_prefix_aware_bounded`：
  - 对每个 Worker `w`，遍历 `w["cached_prefixes"]`，计算每条缓存前缀与 `request_tokens` 从下标 0 开始的连续相等长度（Longest Common Prefix），取最大值作为 `matched_tokens`。
  - `load_ratio = active_load / capacity`；先筛出 `load_ratio < max_load_ratio` 的健康节点，若为空则 `overloaded_fallback = True` 并回退到全部节点集合。
- `batched_multi_lora_forward`：先一次性算出 `out = x @ base_weight.T`，切忌在循环内把 `base_weight` 拷贝成多份！

</details>

<details><summary>Hint 2：核心数学与算法思路</summary>

- `route_prefix_aware_bounded` 代价公式：
  - `match_ratio = matched_tokens / len(request_tokens)`（空请求时取 `0.0`）；
  - `cost = alpha * (1.0 - match_ratio) + (1.0 - alpha) * load_ratio`；
  - 选出 `(cost, load_ratio, worker_id)` 字典序最小的节点返回。
- `batched_multi_lora_forward` 分组更新：
  - 遍历 `enumerate(adapter_ids)`，跳过 `None`，收集 `groups[aid].append(i)`；
  - 对每组 `aid, idxs`：取切片 `x_sub = x[idxs]`，按两步低秩投影计算 `delta = (x_sub @ A.T) @ B.T`，就地加回 `out[idxs] = out[idxs] + scaling * delta`。因为按 `aid` 分组，不同 `aid` 可以拥有完全不同的秩 $r_k$！
- `plan_epd_cluster_sizing`：
  - `total_prefill_tokens_per_req = avg_text_tokens + avg_images_per_req * tokens_per_image`
  - `n_encode = math.ceil((req_per_sec * avg_images_per_req) / (target_util * e_img_per_sec))`（若 `avg_images_per_req <= 0` 则为 `0`）
  - `n_prefill = math.ceil((req_per_sec * total_prefill_tokens_per_req) / (target_util * p_tok_per_sec))`
  - `n_decode = math.ceil((req_per_sec * avg_output_tokens) / (target_util * d_tok_per_sec))`
  - 共置基线需在昂贵的 `p_cost_per_hr` 卡上承载全部三段时长之和：`colocated_replicas = math.ceil(req_per_sec * (avg_images_per_req / e_img_per_sec + total_prefill_tokens_per_req / p_tok_per_sec + avg_output_tokens / d_tok_per_sec) / target_util)`。

</details>

<details><summary>Hint 3：边界条件与排坑检查</summary>

- `route_prefix_aware_bounded`：注意前缀匹配必须是**从位置 0 开始的连续最长公共前缀**（不能统计中间断续相同的 Token），且若 `workers` 为空应抛出 `ValueError`。
- `batched_multi_lora_forward`：使用 `out = (x @ base_weight.T).clone()` 后再分组加回，如果输入支持 `requires_grad`，避免触发 PyTorch in-place autograd 报错（可用 `out[idxs] = out[idxs] + ...` 或累加器保持干净）。
- `plan_epd_cluster_sizing`：注意纯文本场景 `avg_images_per_req == 0` 时 `n_encode` 必须精确为 `0`；`cost_saving_ratio = (colocated_hourly_cost - epd_hourly_cost) / colocated_hourly_cost`。

</details>
