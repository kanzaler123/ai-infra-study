"""Reference Solution: Accessibility Tree Compressor, Grounding Verifier & Browser Session Pool (`browser-computer-use`)."""

from __future__ import annotations

import math
from typing import Any

INTERACTIVE_ROLES: set[str] = {
    "button",
    "link",
    "textbox",
    "checkbox",
    "combobox",
    "menuitem",
    "tab",
    "option",
}


def compress_accessibility_tree(
    root: dict[str, Any],
    viewport: tuple[int, int],
) -> dict[str, Any]:
    vw, vh = viewport
    elements: list[dict[str, Any]] = []
    lines: list[str] = []
    total_raw = 0

    def dfs(node: dict[str, Any], parent_visible: bool) -> None:
        nonlocal total_raw
        total_raw += 1
        eff_visible = parent_visible and bool(node.get("visible", True))
        bbox = node.get("bbox", [0, 0, 0, 0])
        x, y, w, h = float(bbox[0]), float(bbox[1]), float(bbox[2]), float(bbox[3])

        if eff_visible and w > 0 and h > 0:
            in_viewport = (x + w > 0) and (y + h > 0) and (x < vw) and (y < vh)
            role = str(node.get("role", ""))
            if in_viewport and role in INTERACTIVE_ROLES:
                idx = len(elements)
                name = str(node.get("name", "")).strip()
                cx, cy = x + w / 2.0, y + h / 2.0
                elements.append(
                    {
                        "index": idx,
                        "role": role,
                        "name": name,
                        "bbox": [x, y, w, h],
                        "center": (cx, cy),
                    }
                )
                lines.append(f"[{idx}] {role} '{name}' @({cx:.0f}, {cy:.0f})")

        for child in node.get("children", []):
            dfs(child, eff_visible)

    dfs(root, True)
    kept_count = len(elements)
    return {
        "elements": elements,
        "lines": lines,
        "total_raw_nodes": total_raw,
        "kept_count": kept_count,
        "compression_ratio": 1.0 - (kept_count / max(1, total_raw)),
    }


def map_normalized_to_css_coords(
    norm_x: float,
    norm_y: float,
    viewport: tuple[int, int],
    dpr: float = 1.0,
    space: str = "css",
) -> tuple[float, float]:
    vw, vh = viewport
    if not (0.0 <= norm_x <= 1000.0 and 0.0 <= norm_y <= 1000.0):
        raise ValueError("normalized coordinates must be within [0, 1000]")
    if vw <= 0 or vh <= 0 or dpr <= 0:
        raise ValueError("viewport dimensions and dpr must be > 0")
    if space not in {"css", "physical"}:
        raise ValueError(f"unsupported coordinate space: {space}")

    css_x = (norm_x / 1000.0) * vw
    css_y = (norm_y / 1000.0) * vh
    if space == "physical":
        return (css_x * dpr, css_y * dpr)
    return (css_x, css_y)


def verify_click_grounding(
    target_elem: dict[str, Any],
    click_xy: tuple[float, float],
    latest_elements: list[dict[str, Any]],
    max_drift_px: float = 15.0,
) -> dict[str, Any]:
    t_role = target_elem["role"]
    t_name = target_elem["name"]
    ox, oy = target_elem["center"]

    candidates = [
        el for el in latest_elements if el["role"] == t_role and el["name"] == t_name
    ]
    if not candidates:
        return {"ok": False, "reason": "stale_element_missing", "drift_px": float("inf")}

    best = min(
        candidates,
        key=lambda el: math.hypot(el["center"][0] - ox, el["center"][1] - oy),
    )
    drift_px = math.hypot(best["center"][0] - ox, best["center"][1] - oy)
    if drift_px > max_drift_px:
        return {"ok": False, "reason": "element_drifted", "drift_px": drift_px}

    x, y, w, h = best["bbox"]
    cx, cy = click_xy
    if not (x <= cx <= x + w and y <= cy <= y + h):
        return {"ok": False, "reason": "click_outside_target", "drift_px": drift_px}

    return {"ok": True, "reason": "verified", "drift_px": drift_px}


class BrowserSessionPool:
    """Warm BrowserContext pool with tenant isolation, lease TTL reclamation & tainted eviction."""

    def __init__(self, max_sessions: int, lease_ttl_s: float = 60.0) -> None:
        if max_sessions <= 0 or lease_ttl_s <= 0:
            raise ValueError("max_sessions and lease_ttl_s must be > 0")
        self.max_sessions = max_sessions
        self.lease_ttl_s = lease_ttl_s
        self._sessions: dict[str, dict[str, Any]] = {}
        self._next_id = 1
        self._reuse_count = 0
        self._destroyed_count = 0

    def _reclaim_expired(self, now: float) -> None:
        for sess in self._sessions.values():
            if sess["in_use"] and (now - sess["leased_at"]) >= self.lease_ttl_s:
                sess["cookies"] = {}
                sess["storage"] = {}
                sess["tenant_id"] = None
                sess["in_use"] = False
                sess["leased_at"] = None

    def acquire(self, tenant_id: str, now: float) -> dict[str, Any]:
        self._reclaim_expired(now)

        for sess in self._sessions.values():
            if not sess["in_use"]:
                sess["in_use"] = True
                sess["tenant_id"] = tenant_id
                sess["leased_at"] = now
                sess["cookies"] = {}
                sess["storage"] = {}
                self._reuse_count += 1
                return sess

        if len(self._sessions) >= self.max_sessions:
            raise RuntimeError("browser session pool exhausted")

        sid = f"ctx-{self._next_id}"
        self._next_id += 1
        sess = {
            "session_id": sid,
            "tenant_id": tenant_id,
            "in_use": True,
            "leased_at": now,
            "cookies": {},
            "storage": {},
        }
        self._sessions[sid] = sess
        return sess

    def release(self, session_id: str, tainted: bool = False) -> None:
        if session_id not in self._sessions:
            raise KeyError(f"unknown session_id: {session_id}")
        if tainted:
            del self._sessions[session_id]
            self._destroyed_count += 1
            return
        sess = self._sessions[session_id]
        sess["cookies"] = {}
        sess["storage"] = {}
        sess["tenant_id"] = None
        sess["in_use"] = False
        sess["leased_at"] = None

    def stats(self) -> dict[str, int]:
        in_use = sum(1 for s in self._sessions.values() if s["in_use"])
        total = len(self._sessions)
        return {
            "total": total,
            "in_use": in_use,
            "idle": total - in_use,
            "reuse_count": self._reuse_count,
            "destroyed_count": self._destroyed_count,
        }
