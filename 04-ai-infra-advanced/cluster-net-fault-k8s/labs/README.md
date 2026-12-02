# Lab Kata · Rail-Optimized 拓扑、SDC/NCCL 诊断、异步检查点与 K8s Gang 调度 (`cluster-net-fault-k8s`)

- **硬件要求**：Tier 0（纯 CPU Python 标准库，无需集群或 K8s 环境即可离线模拟万卡 Rail-Optimized 网络跳数、鲁棒 MAD GPU 故障诊断、Young-Daly 异步检查点 Goodput 建模与拓扑感知 K8s Gang 调度器）

## Red → Green TDD Kata 流程
1. **看红灯**：`python scripts/run-labs.py --node cluster-net-fault-k8s --mode exercise`
2. **动手补全**：打开 `exercise.py`，独立实现：
   - `simulate_rail_topology_comm`：精准区分机内 NVLink（0 跳）、同 Pod 同 Rail Leaf（1 跳）、同 Pod 跨 Rail Spine（3 跳）与跨 Pod Core（5 跳）的通信带宽与延迟；
   - `diagnose_cluster_faults`：基于 XID/ECC、心跳超时、中位数步时比值与鲁棒 MAD 校验和的万卡四类故障自动定责器；
   - `evaluate_async_checkpointing`：联立集群 MTBF 与 Young-Daly 公式定量对比同步存盘 vs 两阶段异步检查点的 ETTR（Goodput）；
   - `schedule_k8s_gang_jobs`：带优先级排序、单 Rail Group 优先拓扑打包与 All-or-Nothing 原子防死锁的 K8s Gang 调度器。
3. **跑绿灯**：`python scripts/run-labs.py --node cluster-net-fault-k8s`
4. **故障注入演练**：`python scripts/run-labs.py --node cluster-net-fault-k8s --mode bugs`（复现朴素逐 Pod 调度引发双 64 卡作业 100% 死锁，以及万卡同步存盘吞噬 20%+ 有效算力）
5. **参考答案**：`python scripts/run-labs.py --node cluster-net-fault-k8s --mode solution`

## 渐进式提示（卡壳时逐级展开）

<details><summary>Hint 1：概念与数据结构提示</summary>

- `simulate_rail_topology_comm` 按 4 层逻辑判定：
  1. `src_node == dst_node` $\Rightarrow$ `"intra_node_nvlink"` (`hops = 0`, 带宽 `nvlink_bw_gbs`)；
  2. `src_node // nodes_per_pod == dst_node // nodes_per_pod` 且 `src_gpu == dst_gpu` $\Rightarrow$ `"same_rail_leaf"` (`hops = 1`, 带宽 `nic_bw_gbs`)；
  3. 同 Pod 但 `src_gpu != dst_gpu` $\Rightarrow$ `"cross_rail_spine"` (`hops = 3`, 带宽 `nic_bw_gbs / spine_oversub_factor`)；
  4. 跨 Pod $\Rightarrow$ `"cross_pod_core"` (`hops = 5`, 带宽 `nic_bw_gbs / spine_oversub_factor`)。
- `diagnose_cluster_faults` 计算步时中位数与梯度校验和中位数时，**先剔除已确认硬件故障或挂死的 Rank**，避免坏卡把正常中位数带偏。

</details>

<details><summary>Hint 2：核心数学与算法思路</summary>

- `diagnose_cluster_faults` 的鲁棒 MAD 判定：
  - `med = median(vals)`，`mad = median([abs(v - med) for v in vals])`，鲁棒标准差 `sigma = 1.4826 * mad`；
  - 凡满足 `abs(v - med) > sdc_mad_thresh * max(sigma, 1e-6)` 的 Rank 标记为 `sdc_suspect_ranks`（注意：即使全部健康卡校验和完全一致使 `mad == 0`，该公式依然能精准抓出任何偏离 `> sdc_mad_thresh * 1e-6` 的静默错误卡！）。
- `evaluate_async_checkpointing`：
  - `cluster_mtbf_hours = node_mtbf_hours / num_nodes`，`tf_min = cluster_mtbf_hours * 60.0`；
  - `stall_min = (ckpt_size_gb_per_node / (storage_bw_gbs if mode == "sync" else pcie_bw_gbs)) / 60.0`；
  - `optimal_interval_min = max(math.sqrt(2.0 * stall_min * tf_min), stall_min * 2.0)`；
  - `ettr = (1.0 - stall_min / optimal_interval_min) / (1.0 + (0.5 * optimal_interval_min + recovery_minutes) / tf_min)`。
- `schedule_k8s_gang_jobs`：按 `(-priority, orig_idx)` 排序；对每个作业，先尝试在某个**单一 `rail_group`** 内的节点上能否一次性放下全部 `num_pods` 个 Pod（按剩余 GPU 从小到大优先选能塞下且最紧凑的节点做 Bin-Packing）；若无单一 `rail_group` 装得下，再在全集群尝试一次性放下全部 `num_pods`；若凑齐则原子提交扣减，否则完全回滚并记入 `pending`！

</details>

<details><summary>Hint 3：边界条件与排坑检查</summary>

- `simulate_rail_topology_comm` 字节换算：`payload_gb = payload_mb / 1024.0`，传输时间 `(payload_gb / eff_bw_gbs) * 1000.0` ms，交换机跳数开销 `(hops * switch_hop_us) / 1000.0` ms，两者相加为 `latency_ms`。
- `schedule_k8s_gang_jobs` 切忌直接就地修改传入的 `nodes` 列表里的字典，应先拷贝维护 `free_map`；且单台 8-GPU 节点可以同时容纳同一作业的多个 2-GPU 或 4-GPU Pod（只要每塞 1 个 Pod 扣减 `gpus_per_pod` 后仍 $\ge 0$）。
- `diagnose_cluster_faults` 返回的各 Rank 列表和 `cordon_nodes` 请按升序排序去重，确保结果确定性。

</details>
