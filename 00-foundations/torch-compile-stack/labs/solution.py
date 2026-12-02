"""Reference Solution: torch.compile Stack Diagnostics & Fusion Analyzer (`torch-compile-stack`)."""

from __future__ import annotations

from typing import Any, Callable
import torch
import torch.nn as nn


def inspect_dynamo_graph_breaks(fn: Callable[..., Any], *args: Any) -> dict[str, Any]:
    torch._dynamo.reset()
    exp = torch._dynamo.explain(fn)(*args)
    reasons = [getattr(r, "reason", str(r)) for r in exp.break_reasons]
    return {
        "graph_count": int(exp.graph_count),
        "graph_break_count": int(exp.graph_break_count),
        "op_count": int(exp.op_count),
        "break_reasons": reasons,
        "is_fullgraph": int(exp.graph_break_count) == 0 and int(exp.graph_count) == 1,
    }


def capture_fx_op_sequence(module: nn.Module) -> list[dict[str, Any]]:
    gm = torch.fx.symbolic_trace(module)
    nodes: list[dict[str, Any]] = []
    for node in gm.graph.nodes:
        if node.op in ("placeholder", "output"):
            continue
        nodes.append(
            {
                "name": str(node.name),
                "op": str(node.op),
                "target": str(node.target),
                "num_inputs": len(node.all_input_nodes),
            }
        )
    return nodes


def estimate_hbm_traffic(
    chain_ops: list[dict[str, Any]],
    num_elements: int,
    dtype_bytes: int = 2,
    initial_inputs: int = 1,
) -> dict[str, Any]:
    if not chain_ops or num_elements <= 0 or dtype_bytes <= 0:
        raise ValueError("chain_ops must be non-empty and num_elements/dtype_bytes must be > 0")

    tensor_bytes = num_elements * dtype_bytes

    eager_transfers = 0
    for idx, op in enumerate(chain_ops):
        in_reads = initial_inputs if idx == 0 else 1
        extra = int(op.get("extra_reads", 0))
        eager_transfers += in_reads + extra + 1

    # Partition into maximal contiguous fusible groups; non-fusible ops are standalone barriers
    groups: list[tuple[int, list[dict[str, Any]]]] = []
    idx = 0
    while idx < len(chain_ops):
        if not bool(chain_ops[idx].get("fusible", True)):
            groups.append((idx, [chain_ops[idx]]))
            idx += 1
        else:
            start = idx
            run: list[dict[str, Any]] = []
            while idx < len(chain_ops) and bool(chain_ops[idx].get("fusible", True)):
                run.append(chain_ops[idx])
                idx += 1
            groups.append((start, run))

    fused_transfers = 0
    for start, run in groups:
        in_reads = initial_inputs if start == 0 else 1
        extra_sum = sum(int(op.get("extra_reads", 0)) for op in run)
        fused_transfers += in_reads + extra_sum + 1

    eager_bytes = eager_transfers * tensor_bytes
    fused_bytes = fused_transfers * tensor_bytes
    return {
        "eager_bytes": eager_bytes,
        "fused_bytes": fused_bytes,
        "saved_bytes": eager_bytes - fused_bytes,
        "traffic_reduction_ratio": eager_bytes / fused_bytes,
        "fused_kernel_count": len(groups),
    }


def detect_recompilation_thrash(
    shape_trace: list[tuple[int, ...]],
    dynamic_dims: set[int] | None = None,
) -> dict[str, Any]:
    dyn = dynamic_dims or set()
    seen: set[tuple[Any, ...]] = set()
    recompiled_steps: list[int] = []
    cache_hits = 0

    for step, shape in enumerate(shape_trace):
        guard_key = tuple(
            "SymInt" if (dim_idx in dyn and dim >= 2) else dim
            for dim_idx, dim in enumerate(shape)
        )
        if guard_key in seen:
            cache_hits += 1
        else:
            seen.add(guard_key)
            recompiled_steps.append(step)

    return {
        "compile_count": len(recompiled_steps),
        "cache_hits": cache_hits,
        "unique_guard_keys": len(seen),
        "recompiled_steps": recompiled_steps,
    }


def plan_min_cut_rematerialization(
    ops: list[dict[str, Any]],
    memory_budget_bytes: int,
) -> dict[str, Any]:
    saved_bytes = sum(int(op["activation_bytes"]) for op in ops)
    cheap_candidates = [op for op in ops if bool(op.get("is_cheap_pointwise", False))]
    cheap_candidates.sort(
        key=lambda op: (float(op["recompute_cost"]) / max(1, int(op["activation_bytes"])), str(op["name"]))
    )

    recomputed_names: list[str] = []
    recomputed_set: set[str] = set()
    recompute_cost_total = 0.0

    for op in cheap_candidates:
        if saved_bytes <= memory_budget_bytes:
            break
        name = str(op["name"])
        saved_bytes -= int(op["activation_bytes"])
        recompute_cost_total += float(op["recompute_cost"])
        recomputed_names.append(name)
        recomputed_set.add(name)

    saved_ops = [str(op["name"]) for op in ops if str(op["name"]) not in recomputed_set]
    return {
        "saved_ops": saved_ops,
        "recomputed_ops": recomputed_names,
        "saved_bytes": saved_bytes,
        "recompute_cost_total": round(recompute_cost_total, 6),
        "within_budget": saved_bytes <= memory_budget_bytes,
    }
