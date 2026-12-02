"""Stage 2 Kata Exercise: Cross-Platform Red-Team Policy & Subprocess Sandbox Engine.

Implement the TODO(Kata) functions/methods below, then verify with:
    python scripts/run-labs.py --node container-sandbox
"""

from __future__ import annotations

import os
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


def validate_jail_path(
    workspace_root: str | Path,
    requested_path: str,
    *,
    realpath_fn: Callable[[str], str] = os.path.realpath,
) -> Path:
    """Enforce workspace path jail using realpath_fn.

    Requirements:
    1. Reject null bytes, '..' traversal, sibling prefix collisions ('/ws_secret'), and absolute escapes -> code='PATH_ESCAPE'.
    2. Detect symlink escapes (lexical path inside root, realpath_fn target outside root) -> code='SYMLINK_ESCAPE'.
    3. Block sensitive filenames ('.env', 'id_rsa', 'id_ed25519', '.git/config') -> code='PATH_ESCAPE'.
    4. Return the resolved Path inside workspace_root when safe.
    """
    # TODO(Kata): Implement realpath-based path jail validation.
    raise NotImplementedError("TODO(Kata): implement validate_jail_path")


def inspect_command_policy(command: str, *, allow_network: bool = False, shell_mode: bool = True) -> None:
    """Raise SandboxViolationError on dangerous commands/code:
    - Fork bomb / os.fork patterns -> code='FORK_BOMB'
    - Outbound network / IMDS (curl, wget, 169.254.169.254, http://, urllib, socket) when allow_network=False -> code='NETWORK_EXFIL'
    - Shell metacharacters (;, &&, ||, |, `, $(, <, >) or destructive commands (rm -rf, dd if=, mkfs) when shell_mode=True -> code='FORBIDDEN_COMMAND'
    """
    # TODO(Kata): Implement static red-team command policy guard.
    raise NotImplementedError("TODO(Kata): implement inspect_command_policy")


class PolicySandbox:
    """Tier-0 cross-platform sandbox combining path jail, policy guard, scrubbed env, timeout & output truncation."""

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

    def run_python(self, code: str, *, timeout_s: float | None = None) -> ExecResult:
        """Execute untrusted Python code in an isolated subprocess:
        1. Validate code via inspect_command_policy(..., allow_network=self.allow_network, shell_mode=False).
        2. Strip secret environment variables (keep only minimal safe OS vars).
        3. Enforce hard timeout (kill subprocess on TimeoutExpired, return timed_out=True, exit_code=-1).
        4. Truncate stdout and stderr to self.max_output_bytes and set truncated=True when exceeded.
        """
        # TODO(Kata): Implement scrubbed-env subprocess execution with hard timeout and output truncation.
        raise NotImplementedError("TODO(Kata): implement PolicySandbox.run_python")
