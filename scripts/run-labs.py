#!/usr/bin/env python3
"""Unified Lab test runner for AI x Agent Infra Study Studio.

Discovers `<stage>/<node>/labs/test_correctness.py`, executes unittest suites,
and (unless `--no-record` is given) writes `labs/.lab-status.json` so Study Studio
automatically reflects verified Lab mastery evidence.
"""

from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STAGES = [
    "00-foundations",
    "01-agent-infra-basics",
    "02-agent-infra-advanced",
    "03-ai-infra-basics",
    "04-ai-infra-advanced",
    "05-capstone-and-internship",
]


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


def run_single_lab(stage: str, node: str, test_file: Path, hardware: str, record: bool) -> dict:
    lab_dir = test_file.parent
    t0 = time.perf_counter()
    old_sys_path = list(sys.path)
    sys.path.insert(0, str(lab_dir))
    # Clear cached starter module between different node labs
    for mod_name in ("starter", "benchmark", "test_correctness"):
        sys.modules.pop(mod_name, None)

    loader = unittest.TestLoader()
    suite = loader.discover(start_dir=str(lab_dir), pattern="test_correctness.py")
    buf = io.StringIO()
    runner = unittest.TextTestRunner(stream=buf, verbosity=1)
    result = runner.run(suite)
    sys.path[:] = old_sys_path
    elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)

    total = result.testsRun
    failed = len(result.failures) + len(result.errors)
    passed = max(0, total - failed)
    status = {
        "stage": stage,
        "node": node,
        "passed": passed,
        "total": total,
        "failed": failed,
        "hardware": hardware,
        "elapsedMs": elapsed_ms,
        "updatedAt": dt.datetime.now(dt.timezone.utc).isoformat(),
    }

    if record:
        (lab_dir / ".lab-status.json").write_text(
            json.dumps(status, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    return {"status": status, "output": buf.getvalue()}


def main() -> int:
    parser = argparse.ArgumentParser(description="Run AI x Agent Infra Studio Labs")
    parser.add_argument("--node", help="Run only the specified node id (e.g. roofline-arithmetic)")
    parser.add_argument("--list", action="store_true", help="List all runnable labs")
    parser.add_argument(
        "--no-record",
        action="store_true",
        help="Run tests without writing labs/.lab-status.json",
    )
    args = parser.parse_args()

    labs = discover_labs(args.node)
    if args.list:
        for stage, node, test_file in labs:
            print(f"{stage}/{node} -> {test_file.relative_to(ROOT)}")
        print(f"Total runnable labs: {len(labs)}")
        return 0

    if not labs:
        print("No matching runnable labs found.", file=sys.stderr)
        return 1

    hw = detect_hardware()
    print(f"Hardware detected: {hw} | Recording .lab-status.json: {not args.no_record}\n")

    total_passed = 0
    total_tests = 0
    any_failed = False

    for stage, node, test_file in labs:
        res = run_single_lab(stage, node, test_file, hw, record=not args.no_record)
        st = res["status"]
        total_passed += st["passed"]
        total_tests += st["total"]
        mark = "PASS" if st["failed"] == 0 and st["total"] > 0 else "FAIL"
        print(
            f"[{mark}] {stage}/{node:<24} {st['passed']}/{st['total']} tests ({st['elapsedMs']} ms)"
        )
        if mark != "PASS":
            any_failed = True
            print(res["output"])

    print(f"\nSummary: {len(labs)} labs | {total_passed}/{total_tests} tests passed")
    return 1 if any_failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
