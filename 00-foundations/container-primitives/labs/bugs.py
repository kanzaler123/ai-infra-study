"""Fault-Injection Drill for `container-primitives`.

Demonstrates two classic container sandbox misconfigurations without requiring Docker/root:
  1. Setting `--memory=128m` WITHOUT `--memory-swap=128m` (silent Swap thrashing instead of crisp 137 OOM).
  2. Running Python directly as PID 1 (ignoring SIGTERM for 10s) + naive `startswith('/workspace')` path-traversal bypass.

Run directly:
    python scripts/run-labs.py --node container-primitives --mode bugs
"""

from __future__ import annotations

from solution import CgroupEnforcer, CgroupV2Quota, PidNamespace, validate_mount_path


def drill_missing_swap_disable_and_fork_bomb() -> None:
    print("=== [Bug 1] `--memory=128m` without `--memory-swap=128m` (Swap thrashing vs clean 137) ===")
    # BUG: Docker default grants equal extra Swap when --memory-swap is omitted!
    buggy_cg = CgroupEnforcer(CgroupV2Quota(memory_max_bytes=128, memory_swap_max_bytes=128))
    res_bug = buggy_cg.allocate_memory(200)

    # FIX: memory.swap.max = 0 (--memory-swap == --memory) -> immediate clean OOM kill (137)
    fixed_cg = CgroupEnforcer(CgroupV2Quota(memory_max_bytes=128, memory_swap_max_bytes=0))
    res_fix = fixed_cg.allocate_memory(200)

    print(f"  BUGGY (swap enabled) : ok={res_bug['ok']} swapped={res_bug['swapped']} swap={buggy_cg.swap_current}MB <- host disk IO thrashed!")
    print(f"  FIXED (swap.max = 0) : ok={res_fix['ok']} exit_code={res_fix['exit_code']} ({res_fix['reason']}) <- instant local containment!\n")
    assert res_bug["ok"] and res_bug["swapped"]
    assert not res_fix["ok"] and res_fix["exit_code"] == 137


def drill_pid1_hang_and_path_traversal_bypass() -> None:
    print("=== [Bug 2] PID 1 ignoring `docker stop` SIGTERM + naive `startswith('/workspace')` bypass ===")
    ns = PidNamespace()
    ns.spawn(30001, "python-worker-as-pid1")
    buggy_stop = ns.send_signal(1, "SIGTERM", has_custom_handler=False)
    fixed_stop = ns.send_signal(1, "SIGTERM", has_custom_handler=True)  # e.g. `--init` (tini) forwards signal
    print(f"  BUGGY (no --init)    : terminated={buggy_stop['terminated']} ({buggy_stop['reason']}) -> hangs 10s until SIGKILL!")
    print(f"  FIXED (with --init)  : terminated={fixed_stop['terminated']} exit_code={fixed_stop['exit_code']} -> clean shutdown!")
    assert not buggy_stop["terminated"]
    assert fixed_stop["terminated"] and fixed_stop["exit_code"] == 143

    evil_path = "/workspace/../etc/pwned"
    naive_allowed = evil_path.startswith("/workspace")  # BUG: forgot normpath!
    fixed_check = validate_mount_path("/srv/sbx/c1", evil_path, write=True)
    print(f"  BUGGY startswith('/workspace') on {evil_path!r} -> allowed={naive_allowed} (ESCAPE!)")
    print(f"  FIXED validate_mount_path      on {evil_path!r} -> allowed={fixed_check['allowed']} ({fixed_check['error']})")
    assert naive_allowed is True
    assert fixed_check["allowed"] is False and fixed_check["errno"] == 30


if __name__ == "__main__":
    drill_missing_swap_disable_and_fork_bomb()
    drill_pid1_hang_and_path_traversal_bypass()
    print("\nAll container-primitives fault-injection drills observed and verified.")
