#!/usr/bin/env python3
"""Progressive Integration Verifier for `projects/mini-agent-os/`.

Dynamically inspects and optionally executes all Agent Runtime OS Kata modules
across Stages 0A, 0C, 1, 2, and 5 inside isolated subprocesses.

Usage:
    python projects/mini-agent-os/verify_os.py              # Instant readiness & mastery summary
    python projects/mini-agent-os/verify_os.py --mode solution
    python projects/mini-agent-os/verify_os.py --mode exercise
    python projects/mini-agent-os/verify_os.py --mode bugs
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

OS_MODULES: list[tuple[str, str, str, str]] = [
    # (layer, stage_dir, node_id, role_in_os)
    ("L0-ZeroEng", "00a-zero-foundations", "shell-git-uv", "Shell, Git & uv reproducible env"),
    ("L0-ZeroEng", "00a-zero-foundations", "python-core-eng", "Typed Python engineering core"),
    ("L0-ZeroEng", "00a-zero-foundations", "computer-bits-mem", "Bits, encoding & memory basics"),
    ("L0-ZeroEng", "00a-zero-foundations", "http-json-api", "HTTP/JSON API client discipline"),
    ("L0-ZeroEng", "00a-zero-foundations", "cpu-gpu-mental", "CPU control vs GPU compute split"),
    ("L0-ZeroEng", "00a-zero-foundations", "testing-debugging", "Red->Green TDD & root-cause debug"),
    ("L1-Kernel", "00-foundations", "python-asyncio", "Bounded async tasks & cancel safety"),
    ("L1-Kernel", "00-foundations", "network-sse-rpc", "SSE streaming & JSON-RPC 2.0 framing"),
    ("L1-Kernel", "00-foundations", "linux-process-mem", "Process signals, PGID kill & OOM"),
    ("L1-Kernel", "00-foundations", "container-primitives", "Namespaces & cgroups limits"),
    ("L2-Harness", "01-agent-infra-basics", "agent-loop-fsm", "Explicit ReAct FSM & loop guard"),
    ("L2-Harness", "01-agent-infra-basics", "structured-tool-call", "Parallel tool call & schema retry"),
    ("L2-Harness", "01-agent-infra-basics", "codeact-agent-paradigm", "AST-sandboxed CodeAct executor"),
    ("L2-Harness", "01-agent-infra-basics", "context-compiler", "Append-only context & token budget"),
    ("L2-Harness", "01-agent-infra-basics", "mcp-protocol", "MCP stdio JSON-RPC client/server"),
    ("L2-Harness", "01-agent-infra-basics", "tool-gateway", "Risk tiering, rate limit & breaker"),
    ("L2-Harness", "01-agent-infra-basics", "hybrid-memory", "FTS5 + vector + RRF memory store"),
    ("L2-Harness", "01-agent-infra-basics", "minimal-harness", "End-to-end minimal Agent harness"),
    ("L3-Runtime", "02-agent-infra-advanced", "durable-execution", "WAL checkpoint & idempotent resume"),
    ("L3-Runtime", "02-agent-infra-advanced", "multi-agent-orch", "Supervisor-Worker fan-out/fan-in"),
    ("L3-Runtime", "02-agent-infra-advanced", "a2a-interop-protocol", "A2A Agent Card & async Task FSM"),
    ("L3-Runtime", "02-agent-infra-advanced", "otel-tracing", "OTel GenAI spans & cost waterfall"),
    ("L3-Runtime", "02-agent-infra-advanced", "container-sandbox", "Hardened sandbox & egress defense"),
    ("L3-Runtime", "02-agent-infra-advanced", "microvm-warmpool", "Warm pool & snapshot isolation"),
    ("L3-Runtime", "02-agent-infra-advanced", "browser-computer-use", "AXTree compressor & browser pool"),
    ("L3-Runtime", "02-agent-infra-advanced", "trajectory-replay", "Deterministic offline mock replay"),
    ("L3-Runtime", "02-agent-infra-advanced", "eval-harness-ci", "pass@1 / pass^k regression gate"),
    ("L3-Runtime", "02-agent-infra-advanced", "agent-security-redteam", "CaMeL taint guard & red-team eval"),
    ("L4-Converge", "05-capstone-and-internship", "agentic-prefix-kv", "Multi-turn KV TTL & prefix hit"),
    ("L4-Converge", "05-capstone-and-internship", "constrained-decoding", "Zero-retry JSON FSM decoding"),
    ("L4-Converge", "05-capstone-and-internship", "agentic-rl-infra", "Sandbox-verified multi-turn GRPO"),
    ("L4-Converge", "05-capstone-and-internship", "capstone-build", "Prefix router + JSON guard gateway"),
    ("L4-Converge", "05-capstone-and-internship", "infra-sys-design", "Little's Law & capacity sizing"),
    ("L4-Converge", "05-capstone-and-internship", "agent-prod-flywheel", "Canary, Shadow Replay & data flywheel"),
    ("L4-Converge", "05-capstone-and-internship", "capstone-bench", "A/B ablation & quality CI gate"),
    ("L4-Converge", "05-capstone-and-internship", "coding-resume-mock", "Token bucket & bounded retry core"),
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
    parser = argparse.ArgumentParser(description="Verify mini-agent-os progressive integration hub")
    parser.add_argument(
        "--mode",
        choices=["check", "exercise", "solution", "bugs"],
        default="check",
        help="check (inventory only, default) | exercise | solution | bugs",
    )
    parser.add_argument("--layer", help="Filter by layer prefix (e.g. L0, L2, L4)")
    parser.add_argument("--timeout", type=int, default=60, help="Per-module timeout in seconds")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    args = parser.parse_args()

    modules = [inspect_module(*spec) for spec in OS_MODULES]
    if args.layer:
        modules = [m for m in modules if m.layer.lower().startswith(args.layer.lower())]

    if args.mode != "check":
        for m in modules:
            if m.exists:
                execute_module(m, args.mode, args.timeout)

    if args.json:
        print(json.dumps([asdict(m) for m in modules], ensure_ascii=False, indent=2))
        return 0 if all(m.run_verdict not in ("FAIL", "TIMEOUT") for m in modules) else 1

    print(f"=== mini-agent-os Integration Hub (mode={args.mode}) ===\n")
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
            print(f"[{state:<8}] {m.layer:<11} {m.node:<24} [{flags}] learner={mastery:<4} | {m.role}")
        else:
            print(f"[{m.run_verdict:<7}] {m.layer:<11} {m.node:<24} [{flags}] ({m.elapsed_ms:6.1f} ms) | {m.role}")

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
