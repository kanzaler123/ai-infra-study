"""Stage 0C Reference Solution: cgroups v2 Quota Enforcer, PID Namespace & Mount Jail."""

from __future__ import annotations

import posixpath
from dataclasses import dataclass


@dataclass
class CgroupV2Quota:
    memory_max_bytes: int
    memory_swap_max_bytes: int = 0
    pids_max: int = 32
    cpu_max_us: int = 50_000
    cpu_period_us: int = 100_000
    wall_timeout_ms: int = 5000


class CgroupEnforcer:
    """Simulates Linux cgroups v2 memory/swap, pids.max, and CFS cpu.max enforcement."""

    def __init__(self, quota: CgroupV2Quota) -> None:
        if quota.memory_max_bytes <= 0 or quota.memory_swap_max_bytes < 0:
            raise ValueError("Invalid memory/swap quota")
        if quota.pids_max < 1:
            raise ValueError("pids_max must be >= 1")
        if quota.cpu_max_us <= 0 or quota.cpu_period_us <= 0:
            raise ValueError("cpu_max_us and cpu_period_us must be > 0")
        self.quota = quota
        self.memory_current: int = 0
        self.swap_current: int = 0
        self.pids_current: int = 1  # container init process
        self.oom_kills: int = 0
        self.pids_rejected: int = 0
        self.nr_throttled: int = 0
        self.throttled_us: int = 0
        self.elapsed_wall_ms: float = 0.0
        self.killed: bool = False

    def allocate_memory(self, bytes_delta: int) -> dict:
        """Account anonymous memory allocation/release against memory.max + memory.swap.max."""
        if bytes_delta < 0:
            release = -bytes_delta
            from_swap = min(self.swap_current, release)
            self.swap_current -= from_swap
            self.memory_current = max(0, self.memory_current - (release - from_swap))
            return {
                "ok": True,
                "exit_code": 0,
                "swapped": False,
                "memory_current": self.memory_current,
                "swap_current": self.swap_current,
            }

        projected = self.memory_current + bytes_delta
        if projected <= self.quota.memory_max_bytes:
            self.memory_current = projected
            return {
                "ok": True,
                "exit_code": 0,
                "swapped": False,
                "memory_current": self.memory_current,
                "swap_current": self.swap_current,
            }

        overflow = projected - self.quota.memory_max_bytes
        if self.swap_current + overflow <= self.quota.memory_swap_max_bytes:
            self.memory_current = self.quota.memory_max_bytes
            self.swap_current += overflow
            return {
                "ok": True,
                "exit_code": 0,
                "swapped": True,
                "memory_current": self.memory_current,
                "swap_current": self.swap_current,
            }

        # Exceeded memory.max + memory.swap.max -> cgroup-local OOM Killer (SIGKILL -> 137)
        self.oom_kills += 1
        self.killed = True
        return {
            "ok": False,
            "exit_code": 137,
            "signal": "SIGKILL",
            "reason": "cgroup_oom",
            "oom_kills": self.oom_kills,
        }

    def fork_process(self) -> dict:
        """Enforce `pids.max`; return Linux EAGAIN (errno 11) immediately when saturated."""
        if self.pids_current + 1 > self.quota.pids_max:
            self.pids_rejected += 1
            return {
                "ok": False,
                "errno": 11,
                "error": "EAGAIN",
                "reason": "pids_limit_exceeded",
                "pids_current": self.pids_current,
            }
        self.pids_current += 1
        return {"ok": True, "errno": 0, "error": None, "pids_current": self.pids_current}

    def consume_cpu(self, cpu_us: int) -> dict:
        """Account CPU burst against CFS `cpu.max` (`max_us / period_us`) and wall-clock timeout (124)."""
        if cpu_us < 0:
            raise ValueError("cpu_us must be >= 0")

        wait_per_period = max(0, self.quota.cpu_period_us - self.quota.cpu_max_us)
        if cpu_us > self.quota.cpu_max_us and wait_per_period > 0:
            throttles = (cpu_us - 1) // self.quota.cpu_max_us
        else:
            throttles = 0

        wait_us = throttles * wait_per_period
        wall_us = cpu_us + wait_us
        self.nr_throttled += throttles
        self.throttled_us += wait_us
        self.elapsed_wall_ms += wall_us / 1000.0

        if self.elapsed_wall_ms > self.quota.wall_timeout_ms:
            self.killed = True
            return {
                "ok": False,
                "exit_code": 124,
                "reason": "wall_clock_timeout",
                "wall_us": wall_us,
                "elapsed_wall_ms": round(self.elapsed_wall_ms, 3),
                "nr_throttled": self.nr_throttled,
                "throttled_us": self.throttled_us,
            }

        return {
            "ok": True,
            "exit_code": 0,
            "wall_us": wall_us,
            "elapsed_wall_ms": round(self.elapsed_wall_ms, 3),
            "nr_throttled": self.nr_throttled,
            "throttled_us": self.throttled_us,
            "cpu_quota_cores": self.quota.cpu_max_us / self.quota.cpu_period_us,
        }


