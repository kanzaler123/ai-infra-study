#!/usr/bin/env python3
"""Unified Subprocess-Isolated Lab Runner for AI x Agent Infra Study Studio 2.0.

Supports three verification modes:
  - exercise (default): runs `test_correctness.py` against the learner's `exercise.py`
    (falls back to `starter.py` for legacy labs) and writes `labs/.lab-status.json`.
  - solution: verifies the bundled reference `solution.py` passes 100% of tests
    (never writes `.lab-status.json` so mastery requires the learner's own code).
  - bugs: runs fault-injection drills in `bugs.py` (when present) to observe
    real production failure modes.

Each lab executes inside an isolated child Python subprocess with timeout protection,
preventing sys.modules cross-contamination, deadlocks, or OOM cascades.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STAGES = [
    "00a-zero-foundations",
    "00b-llm-from-scratch",
    "00-foundations",
    "01-agent-infra-basics",
    "02-agent-infra-advanced",
    "03-ai-infra-basics",
    "04-ai-infra-advanced",
    "05-capstone-and-internship",
]

TEST_COUNT_RE = re.compile(r"Ran\s+(\d+)\s+tests?\s+in", re.I)
FAIL_RE = re.compile(r"failures=(\d+)")
ERR_RE = re.compile(r"errors=(\d+)")
SKIP_RE = re.compile(r"skipped=(\d+)")


def detect_hardware() -> str:
    try:
        import torch  # type: ignore

        if torch.cuda.is_available():
            return f"cuda:{torch.cuda.get_device_name(0)}"
    except Exception:
        pass
    return "cpu"


def discover_labs(filter_node: str | None = None) -> list[tuple[str, str, Path]]:
    found: list[tuple[str, str, Path]] = []
    for stage in STAGES:
        stage_dir = ROOT / stage
        if not stage_dir.is_dir():
            continue
        for node_dir in sorted(stage_dir.iterdir()):
            if not node_dir.is_dir() or node_dir.name.startswith("."):
                continue
            if filter_node and node_dir.name != filter_node:
                continue
            test_file = node_dir / "labs" / "test_correctness.py"
            if test_file.is_file():
                found.append((stage, node_dir.name, test_file))
    return found


def resolve_target_module(lab_dir: Path, mode: str) -> str:
    if mode == "solution":
        if (lab_dir / "solution.py").is_file():
            return "solution"
        if (lab_dir / "starter.py").is_file():
            return "starter"
        return "exercise"
    if (lab_dir / "exercise.py").is_file():
        return "exercise"
    if (lab_dir / "starter.py").is_file():
        return "starter"
    return "exercise"


def parse_unittest_summary(stderr_text: str, returncode: int) -> tuple[int, int, int]:
    total = 0
    m = TEST_COUNT_RE.search(stderr_text)
    if m:
        total = int(m.group(1))
    failures = int(FAIL_RE.search(stderr_text).group(1)) if FAIL_RE.search(stderr_text) else 0
    errors = int(ERR_RE.search(stderr_text).group(1)) if ERR_RE.search(stderr_text) else 0
    skipped = int(SKIP_RE.search(stderr_text).group(1)) if SKIP_RE.search(stderr_text) else 0
    failed = failures + errors
    if returncode != 0 and failed == 0:
        # Import error or crash before unittest completed
        failed = max(1, total)
        total = max(1, total)
    passed = max(0, total - failed - skipped)
    return passed, total, failed


def run_single_lab(
    stage: str,
    node: str,
    test_file: Path,
    hardware: str,
    *,
    mode: str = "exercise",
    record: bool = True,
    timeout_s: int = 60,
) -> dict:
    lab_dir = test_file.parent
    t0 = time.perf_counter()

    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"

    if mode == "bugs":
        bugs_file = lab_dir / "bugs.py"
        if not bugs_file.is_file():
            return {
                "status": {
                    "stage": stage,
                    "node": node,
                    "mode": "bugs",
                    "passed": 0,
                    "total": 0,
                    "failed": 0,
                    "skipped": True,
                    "hardware": hardware,
                    "elapsedMs": 0.0,
                    "updatedAt": dt.datetime.now(dt.timezone.utc).isoformat(),
                },
                "output": "No bugs.py fault-injection drill in this node.",
            }
        cmd = [sys.executable, str(bugs_file)]
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(lab_dir),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_s,
            )
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
            combined = (proc.stdout + ("\n" + proc.stderr if proc.stderr else "")).strip()
            ok = proc.returncode == 0
            return {
                "status": {
                    "stage": stage,
                    "node": node,
                    "mode": "bugs",
                    "passed": 1 if ok else 0,
                    "total": 1,
                    "failed": 0 if ok else 1,
                    "hardware": hardware,
                    "elapsedMs": elapsed_ms,
                    "updatedAt": dt.datetime.now(dt.timezone.utc).isoformat(),
                },
                "output": combined,
            }
        except subprocess.TimeoutExpired as exc:
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
            return {
                "status": {
                    "stage": stage,
                    "node": node,
                    "mode": "bugs",
                    "passed": 0,
                    "total": 1,
                    "failed": 1,
                    "hardware": hardware,
                    "elapsedMs": elapsed_ms,
                    "updatedAt": dt.datetime.now(dt.timezone.utc).isoformat(),
                },
                "output": f"TimeoutExpired after {timeout_s}s: {exc}",
            }

    target_mod = resolve_target_module(lab_dir, mode)
    env["LAB_TARGET"] = target_mod
    env["PYTHONPATH"] = str(lab_dir) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")

    cmd = [
        sys.executable,
        "-m",
        "unittest",
        "discover",
        "-s",
        str(lab_dir),
        "-p",
        "test_correctness.py",
        "-v",
    ]
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(lab_dir),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s,
        )
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
        combined = (proc.stdout + ("\n" + proc.stderr if proc.stderr else "")).strip()
        passed, total, failed = parse_unittest_summary(proc.stderr or combined, proc.returncode)
        timed_out = False
    except subprocess.TimeoutExpired:
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
        combined = f"FAIL: Lab timed out after {timeout_s}s (possible infinite loop or deadlock)."
        passed, total, failed = 0, 1, 1
        timed_out = True

    is_todo_stub = "NotImplementedError" in combined
    status = {
        "stage": stage,
        "node": node,
        "mode": mode,
        "target": target_mod,
        "passed": passed,
        "total": total,
        "failed": failed,
        "todoStub": is_todo_stub,
        "timedOut": timed_out,
        "hardware": hardware,
        "elapsedMs": elapsed_ms,
        "updatedAt": dt.datetime.now(dt.timezone.utc).isoformat(),
    }

    # Only record verified mastery evidence when testing the learner's own exercise
    if record and mode == "exercise":
        (lab_dir / ".lab-status.json").write_text(
            json.dumps(status, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    return {"status": status, "output": combined}


def main() -> int:
    parser = argparse.ArgumentParser(description="Run AI x Agent Infra Studio 2.0 Labs (Isolated Subprocess)")
    parser.add_argument("--node", help="Run only the specified node id (e.g. roofline-arithmetic)")
    parser.add_argument("--stage", help="Run all labs in a specific stage directory")
    parser.add_argument(
        "--mode",
        choices=["exercise", "solution", "bugs"],
        default="exercise",
        help="Target to verify: exercise (default learner kata), solution (reference CI), or bugs (fault drills)",
    )
    parser.add_argument("--list", action="store_true", help="List all runnable labs")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output")
    parser.add_argument("--timeout", type=int, default=60, help="Per-lab subprocess timeout in seconds")
    parser.add_argument(
        "--no-record",
        action="store_true",
        help="Run tests without writing labs/.lab-status.json",
    )
    args = parser.parse_args()

    labs = discover_labs(args.node)
    if args.stage:
        labs = [item for item in labs if item[0] == args.stage]

    if args.list:
        if args.json:
            print(
                json.dumps(
                    [
                        {
                            "stage": s,
                            "node": n,
                            "test": str(tf.relative_to(ROOT)),
                            "hasExercise": (tf.parent / "exercise.py").is_file(),
                            "hasSolution": (tf.parent / "solution.py").is_file(),
                            "hasBugs": (tf.parent / "bugs.py").is_file(),
                        }
                        for s, n, tf in labs
                    ],
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 0
        for stage, node, test_file in labs:
            d = test_file.parent
            flags = [
                f
                for f, ok in [
                    ("exercise", (d / "exercise.py").is_file()),
                    ("solution", (d / "solution.py").is_file()),
                    ("bugs", (d / "bugs.py").is_file()),
                ]
                if ok
            ]
            print(f"{stage}/{node:<24} [{', '.join(flags)}] -> {test_file.relative_to(ROOT)}")
        print(f"Total runnable labs: {len(labs)}")
        return 0

    if not labs:
        msg = "No matching runnable labs found."
        if args.json:
            print(json.dumps({"ok": False, "error": msg, "results": []}, ensure_ascii=False))
        else:
            print(msg, file=sys.stderr)
        return 1

    hw = detect_hardware()
    record = (not args.no_record) and (args.mode == "exercise")
    if not args.json:
        print(
            f"Mode: {args.mode} | Hardware: {hw} | Isolated subprocesses | Recording .lab-status.json: {record}\n"
        )

    total_passed = 0
    total_tests = 0
    any_failed = False
    results = []

    for stage, node, test_file in labs:
        res = run_single_lab(
            stage,
            node,
            test_file,
            hw,
            mode=args.mode,
            record=record,
            timeout_s=args.timeout,
        )
        results.append(res)
        st = res["status"]
        if st.get("skipped"):
            if not args.json:
                print(f"[SKIP] {stage}/{node:<24} (no bugs.py)")
            continue
        total_passed += st["passed"]
        total_tests += st["total"]
        mark = "PASS" if st["failed"] == 0 and st["total"] > 0 else ("TODO" if st.get("todoStub") else "FAIL")
        if mark != "PASS":
            any_failed = True
        if not args.json:
            print(
                f"[{mark}] {stage}/{node:<24} {st['passed']}/{st['total']} tests ({st['elapsedMs']} ms)"
            )
            if mark != "PASS" and args.node:
                print(res["output"])

    if args.json:
        print(
            json.dumps(
                {
                    "ok": not any_failed,
                    "mode": args.mode,
                    "hardware": hw,
                    "labsCount": len(labs),
                    "totalPassed": total_passed,
                    "totalTests": total_tests,
                    "results": results,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0 if not any_failed else 1

    print(f"\nSummary ({args.mode}): {len(labs)} labs | {total_passed}/{total_tests} tests passed")
    return 1 if any_failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
