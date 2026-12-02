# Lab Kata · 虚拟内存页表、CoW 与 OOM 诊断器 (`linux-process-mem`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，Windows / Linux / macOS 全平台免 root 可跑）
- **文件清单**：
  - `exercise.py`：你的红→绿 TDD Kata 骨架（`PageTableMMU`、`compute_pss_mb`、`diagnose_oom_candidates`）
  - `solution.py`：参考实现（供 `--mode solution` 对照）
  - `test_correctness.py`：5 项自动化正确性测试（按需分页、SIGSEGV 拦截、fork CoW、PSS 对账、OOM 137 选杀）
  - `bugs.py`：故障注入演练（`DataLoader fork()` CoW 内存爆炸 + 多卡 `mmap` 误把 RSS 直接相加）

## Red → Green → Refactor 通关流程

```bash
# 1. 确认初始 RED [TODO]
python scripts/run-labs.py --node linux-process-mem

# 2. 编辑 ./labs/exercise.py，补全 PageTableMMU 与 OOM 诊断逻辑
# 3. 再次运行直到 5/5 PASS（GREEN）
python scripts/run-labs.py --node linux-process-mem

# 4. 运行故障注入演练，观察 CoW 放大 5x 与 RSS/PSS 差异
python scripts/run-labs.py --node linux-process-mem --mode bugs

# 5. 对照参考答案
python scripts/run-labs.py --node linux-process-mem --mode solution --no-record
```

## 三阶渐进提示（卡壳再点开）

<details>
<summary>提示 1：Demand Paging 与页表地址拆分</summary>

`mmap_anonymous` 只登记虚拟地址区间（`vsz_bytes` 增长），不往页表字典 `_pte` 里插记录（`rss_bytes` 保持 0）。直到 `translate(va)` 时才做 `vpn, offset = divmod(va, self.page_size)`：若 `vpn` 不在 `_pte` 中，分配一个新的物理页帧号 `pfn`，`minor_faults += 1`，物理地址为 `pfn * self.page_size + offset`。

</details>

<details>
<summary>提示 2：`fork_cow()` 如何保证父子进程共享再分裂？</summary>

父子进程需要共用同一个物理页帧号分配器（如递增计数器对象）。`fork_cow()` 时把父进程已有可写 PTE 标记 `cow = True`，子进程复制相同 `pfn` 且同样标 `cow = True`；后续读操作直接命中共享 `pfn`，首次写操作发现 `pte.cow` 时才分配全新的 `new_pfn`，并递增 `minor_faults` 与 `cow_faults`。

</details>

<details>
<summary>提示 3：Linux OOM Score 与 PSS 预算公式</summary>

- `PSS = (rss_mb - shared_mb) + shared_mb / num_sharers`；全机真实物理内存占用看 `sum(PSS)` 而非 `sum(RSS)`。
- `oom_score_adj <= -1000` 的进程免疫 OOM Killer，不应进入候选击杀榜；其余进程得分 `max(0, min(1000, round((rss_mb / total_ram_mb) * 1000) + oom_score_adj))`，超预算时杀得分最高者并返回 Linux `SIGKILL` 退出码 `137`。

</details>
