#!/usr/bin/env python3
"""Progressive Integration Verifier for `projects/mini-llm-stack/`.

Dynamically inspects and optionally executes all LLM Engine Kata modules across
Stages 0B, 0C, 3, 4, and 5 inside isolated subprocesses.

Usage:
    python projects/mini-llm-stack/verify_stack.py              # Instant readiness & mastery summary
    python projects/mini-llm-stack/verify_stack.py --mode solution
    python projects/mini-llm-stack/verify_stack.py --mode exercise
    python projects/mini-llm-stack/verify_stack.py --mode bugs
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

STACK_MODULES: list[tuple[str, str, str, str]] = [
    # (layer, stage_dir, node_id, role_in_stack)
    ("L1-ModelCore", "00b-llm-from-scratch", "linalg-prob-intuition", "Matrix/Softmax/CE intuition"),
    ("L1-ModelCore", "00b-llm-from-scratch", "micrograd-autograd", "Scalar/tensor autograd engine"),
    ("L1-ModelCore", "00b-llm-from-scratch", "bpe-tokenizer", "Byte-Pair Encoding tokenizer"),
    ("L1-ModelCore", "00b-llm-from-scratch", "self-attention-rope", "Causal attention + RoPE"),
    ("L1-ModelCore", "00b-llm-from-scratch", "modern-transformer", "RMSNorm + SwiGLU + GQA block"),
    ("L1-ModelCore", "00b-llm-from-scratch", "mini-llm-train-gen", "Mini LLM train & decode loop"),
    ("L2-SysBase", "00-foundations", "cpp-memory-cache", "Cache-line & locality bench"),
    ("L2-SysBase", "00-foundations", "pytorch-internals", "Strides, CUDA timing & allocator"),
    ("L2-SysBase", "00-foundations", "pytorch-profiler", "Profiler traces & compile fusion"),
    ("L2-SysBase", "00-foundations", "torch-compile-stack", "TorchDynamo FX, Graph Break & Inductor"),
    ("L3-Serving", "03-ai-infra-basics", "gpu-architecture", "SM/Warp/SRAM/HBM hierarchy"),
    ("L3-Serving", "03-ai-infra-basics", "roofline-arithmetic", "Roofline ridge & bottleneck bound"),
    ("L3-Serving", "03-ai-infra-basics", "kv-cache-phases", "Prefill/Decode KV accounting"),
    ("L3-Serving", "03-ai-infra-basics", "paged-attention", "Paged KV BlockTable + CoW"),
    ("L3-Serving", "03-ai-infra-basics", "triton-kernels", "Fused Softmax/RMSNorm kernels"),
    ("L3-Serving", "03-ai-infra-basics", "continuous-batching", "Iteration-level batch scheduler"),
    ("L3-Serving", "03-ai-infra-basics", "vllm-sglang-lab", "Serving engine bench & CUDA Graph"),
    ("L3-Serving", "03-ai-infra-basics", "edge-llamacpp-gguf", "GGUF Q4_K/Q8_0, mmap & MoE offload"),
    ("L4-ScaleOpt", "04-ai-infra-advanced", "cuda-gemm-opt", "Tiled GEMM & Warp reduction"),
    ("L4-ScaleOpt", "04-ai-infra-advanced", "data-pipeline-stability", "Seq Packing, z-loss & Scaling Laws"),
    ("L4-ScaleOpt", "04-ai-infra-advanced", "flash-attention", "IO-aware Online Softmax attention"),
    ("L4-ScaleOpt", "04-ai-infra-advanced", "train-memory-zero", "16*Psi ledger & ZeRO sharding"),
    ("L4-ScaleOpt", "04-ai-infra-advanced", "nccl-3d-parallel", "Ring-AllReduce & 3D parallelism"),
    ("L4-ScaleOpt", "04-ai-infra-advanced", "chunked-pd-serving", "Chunked Prefill & PD disagg"),
    ("L4-ScaleOpt", "04-ai-infra-advanced", "quant-spec-decode", "Quantization & lossless spec decode"),
    ("L4-ScaleOpt", "04-ai-infra-advanced", "blackwell-cute-fp4", "CuTe Swizzle, MXFP4 & Fused Linear CE"),
    ("L4-ScaleOpt", "04-ai-infra-advanced", "moe-cp-scaling", "MoE EP All-to-All & Ring CP"),
    ("L4-ScaleOpt", "04-ai-infra-advanced", "nsys-ncu-cluster", "nsys/ncu anti-pattern diagnosis"),
    ("L4-ScaleOpt", "04-ai-infra-advanced", "cluster-net-fault-k8s", "Fat-Tree, SDC fault & K8s Gang Sched"),
    ("L4-ScaleOpt", "04-ai-infra-advanced", "cluster-routing-epd", "Prefix-Aware routing, LoRA & EPD"),
    ("L5-Converge", "05-capstone-and-internship", "agentic-prefix-kv", "Chained prefix hash & TTL cache"),
    ("L5-Converge", "05-capstone-and-internship", "constrained-decoding", "JSON FSM bitmask & Jump-Forward"),
    ("L5-Converge", "05-capstone-and-internship", "agentic-rl-infra", "Multi-turn GRPO & Obs loss mask"),
    ("L5-Converge", "05-capstone-and-internship", "infra-sys-design", "Quantitative cluster/cost sizing"),
    ("L5-Converge", "05-capstone-and-internship", "capstone-bench", "A/B ablation & regression gate"),
    ("L5-Converge", "05-capstone-and-internship", "coding-resume-mock", "Online Softmax & infra primitives"),
]


@dataclass
class ModuleStatus:
    layer: str
    stage: str
    node: str
    role: str
    exists: bool
    has_test: bool
    has_exercise: bool
    has_solution: bool
    has_bugs: bool
    learner_verified: bool
    run_verdict: str = "SKIP"
    elapsed_ms: float = 0.0


def inspect_module(layer: str, stage: str, node: str, role: str) -> ModuleStatus:
    node_dir = ROOT / stage / node
    labs_dir = node_dir / "labs"
    status_file = labs_dir / ".lab-status.json"
    learner_verified = False
    if status_file.is_file():
        try:
            data = json.loads(status_file.read_text(encoding="utf-8"))
            learner_verified = (
                data.get("mode", "exercise") == "exercise"
                and int(data.get("total", 0)) > 0
                and int(data.get("failed", 1)) == 0
            )
        except Exception:
            learner_verified = False
    return ModuleStatus(
        layer=layer,
        stage=stage,
        node=node,
        role=role,
        exists=node_dir.is_dir(),
        has_test=(labs_dir / "test_correctness.py").is_file(),
        has_exercise=(labs_dir / "exercise.py").is_file(),
        has_solution=(labs_dir / "solution.py").is_file(),
        has_bugs=(labs_dir / "bugs.py").is_file(),
        learner_verified=learner_verified,
    )


def execute_module(mod: ModuleStatus, mode: str, timeout_s: int) -> None:
    labs_dir = ROOT / mod.stage / mod.node / "labs"
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONPATH"] = str(labs_dir) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")

    t0 = time.perf_counter()
    if mode == "bugs":
        if not mod.has_bugs:
            mod.run_verdict = "NO_BUGS"
            return
        cmd = [sys.executable, str(labs_dir / "bugs.py")]
    else:
        if not mod.has_test:
            mod.run_verdict = "NO_LAB"
            return
        if mode == "solution":
            target = "solution" if mod.has_solution else ("starter" if (labs_dir / "starter.py").is_file() else "exercise")
        else:
            target = "exercise" if mod.has_exercise else "starter"
        env["LAB_TARGET"] = target
        cmd = [sys.executable, "-m", "unittest", "discover", "-s", str(labs_dir), "-p", "test_correctness.py"]

    try:
        proc = subprocess.run(
            cmd,
            cwd=str(labs_dir),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s,
        )
        mod.elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        combined = proc.stdout + "\n" + proc.stderr
        if proc.returncode == 0:
            mod.run_verdict = "PASS"
        elif "NotImplementedError" in combined:
            mod.run_verdict = "TODO"
        else:
            mod.run_verdict = "FAIL"
    except subprocess.TimeoutExpired:
        mod.elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        mod.run_verdict = "TIMEOUT"


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify mini-llm-stack progressive integration hub")
    parser.add_argument(
        "--mode",
        choices=["check", "exercise", "solution", "bugs"],
        default="check",
        help="check (inventory only, default) | exercise | solution | bugs",
    )
    parser.add_argument("--layer", help="Filter by layer prefix (e.g. L1, L3, L5)")
    parser.add_argument("--timeout", type=int, default=60, help="Per-module timeout in seconds")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    args = parser.parse_args()

    modules = [inspect_module(*spec) for spec in STACK_MODULES]
    if args.layer:
        modules = [m for m in modules if m.layer.lower().startswith(args.layer.lower())]

    if args.mode != "check":
        for m in modules:
            if m.exists:
                execute_module(m, args.mode, args.timeout)

    if args.json:
        print(json.dumps([asdict(m) for m in modules], ensure_ascii=False, indent=2))
        return 0 if all(m.run_verdict not in ("FAIL", "TIMEOUT") for m in modules) else 1

    print(f"=== mini-llm-stack Integration Hub (mode={args.mode}) ===\n")
    for m in modules:
        flags = "".join([
            "E" if m.has_exercise else "-",
            "S" if m.has_solution else "-",
            "B" if m.has_bugs else "-",
            "T" if m.has_test else "-",
        ])
        mastery = "DONE" if m.learner_verified else "todo"
        if args.mode == "check":
            state = "READY" if m.has_test else ("DOC_ONLY" if m.exists else "PENDING")
            print(f"[{state:<8}] {m.layer:<12} {m.node:<24} [{flags}] learner={mastery:<4} | {m.role}")
        else:
            print(f"[{m.run_verdict:<7}] {m.layer:<12} {m.node:<24} [{flags}] ({m.elapsed_ms:6.1f} ms) | {m.role}")

    present = sum(1 for m in modules if m.exists)
    with_lab = sum(1 for m in modules if m.has_test)
    verified = sum(1 for m in modules if m.learner_verified)
    print(f"\nSummary: {present}/{len(modules)} nodes present | {with_lab}/{len(modules)} runnable Katas | {verified}/{len(modules)} learner-verified")
    if args.mode != "check":
        passed = sum(1 for m in modules if m.run_verdict == "PASS")
        todos = sum(1 for m in modules if m.run_verdict == "TODO")
        failed = sum(1 for m in modules if m.run_verdict in ("FAIL", "TIMEOUT"))
        print(f"Run ({args.mode}): {passed} PASS | {todos} TODO | {failed} FAIL")
        return 0 if failed == 0 else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
