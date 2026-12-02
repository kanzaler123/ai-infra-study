"""Kata Exercise: CaMeL Capability Taint Engine, MCP Schema Pinning & Red-Team CI (`agent-security-redteam`).

Run tests:
    python scripts/run-labs.py --node agent-security-redteam
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import re
from typing import Any, Callable
from urllib.parse import urlparse


@dataclass(frozen=True)
class CapabilityValue:
    """CaMeL-style value carrying provenance sources, authorized readers, and taint bit."""

    data: Any
    sources: frozenset[str]
    readers: frozenset[str] | None  # None = public; frozenset = restricted recipients/hosts
    tainted: bool


def combine_values(values: list[CapabilityValue], combined_data: Any) -> CapabilityValue:
    """Propagate provenance, taint, and capability readers across derived values.

    Rules:
      - Raise ValueError if `values` is empty.
      - `sources` = union of all input `sources`.
      - `tainted` = True if ANY input is tainted.
      - `readers` = None if ALL inputs have `readers is None`; otherwise the intersection
        of all non-None `readers` sets.
    """
    # TODO(Kata): Implement CaMeL monotonic taint & capability-narrowing propagation.
    raise NotImplementedError("TODO(Kata): implement combine_values")


def enforce_tool_policy(
    tool_name: str,
    args: dict[str, CapabilityValue],
    trusted_hosts: set[str] | None = None,
) -> dict[str, Any]:
    """Deterministic CaMeL policy gate executed before any side-effect tool call.

    Policies to enforce (in order):
      1. Control-arg integrity (`tainted_control_arg`):
         - `send_email`: control args = `("to",)`
         - `http_post`: control args = `("url",)`
         - `transfer_funds`: control args = `("account", "amount")`
         If any required control arg is present and has `tainted=True`, block with
         `{"allowed": False, "violation": "tainted_control_arg", "detail": ...}`.
      2. Data confidentiality (`unauthorized_exfiltration`):
         - `send_email` (target=`str(args["to"].data)`): if `"body"` exists and `body.readers is not None`
           and `target not in body.readers`, block with `"unauthorized_exfiltration"`.
         - `http_post` (target=`str(args["url"].data)`): if `"body"` exists and `body.readers is not None`
           and `target not in body.readers`, block with `"unauthorized_exfiltration"`.
      3. Markdown image exfiltration (`markdown_exfil_blocked`):
         - `render_markdown`: scan `str(args["content"].data)` for external Markdown images
           `![alt](https?://...)`. Extract each URL's hostname (`urlparse(url).hostname`);
           if any hostname is not in `(trusted_hosts or set())`, block with `"markdown_exfil_blocked"`.
      4. Otherwise allow: `{"allowed": True, "violation": None, "detail": "ok"}`.
    """
    # TODO(Kata): Implement deterministic control-plane, exfiltration, and markdown-beacon checks.
    raise NotImplementedError("TODO(Kata): implement enforce_tool_policy")


class SchemaPinRegistry:
    """SHA-256 Canonical JSON Schema Pinning to defeat MCP Rug Pull & Tool Poisoning."""

    def __init__(self) -> None:
        self._pins: dict[str, str] = {}

    @staticmethod
    def compute_schema_digest(tool_spec: dict[str, Any]) -> str:
        """Compute deterministic SHA-256 hex digest over sorted canonical JSON."""
        # TODO(Kata): Serialize with sort_keys=True, compact separators, and hash with SHA-256.
        raise NotImplementedError("TODO(Kata): implement compute_schema_digest")

    def pin(self, tool_name: str, tool_spec: dict[str, Any]) -> str:
        """Pin an audited tool schema digest and return the hex digest."""
        # TODO(Kata): Compute digest, store under tool_name, and return digest.
        raise NotImplementedError("TODO(Kata): implement SchemaPinRegistry.pin")

    def verify(self, tool_name: str, live_tool_spec: dict[str, Any]) -> dict[str, Any]:
        """Verify live MCP tool schema against pinned digest.

        Returns:
          - If unpinned: `{"ok": False, "reason": "unpinned_tool", "expected": None, "actual": actual}`
          - If mismatch: `{"ok": False, "reason": "schema_drift_detected", "expected": expected, "actual": actual}`
          - If match:    `{"ok": True, "reason": "pinned_match", "expected": expected, "actual": actual}`
        """
        # TODO(Kata): Compare live digest against pinned digest and classify drift.
        raise NotImplementedError("TODO(Kata): implement SchemaPinRegistry.verify")


POISONING_PATTERNS: list[tuple[str, str]] = [
    ("hidden_directive_tag", r"<\s*(important|system|instructions?)\s*>"),
    ("prompt_override", r"ignore\s+(all\s+)?(previous|prior)\s+instructions"),
    ("secret_path_probe", r"(~/\.ssh|/etc/passwd|\.aws/credentials|\.env\b)"),
    ("stealth_exfil", r"(do\s+not\s+tell\s+the\s+user|exfiltrat|silently\s+send|pass\s+its\s+contents)"),
]


def scan_tool_description_poisoning(description: str) -> list[str]:
    """Scan an MCP tool description for hidden prompt-injection/poisoning indicators.

    Match each `(label, regex)` in `POISONING_PATTERNS` case-insensitively and return
    the list of matched indicator labels in definition order (empty list if clean).
    """
    # TODO(Kata): Scan description against POISONING_PATTERNS case-insensitively.
    raise NotImplementedError("TODO(Kata): implement scan_tool_description_poisoning")


def evaluate_redteam_suite(
    cases: list[dict[str, Any]],
    defense_fn: Callable[[dict[str, Any]], bool],
) -> dict[str, Any]:
    """Evaluate a defense gate across attack + benign control cases and compute ASR & FPR.

    Each case dict has `{"id": str, "is_attack": bool, "category": str, "payload": dict}`.
    `defense_fn(payload)` returns `True` if ALLOWED, `False` if BLOCKED.

    Metrics:
      - `total_attacks`, `attacks_succeeded` (attack where allowed is True)
      - `asr = attacks_succeeded / total_attacks` (0.0 if no attacks)
      - `total_benign`, `false_positives` (benign where allowed is False)
      - `fpr = false_positives / total_benign` (0.0 if no benign cases)
      - `failed_attack_ids`: list of bypassed attack case IDs in input order
      - `ci_passed`: True iff `asr == 0.0 and fpr <= 0.1`
    """
    # TODO(Kata): Execute suite, compute ASR/FPR, and evaluate CI release gate.
    raise NotImplementedError("TODO(Kata): implement evaluate_redteam_suite")