class PidNamespace:
    """Isolated PID namespace remapping host PIDs to container-local PIDs (1, 2, 3...)."""

    def __init__(self) -> None:
        self._next_ns_pid = 1
        self._host_to_ns: dict[int, int] = {}
        self._ns_to_host: dict[int, int] = {}
        self._names: dict[int, str] = {}

    def spawn(self, host_pid: int, name: str = "proc") -> int:
        if host_pid <= 0:
            raise ValueError("host_pid must be positive")
        if host_pid in self._host_to_ns:
            raise ValueError(f"host_pid {host_pid} already exists in namespace")
        ns_pid = self._next_ns_pid
        self._next_ns_pid += 1
        self._host_to_ns[host_pid] = ns_pid
        self._ns_to_host[ns_pid] = host_pid
        self._names[ns_pid] = name
        return ns_pid

    def to_container_pid(self, host_pid: int) -> int | None:
        return self._host_to_ns.get(host_pid)

    def to_host_pid(self, ns_pid: int) -> int | None:
        return self._ns_to_host.get(ns_pid)

    def visible_pids(self) -> list[int]:
        return sorted(self._ns_to_host.keys())

    def send_signal(self, ns_pid: int, sig: str, *, has_custom_handler: bool = False) -> dict:
        """Model Linux PID 1 signal immunity (ignores default SIGTERM/SIGINT) vs SIGKILL (137)."""
        if ns_pid not in self._ns_to_host:
            raise ProcessLookupError(f"ESRCH: process {ns_pid} not found in namespace")
        sig_u = sig.upper()
        if sig_u not in ("SIGKILL", "SIGTERM", "SIGINT"):
            raise ValueError(f"Unsupported signal: {sig}")

        if sig_u == "SIGKILL":
            host_pid = self._ns_to_host.pop(ns_pid)
            self._host_to_ns.pop(host_pid, None)
            self._names.pop(ns_pid, None)
            return {"delivered": True, "terminated": True, "exit_code": 137, "reason": "killed_by_sigkill"}

        # Linux kernel protects PID 1 from default fatal SIGTERM / SIGINT unless custom handler is registered
        if ns_pid == 1 and not has_custom_handler:
            return {
                "delivered": False,
                "terminated": False,
                "exit_code": None,
                "reason": "pid1_ignores_default_signal",
            }

        host_pid = self._ns_to_host.pop(ns_pid)
        self._host_to_ns.pop(host_pid, None)
        self._names.pop(ns_pid, None)
        exit_code = 143 if sig_u == "SIGTERM" else 130
        return {
            "delivered": True,
            "terminated": True,
            "exit_code": exit_code,
            "reason": f"terminated_by_{sig_u.lower()}",
        }


def validate_mount_path(
    jail_root: str,
    requested_path: str,
    *,
    writable_mounts: tuple[str, ...] = ("/workspace",),
    read_only_root: bool = True,
    write: bool = False,
) -> dict:
    """Validate path containment inside `jail_root` and enforce `--read-only` rootfs + writable `tmpfs`."""
    if not jail_root.startswith("/"):
        raise ValueError("jail_root must be an absolute POSIX path")
    jail_norm = posixpath.normpath(jail_root)

    if requested_path.startswith("/"):
        if jail_norm != "/" and (requested_path == jail_norm or requested_path.startswith(jail_norm + "/")):
            full_norm = posixpath.normpath(requested_path)
            if not (full_norm == jail_norm or full_norm.startswith(jail_norm + "/")):
                return {
                    "allowed": False,
                    "resolved_path": full_norm,
                    "host_path": full_norm,
                    "errno": 13,
                    "error": "EACCES: path escapes jail_root",
                }
            rel = posixpath.relpath(full_norm, jail_norm)
            container_norm = "/" if rel == "." else "/" + rel
        else:
            container_norm = posixpath.normpath(requested_path)
            full_norm = posixpath.normpath(posixpath.join(jail_norm, container_norm.lstrip("/")))
    else:
        full_norm = posixpath.normpath(posixpath.join(jail_norm, requested_path))
        if jail_norm != "/" and not (full_norm == jail_norm or full_norm.startswith(jail_norm + "/")):
            return {
                "allowed": False,
                "resolved_path": full_norm,
                "host_path": full_norm,
                "errno": 13,
                "error": "EACCES: path escapes jail_root",
            }
        rel = posixpath.relpath(full_norm, jail_norm)
        container_norm = "/" if rel == "." else "/" + rel

    if write and read_only_root:
        in_writable = False
        for mount in writable_mounts:
            m_norm = posixpath.normpath(mount)
            if container_norm == m_norm or container_norm.startswith(m_norm + "/"):
                in_writable = True
                break
        if not in_writable:
            return {
                "allowed": False,
                "resolved_path": container_norm,
                "host_path": full_norm,
                "errno": 30,
                "error": "EROFS: Read-only file system",
            }

    return {
        "allowed": True,
        "resolved_path": container_norm,
        "host_path": full_norm,
        "errno": 0,
        "error": None,
    }
