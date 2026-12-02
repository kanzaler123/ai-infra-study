"""Stage 3 Lab (Kata Exercise): Static Batching vs Iteration-Level Continuous Batching (+ Chunked Prefill).

运行验证：
  python scripts/run-labs.py --node continuous-batching --mode exercise
核对参考答案：
  python scripts/run-labs.py --node continuous-batching --mode solution
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class RequestSpec:
    req_id: str
    arrive_step: int
    prefill_tokens: int
    decode_tokens: int


@dataclass
class ScheduleReport:
    total_steps: int
    busy_slot_steps: int
    total_slot_steps: int
    max_tokens_in_step: int

    @property
    def utilization(self) -> float:
        return self.busy_slot_steps / max(1, self.total_slot_steps)


def run_static_batching(requests: list[RequestSpec], *, max_batch: int = 2) -> ScheduleReport:
    """Group requests into fixed batches of size `max_batch`; each batch runs until its longest request finishes.

    Step 0 of a batch processes each request's prefill_tokens; steps 1..r.decode_tokens process 1 decode token.
    Requests finishing early sit idle as padding bubbles until the longest request in the batch completes.
    """
    # TODO(Kata): 按 max_batch 分组执行静态批处理，统计总步数、有效槽位步数与单步最大 Token 数
    raise NotImplementedError("TODO(Kata): implement run_static_batching")


def run_continuous_batching(
    requests: list[RequestSpec],
    *,
    max_batch: int = 2,
    chunk_budget: int | None = None,
) -> ScheduleReport:
    """Iteration-level scheduler with optional Chunked Prefill token budget.

    At each step:
      1. Admit arrived unfinished requests into `active` up to `max_batch`.
      2. For each active request: if prefill remains, consume up to remaining `chunk_budget`
         (or full prefill if chunk_budget is None); else consume 1 decode token.
      3. Immediately evict requests with rem_p == 0 and rem_d == 0 so new requests can join next step.
    """
    # TODO(Kata): 实现迭代级连续批调度循环，支持按 chunk_budget 切分 Prefill 并立即释放已完成请求槽位
    raise NotImplementedError("TODO(Kata): implement run_continuous_batching")
