"""Stage 3 Fault-Injection Drills: PagedAttention Memory Corruption & Leak Failures."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from solution import PagedKVBlockManager


def drill_1_missing_cow_corrupts_sibling_beam() -> None:
    """Fault 1: Appending to a shared block without Copy-on-Write silently corrupts sibling sequences."""
    print("=== Drill 1: 忘记 Copy-on-Write 导致并行采样/Beam Search 兄弟分支互相踩踏 ===")
    mgr = PagedKVBlockManager(num_blocks=8, block_size=4)
    mgr.allocate_sequence("beam_A", [10, 11, 12, 13, 14, 15])
    mgr.fork_sequence("beam_A", "beam_B")

    # Simulate a buggy append that writes directly into the shared last block without checking ref_count > 1
    shared_bid = mgr.tables["beam_B"][-1]
    assert mgr.blocks[shared_bid].ref_count == 2
    mgr.blocks[shared_bid].tokens.append(999)  # BUG: in-place mutation of shared physical block!

    tokens_a = mgr.read_sequence_tokens("beam_A")
    tokens_b = mgr.read_sequence_tokens("beam_B")
    print(f"  [Buggy 无 CoW] beam_A 竟凭空长出 beam_B 的 token 999: {tokens_a}")
    assert 999 in tokens_a and tokens_a == tokens_b

    # Contrast with healthy CoW
    healthy = PagedKVBlockManager(num_blocks=8, block_size=4)
    healthy.allocate_sequence("beam_A", [10, 11, 12, 13, 14, 15])
    healthy.fork_sequence("beam_A", "beam_B")
    healthy.append_token("beam_B", 999)
    print(f"  [健康 CoW]     beam_A={healthy.read_sequence_tokens('beam_A')} | beam_B={healthy.read_sequence_tokens('beam_B')} (cow_events={healthy.cow_events})")
    assert healthy.read_sequence_tokens("beam_A") == [10, 11, 12, 13, 14, 15]
    assert healthy.cow_events == 1
    print("  [根治] 写入任何物理块前必须检查 ref_count > 1，触发新块分配 + 数据拷贝 + 旧块 decref。\n")


def drill_2_refcount_leak_exhausts_pool() -> None:
    """Fault 2: Failing to decref forked blocks on free/preemption leaks GPU KV blocks until OOM."""
    print("=== Drill 2: 释放/抢占请求时漏掉引用计数递减导致显存池缓慢泄漏至 OOM ===")
    mgr = PagedKVBlockManager(num_blocks=4, block_size=4)
    mgr.allocate_sequence("sys", [1, 2, 3, 4])
    mgr.fork_sequence("sys", "req1")
    # BUG: drop table entry without calling _decref -> shared block ref_count stays stuck at 2 forever!
    mgr.tables.pop("req1")
    mgr.free_sequence("sys")  # Decrements ref_count from 2 -> 1, block NEVER returns to free pool!

    leaked_blocks = mgr.used_block_count
    print(f"  所有请求逻辑上已结束，但仍占用物理块数 = {leaked_blocks} (预期应为 0 -> 永久泄漏!)")
    assert leaked_blocks == 1
    try:
        mgr.allocate_sequence("new_req", list(range(16)))  # Needs all 4 blocks
        raise AssertionError("Should have hit MemoryError due to 1 leaked block!")
    except MemoryError as exc:
        print(f"  新请求申请 4 块时触发 OOM: {exc}")
    print("  [根治] 所有异常退出、超时取消、Preemption 抢占路径都必须走统一的 finally free_sequence()。\n")


if __name__ == "__main__":
    drill_1_missing_cow_corrupts_sibling_beam()
    drill_2_refcount_leak_exhausts_pool()
    print("All PagedAttention fault drills completed cleanly.")
