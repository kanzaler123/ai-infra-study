"""Stage 3 Lab (Reference Solution): Static Batching vs Iteration-Level Continuous Batching (+ Chunked Prefill)."""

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
    total_steps = 0
    busy = 0
    max_tok = 0
    for i in range(0, len(requests), max_batch):
        batch = requests[i : i + max_batch]
        batch_len = max(1 + r.decode_tokens for r in batch)
        total_steps += batch_len
        for step in range(batch_len):
            step_tok = 0
            for r in batch:
                if step == 0:
                    busy += 1
                    step_tok += r.prefill_tokens
                elif step <= r.decode_tokens:
                    busy += 1
                    step_tok += 1
            max_tok = max(max_tok, step_tok)
    return ScheduleReport(total_steps, busy, total_steps * max_batch, max_tok)


def run_continuous_batching(
    requests: list[RequestSpec],
    *,
    max_batch: int = 2,
    chunk_budget: int | None = None,
) -> ScheduleReport:
    pending = [
        {"spec": r, "rem_p": r.prefill_tokens, "rem_d": r.decode_tokens, "done": False}
        for r in requests
    ]
    active: list[dict] = []
    step = 0
    busy = 0
    max_tok = 0

    while any(not item["done"] for item in pending):
        for item in pending:
            if not item["done"] and item["spec"].arrive_step <= step and item not in active and len(active) < max_batch:
                active.append(item)

        if not active:
            step += 1
            continue

        budget = chunk_budget if chunk_budget is not None else 10**9
        step_tok = 0
        for item in active:
            if item["rem_p"] > 0:
                take = min(item["rem_p"], max(1, budget)) if chunk_budget is not None else item["rem_p"]
                item["rem_p"] -= take
                budget = max(0, budget - take)
                step_tok += take
                busy += 1
            elif item["rem_d"] > 0:
                item["rem_d"] -= 1
                step_tok += 1
                busy += 1

        max_tok = max(max_tok, step_tok)
        for item in list(active):
            if item["rem_p"] == 0 and item["rem_d"] == 0:
                item["done"] = True
                active.remove(item)
        step += 1

    return ScheduleReport(step, busy, step * max_batch, max_tok)
