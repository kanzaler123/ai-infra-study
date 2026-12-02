"""Stage 3 Fault-Injection Drills: Static Batching Head-of-Line Blocking & Unchunked Prefill Spikes."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from solution import RequestSpec, run_continuous_batching, run_static_batching


def drill_1_static_batch_straggler_bubble() -> None:
    """Fault 1: Mixing 1 long-output request with short requests wastes >50% GPU slots in Static Batching."""
    print("=== Drill 1: 长短输出混排下 Static Batching 木桶空泡灾难 ===")
    reqs = [
        RequestSpec("short-A", 0, 16, 2),
        RequestSpec("long-B", 0, 16, 60),
        RequestSpec("short-C", 0, 16, 2),
        RequestSpec("short-D", 0, 16, 2),
    ]
    stat = run_static_batching(reqs, max_batch=2)
    cont = run_continuous_batching(reqs, max_batch=2)
    print(f"  Static Batching     : steps={stat.total_steps:>2} | util={stat.utilization*100:5.1f}% (short-A 早早吐完却霸占槽位 58 步!)")
    print(f"  Continuous Batching : steps={cont.total_steps:>2} | util={cont.utilization*100:5.1f}% (空槽即刻回填 short-C/D!)")
    assert stat.utilization < 0.60
    assert cont.utilization > stat.utilization
    assert cont.total_steps < stat.total_steps
    print("  [根治] 采用 Iteration-Level Continuous Batching，每步结束立即回收 EOS 请求槽位。\n")


def drill_2_unchunked_long_prefill_tpot_spike() -> None:
    """Fault 2: A single 8192-token prompt without Chunked Prefill causes a massive single-step token spike."""
    print("=== Drill 2: 关闭 Chunked Prefill 时长 Prompt 制造单步巨型尖刺（阻塞并发 Decode）===")
    reqs = [
        RequestSpec("dec-1", 0, 8, 20),
        RequestSpec("dec-2", 0, 8, 20),
        RequestSpec("huge-rag", 3, 8192, 4),
    ]
    unchunked = run_continuous_batching(reqs, max_batch=3, chunk_budget=None)
    chunked = run_continuous_batching(reqs, max_batch=3, chunk_budget=512)
    print(f"  无分块 Continuous : max_tokens_in_step = {unchunked.max_tokens_in_step:>5} (Decode 被单步 8192 Tok 拖垮 TPOT!)")
    print(f"  分块 Chunk=512    : max_tokens_in_step = {chunked.max_tokens_in_step:>5} (峰值下降 {unchunked.max_tokens_in_step / chunked.max_tokens_in_step:.1f}x!)")
    assert unchunked.max_tokens_in_step >= 8192
    assert chunked.max_tokens_in_step <= 514
    print("  [根治] 在调度器中设置 max_num_batched_tokens (Chunk Budget)，将长 Prefill 切块与 Decode 搭便车。\n")


if __name__ == "__main__":
    drill_1_static_batch_straggler_bubble()
    drill_2_unchunked_long_prefill_tpot_spike()
    print("All Continuous Batching fault drills completed cleanly.")
