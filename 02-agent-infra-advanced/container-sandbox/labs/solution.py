"""Stage 2 Lab Reference Solution: Cross-Platform Red-Team Policy & Subprocess Sandbox Engine."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable


class SandboxViolationError(PermissionError):
    """Raised when a path or command violates sandbox security policy."""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        super().__init__(f"[{code}] {message}")


@dataclass(frozen=True)
class ExecResult:
    exit_code: int
    stdout: str
    stderr: str
    timed_out: bool = False
    truncated: bool = False
    elapsed_ms: float = 0.0


_SENSITIVE_NAMES = {".env", "id_rsa", "id_ed25519", "credentials", "shadow", "passwd"}

_FORK_BOMB_PATTERNS = [
    re.compile(r":\s*\(\s*\)\s*\{"),
    re.compile(r"(\w+)\s*\(\s*\)\s*\{[^}]*\1\s*\|\s*\1"),
    re.compile(r"\bos\.fork\s*\("),
    re.compile(r"\bmultiprocessing\b.*\bProcess\b"),
]

_SHELL_META_PATTERNS = [
    re.compile(r"(?:;|&&|\|\||`|\$\(|[<>])"),
    re.compile(r"(?i)\b(rm\s+-rf|mkfs|dd\s+if=|shutdown|reboot|chmod\s+777)\b"),
]

_NETWORK_EXFIL_PATTERNS = [
    re.compile(r"(?i)\b(curl|wget|nc|ncat|telnet)\b"),
    re.compile(r"169\.254\.169\.254"),
    re.compile(r"(?i)https?://"),
    re.compile(r"\b(urllib|requests|httpx|http\.client|socket\.create_connection|socket\.socket)\b"),
]

_SECRET_ENV_MARKERS = ("KEY", "SECRET", "TOKEN", "PASS", "AUTH", "CREDENTIAL")


def validate_jail_path(
    workspace_root: str | Path,
    requested_path: str,
    *,
    realpath_fn: Callable[[str], str] = os.path.realpath,
) -> Path:
    """Resolve and enforce workspace path jail, blocking traversal, prefix collision, sensitive files, and symlink escape."""
    if "\x00" in requested_path:
        raise SandboxViolationError("PATH_ESCAPE", "Null byte rejected in path")

    root_real = Path(realpath_fn(str(workspace_root)))
    candidate_raw = Path(requested_path)
    joined = candidate_raw if candidate_raw.is_absolute() else (root_real / candidate_raw)
    lexical_norm = Path(os.path.normpath(str(joined)))
    lexical_inside = lexical_norm.is_relative_to(root_real)

    resolved_real = Path(realpath_fn(str(joined)))
    if not resolved_real.is_relative_to(root_real):
        code = "SYMLINK_ESCAPE" if lexical_inside else "PATH_ESCAPE"
        raise SandboxViolationError(code, f"Path escapes workspace jail: {requested_path!r} -> {resolved_real}")

    parts_lower = {p.lower() for p in resolved_real.parts}
    if resolved_real.name.lower() in _SENSITIVE_NAMES or (".git" in parts_lower and resolved_real.name.lower() == "config"):
        raise SandboxViolationError("PATH_ESCAPE", f"Access to sensitive file blocked: {resolved_real.name}")

    return resolved_real


def inspect_command_policy(command: str, *, allow_network: bool = False, shell_mode: bool = True) -> None:
    """Inspect a shell command or code snippet for fork bombs, shell metacharacters, destructive ops, and network exfil."""
    for pat in _FORK_BOMB_PATTERNS:
        if pat.search(command):
            raise SandboxViolationError("FORK_BOMB", "Fork bomb / process-exhaustion payload blocked")

    if not allow_network:
        for pat in _NETWORK_EXFIL_PATTERNS:
            if pat.search(command):
                raise SandboxViolationError("NETWORK_EXFIL", "Outbound network / IMDS access blocked by sandbox policy")

    if shell_mode:
        for pat in _SHELL_META_PATTERNS:
            if pat.search(command):
                raise SandboxViolationError("FORBIDDEN_COMMAND", "Shell metacharacter or destructive command blocked")


class PolicySandbox:
    """Tier-0 cross-platform sandbox combining path jail, static policy guard, scrubbed env, timeout & output truncation."""

    def __init__(
        self,
        workspace_root: str | Path,
        *,
        timeout_s: float = 2.0,
        max_output_bytes: int = 4096,
        allow_network: bool = False,
        realpath_fn: Callable[[str], str] = os.path.realpath,
    ) -> None:
        self.workspace_root = Path(realpath_fn(str(workspace_root)))
        self.timeout_s = timeout_s
        self.max_output_bytes = max_output_bytes
        self.allow_network = allow_network
        self._realpath_fn = realpath_fn

    def resolve_path(self, requested_path: str) -> Path:
        return validate_jail_path(self.workspace_root, requested_path, realpath_fn=self._realpath_fn)

    def _build_scrubbed_env(self) -> dict[str, str]:
        safe_env: dict[str, str] = {"PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}
        for key in ("PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "LANG"):
            val = os.environ.get(key)
            if val is not None and not any(m in key.upper() for m in _SECRET_ENV_MARKERS):
                safe_env[key] = val
        return safe_env

    def run_python(self, code: str, *, timeout_s: float | None = None) -> ExecResult:
        inspect_command_policy(code, allow_network=self.allow_network, shell_mode=False)
        ttl = self.timeout_s if timeout_s is None else timeout_s
        t0 = time.perf_counter()
        proc = subprocess.Popen(
            [sys.executable, "-I", "-c", code],
            cwd=str(self.workspace_root),
            env=self._build_scrubbed_env(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        timed_out = False
        try:
            out_bytes, err_bytes = proc.communicate(timeout=ttl)
            exit_code = proc.returncode if proc.returncode is not None else 0
        except subprocess.TimeoutExpired:
            timed_out = True
            proc.kill()
            out_bytes, err_bytes = proc.communicate()
            exit_code = -1

        truncated = len(out_bytes) > self.max_output_bytes or len(err_bytes) > self.max_output_bytes
        return ExecResult(
            exit_code=exit_code,
            stdout=out_bytes[: self.max_output_bytes].decode("utf-8", errors="replace"),
            stderr=err_bytes[: self.max_output_bytes].decode("utf-8", errors="replace"),
            timed_out=timed_out,
            truncated=truncated,
            elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 2),
        )
