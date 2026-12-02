"""Stage 3 Lab (Kata Exercise): Mini PagedAttention BlockManager with Prefix Sharing & Copy-on-Write.

运行验证：
  python scripts/run-labs.py --node paged-attention --mode exercise
核对参考答案：
  python scripts/run-labs.py --node paged-attention --mode solution
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class PhysicalBlock:
    block_id: int
    ref_count: int = 0
    tokens: list[int] = field(default_factory=list)


class PagedKVBlockManager:
    def __init__(self, num_blocks: int, block_size: int = 4) -> None:
        self.block_size = block_size
        self.blocks = [PhysicalBlock(i) for i in range(num_blocks)]
        self.free_ids: list[int] = list(range(num_blocks - 1, -1, -1))
        self.tables: dict[str, list[int]] = {}
        self.cow_events = 0

    def _alloc(self) -> int:
        """Pop a free physical block id, set ref_count=1, clear tokens; raise MemoryError if empty."""
        # TODO(Kata): 空闲池为空时抛出 MemoryError，否则弹出一个物理块并将 ref_count 置 1
        raise NotImplementedError("TODO(Kata): implement PagedKVBlockManager._alloc")

    def _decref(self, bid: int) -> None:
        """Decrement ref_count of block `bid`; recycle to free_ids when ref_count reaches 0."""
        # TODO(Kata): 递减引用计数，归零时清空 tokens 并归还到 free_ids
        raise NotImplementedError("TODO(Kata): implement PagedKVBlockManager._decref")

    def allocate_sequence(self, seq_id: str, prompt_tokens: list[int]) -> list[int]:
        """Slice prompt_tokens by block_size, allocate physical blocks, store BlockTable for seq_id."""
        # TODO(Kata): 按 block_size 切分 prompt_tokens，逐块调用 _alloc() 填充并登记到 self.tables[seq_id]
        raise NotImplementedError("TODO(Kata): implement PagedKVBlockManager.allocate_sequence")

    def fork_sequence(self, src_seq_id: str, dst_seq_id: str) -> list[int]:
        """Zero-copy fork (parallel sampling / shared prefix): increment ref_count of shared blocks."""
        # TODO(Kata): 零拷贝复制逻辑页表，并为所有共享物理块递增 ref_count
        raise NotImplementedError("TODO(Kata): implement PagedKVBlockManager.fork_sequence")

    def append_token(self, seq_id: str, token_id: int) -> int:
        """Append 1 token to seq_id: allocate new block if full, or Copy-on-Write if shared (ref_count > 1)."""
        # TODO(Kata): 满块时申请新块；若末尾块 ref_count > 1 则执行 Copy-on-Write 并自增 self.cow_events
        raise NotImplementedError("TODO(Kata): implement PagedKVBlockManager.append_token")

    def free_sequence(self, seq_id: str) -> None:
        """Release all logical blocks owned by seq_id via _decref."""
        # TODO(Kata): 弹出 seq_id 的页表并逐块调用 _decref 释放引用
        raise NotImplementedError("TODO(Kata): implement PagedKVBlockManager.free_sequence")

    def read_sequence_tokens(self, seq_id: str) -> list[int]:
        """Gather logical tokens across physical blocks in seq_id's BlockTable."""
        # TODO(Kata): 按页表顺序拼接物理块中的 tokens 并返回
        raise NotImplementedError("TODO(Kata): implement PagedKVBlockManager.read_sequence_tokens")

    @property
    def used_block_count(self) -> int:
        return len(self.blocks) - len(self.free_ids)
