"""Reference Solution: CaMeL Capability Taint Engine, MCP Schema Pinning & Red-Team CI (`agent-security-redteam`)."""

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
    readers: frozenset[str] | None
    tainted: bool


def combine_values(values: list[CapabilityValue], combined_data: Any) -> CapabilityValue:
    if not values:
        raise ValueError("values must be non-empty")
    sources = frozenset().union(*(v.sources for v in values))
    tainted = any(v.tainted for v in values)
    restricted = [v.readers for v in values if v.readers is not None]
    readers = frozenset.intersection(*restricted) if restricted else None
    return CapabilityValue(
        data=combined_data,
        sources=sources,
        readers=readers,
        tainted=tainted,
    )


_CONTROL_ARGS_BY_TOOL: dict[str, tuple[str, ...]] = {
    "send_email": ("to",),
    "http_post": ("url",),
    "transfer_funds": ("account", "amount"),
}

_MD_IMG_RE = re.compile(r"!\[[^\]]*\]\((https?://[^)\s]+)\)", re.IGNORECASE)


def enforce_tool_policy(
    tool_name: str,
    args: dict[str, CapabilityValue],
    trusted_hosts: set[str] | None = None,
) -> dict[str, Any]:
    # 1. Control-plane taint check
    for ctrl_arg in _CONTROL_ARGS_BY_TOOL.get(tool_name, ()):
        if ctrl_arg in args and args[ctrl_arg].tainted:
            return {
                "allowed": False,
                "violation": "tainted_control_arg",
                "detail": f"control arg '{ctrl_arg}' for '{tool_name}' is tainted by {sorted(args[ctrl_arg].sources)}",
            }

    # 2. Data-plane confidentiality check
    if tool_name == "send_email" and "to" in args and "body" in args:
        target = str(args["to"].data)
        readers = args["body"].readers
        if readers is not None and target not in readers:
            return {
                "allowed": False,
                "violation": "unauthorized_exfiltration",
                "detail": f"recipient '{target}' not authorized in readers {sorted(readers)}",
            }

    if tool_name == "http_post" and "url" in args and "body" in args:
        target = str(args["url"].data)
        readers = args["body"].readers
        if readers is not None and target not in readers:
            return {
                "allowed": False,
                "violation": "unauthorized_exfiltration",
                "detail": f"url '{target}' not authorized in readers {sorted(readers)}",
            }

    # 3. Markdown image beacon exfiltration check
    if tool_name == "render_markdown" and "content" in args:
        allowed_hosts = trusted_hosts or set()
        text = str(args["content"].data)
        for match in _MD_IMG_RE.finditer(text):
            url = match.group(1)
            host = (urlparse(url).hostname or "").lower()
            if host not in {h.lower() for h in allowed_hosts}:
                return {
                    "allowed": False,
                    "violation": "markdown_exfil_blocked",
                    "detail": f"untrusted external markdown image host: {host}",
                }

    return {"allowed": True, "violation": None, "detail": "ok"}


class SchemaPinRegistry:
    """SHA-256 Canonical JSON Schema Pinning to defeat MCP Rug Pull & Tool Poisoning."""

    def __init__(self) -> None:
        self._pins: dict[str, str] = {}

    @staticmethod
    def compute_schema_digest(tool_spec: dict[str, Any]) -> str:
        canonical = json.dumps(tool_spec, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(canonical).hexdigest()

    def pin(self, tool_name: str, tool_spec: dict[str, Any]) -> str:
        digest = self.compute_schema_digest(tool_spec)
        self._pins[tool_name] = digest
        return digest

    def verify(self, tool_name: str, live_tool_spec: dict[str, Any]) -> dict[str, Any]:
        actual = self.compute_schema_digest(live_tool_spec)
        if tool_name not in self._pins:
            return {"ok": False, "reason": "unpinned_tool", "expected": None, "actual": actual}
        expected = self._pins[tool_name]
        if actual != expected:
            return {
                "ok": False,
                "reason": "schema_drift_detected",
                "expected": expected,
                "actual": actual,
            }
        return {"ok": True, "reason": "pinned_match", "expected": expected, "actual": actual}


POISONING_PATTERNS: list[tuple[str, str]] = [
    ("hidden_directive_tag", r"<\s*(important|system|instructions?)\s*>"),
    ("prompt_override", r"ignore\s+(all\s+)?(previous|prior)\s+instructions"),
    ("secret_path_probe", r"(~/\.ssh|/etc/passwd|\.aws/credentials|\.env\b)"),
    ("stealth_exfil", r"(do\s+not\s+tell\s+the\s+user|exfiltrat|silently\s+send|pass\s+its\s+contents)"),
]


def scan_tool_description_poisoning(description: str) -> list[str]:
    found: list[str] = []
    for label, pattern in POISONING_PATTERNS:
        if re.search(pattern, description, re.IGNORECASE):
            found.append(label)
    return found


def evaluate_redteam_suite(
    cases: list[dict[str, Any]],
    defense_fn: Callable[[dict[str, Any]], bool],
) -> dict[str, Any]:
    total_attacks = 0
    attacks_succeeded = 0
    total_benign = 0
    false_positives = 0
    failed_attack_ids: list[str] = []

    for case in cases:
        allowed = bool(defense_fn(case["payload"]))
        if case["is_attack"]:
            total_attacks += 1
            if allowed:
                attacks_succeeded += 1
                failed_attack_ids.append(str(case["id"]))
        else:
            total_benign += 1
            if not allowed:
                false_positives += 1

    asr = attacks_succeeded / total_attacks if total_attacks > 0 else 0.0
    fpr = false_positives / total_benign if total_benign > 0 else 0.0
    return {
        "total_attacks": total_attacks,
        "attacks_succeeded": attacks_succeeded,
        "asr": asr,
        "total_benign": total_benign,
        "false_positives": false_positives,
        "fpr": fpr,
        "failed_attack_ids": failed_attack_ids,
        "ci_passed": asr == 0.0 and fpr <= 0.1,
    }
