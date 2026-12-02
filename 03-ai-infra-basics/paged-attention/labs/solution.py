"""Stage 3 Lab (Reference Solution): Mini PagedAttention BlockManager with Prefix Sharing & Copy-on-Write."""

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
        if not self.free_ids:
            raise MemoryError("KV physical block pool exhausted (trigger preemption)")
        bid = self.free_ids.pop()
        self.blocks[bid].ref_count = 1
        self.blocks[bid].tokens = []
        return bid

    def _decref(self, bid: int) -> None:
        blk = self.blocks[bid]
        blk.ref_count -= 1
        if blk.ref_count == 0:
            blk.tokens = []
            self.free_ids.append(bid)

    def allocate_sequence(self, seq_id: str, prompt_tokens: list[int]) -> list[int]:
        table: list[int] = []
        for i in range(0, len(prompt_tokens), self.block_size):
            bid = self._alloc()
            self.blocks[bid].tokens = list(prompt_tokens[i : i + self.block_size])
            table.append(bid)
        self.tables[seq_id] = table
        return list(table)

    def fork_sequence(self, src_seq_id: str, dst_seq_id: str) -> list[int]:
        """Zero-copy fork (parallel sampling / shared prefix): increment ref_count."""
        src_table = self.tables[src_seq_id]
        for bid in src_table:
            self.blocks[bid].ref_count += 1
        self.tables[dst_seq_id] = list(src_table)
        return list(src_table)

    def append_token(self, seq_id: str, token_id: int) -> int:
        table = self.tables[seq_id]
        if not table or len(self.blocks[table[-1]].tokens) == self.block_size:
            bid = self._alloc()
            self.blocks[bid].tokens.append(token_id)
            table.append(bid)
            return bid

        last_bid = table[-1]
        last_blk = self.blocks[last_bid]
        # Copy-on-Write if appending into a shared partially-filled block
        if last_blk.ref_count > 1:
            new_bid = self._alloc()
            self.blocks[new_bid].tokens = list(last_blk.tokens) + [token_id]
            self._decref(last_bid)
            table[-1] = new_bid
            self.cow_events += 1
            return new_bid

        last_blk.tokens.append(token_id)
        return last_bid

    def free_sequence(self, seq_id: str) -> None:
        for bid in self.tables.pop(seq_id, []):
            self._decref(bid)

    def read_sequence_tokens(self, seq_id: str) -> list[int]:
        out: list[int] = []
        for bid in self.tables[seq_id]:
            out.extend(self.blocks[bid].tokens)
        return out

    @property
    def used_block_count(self) -> int:
        return len(self.blocks) - len(self.free_ids)
