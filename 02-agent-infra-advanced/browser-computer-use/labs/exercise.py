"""Kata Exercise: Accessibility Tree Compressor, Grounding Verifier & Browser Session Pool (`browser-computer-use`).

Run tests:
    python scripts/run-labs.py --node browser-computer-use
"""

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
    """Prune hidden, zero-size, off-viewport, and non-interactive container nodes from an AXTree.

    Input node schema:
        {
            "role": str,
            "name": str (optional),
            "visible": bool (default True),
            "bbox": [x, y, w, h],
            "children": list[dict] (optional),
        }

    Rules:
      - Traverse the entire tree in DFS pre-order to count `total_raw_nodes`.
      - Visibility is inherited: if a parent has `visible=False`, NONE of its descendants
        may be kept (blocking hidden prompt-injection text).
      - A node is kept iff:
          1. effective visibility is True,
          2. `role` is in `INTERACTIVE_ROLES`,
          3. `w > 0 and h > 0` and bbox intersects viewport `(0, 0, vw, vh)`:
             `x + w > 0 and y + h > 0 and x < vw and y < vh`.
      - Each kept element gets sequential `index` (`0, 1, ...`), `center = (x + w/2.0, y + h/2.0)`,
        and a formatted prompt line: `f"[{idx}] {role} '{name}' @({cx:.0f}, {cy:.0f})"`.

    Returns:
        {
            "elements": list[dict[str, Any]],
            "lines": list[str],
            "total_raw_nodes": int,
            "kept_count": int,
            "compression_ratio": float,   # 1.0 - kept_count / max(1, total_raw_nodes)
        }
    """
    # TODO(Kata): DFS-prune AXTree with inherited visibility and viewport clipping.
    raise NotImplementedError("TODO(Kata): implement compress_accessibility_tree")


def map_normalized_to_css_coords(
    norm_x: float,
    norm_y: float,
    viewport: tuple[int, int],
    dpr: float = 1.0,
    space: str = "css",
) -> tuple[float, float]:
    """Convert `[0, 1000]` normalized VLM coordinates into CSS or physical pixel coordinates.

    Rules:
      - Raise ValueError if `norm_x` or `norm_y` is outside `[0.0, 1000.0]`.
      - Raise ValueError if `viewport[0] <= 0` or `viewport[1] <= 0` or `dpr <= 0`.
      - Raise ValueError if `space not in {"css", "physical"}`.
      - CSS pixels: `(norm_x / 1000.0 * vw, norm_y / 1000.0 * vh)`.
      - Physical pixels (`space == "physical"`): multiply CSS pixels by `dpr`.
    """
    # TODO(Kata): Validate inputs and map normalized [0, 1000] coords with DPR awareness.
    raise NotImplementedError("TODO(Kata): implement map_normalized_to_css_coords")


def verify_click_grounding(
    target_elem: dict[str, Any],
    click_xy: tuple[float, float],
    latest_elements: list[dict[str, Any]],
    max_drift_px: float = 15.0,
) -> dict[str, Any]:
    """Verify pre-click grounding against the latest AXTree snapshot to prevent TOCTOU click drift.

    Behavior:
      1. Find candidate elements in `latest_elements` matching `(target_elem["role"], target_elem["name"])`.
         If none exist -> return `{"ok": False, "reason": "stale_element_missing", "drift_px": float("inf")}`.
      2. Pick the candidate with minimum Euclidean distance from `target_elem["center"]` to candidate `center`.
      3. If `drift_px > max_drift_px` -> return `{"ok": False, "reason": "element_drifted", "drift_px": drift_px}`.
      4. Check whether `click_xy = (cx, cy)` lies within the matched latest element's `bbox = [x, y, w, h]`
         (`x <= cx <= x + w and y <= cy <= y + h`).
         If outside -> return `{"ok": False, "reason": "click_outside_target", "drift_px": drift_px}`.
      5. Otherwise -> return `{"ok": True, "reason": "verified", "drift_px": drift_px}`.
    """
    # TODO(Kata): Detect missing, drifted, or out-of-bounds pre-click targets.
    raise NotImplementedError("TODO(Kata): implement verify_click_grounding")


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

    def acquire(self, tenant_id: str, now: float) -> dict[str, Any]:
        """Acquire a clean isolated BrowserContext for `tenant_id` at timestamp `now`.

        Behavior:
          1. Reclaim any active session whose `now - leased_at >= self.lease_ttl_s`:
             wipe `cookies`, `storage`, set `tenant_id=None`, `in_use=False`.
          2. If an idle session exists, reuse it (`self._reuse_count += 1`), ensuring
             `cookies={}` and `storage={}` are fresh empty dicts, set `tenant_id`, `in_use=True`, `leased_at=now`.
          3. Else if `len(self._sessions) < self.max_sessions`, create a new session
             with `session_id = f"ctx-{self._next_id}"` (`self._next_id += 1`).
          4. Else raise `RuntimeError("browser session pool exhausted")`.
        """
        # TODO(Kata): Implement lease-TTL reclamation, clean reuse, and capacity enforcement.
        raise NotImplementedError("TODO(Kata): implement BrowserSessionPool.acquire")

    def release(self, session_id: str, tainted: bool = False) -> None:
        """Release a session back to the warm pool (wiping all tenant state) or destroy if tainted.

        - Raise KeyError if `session_id` is unknown.
        - If `tainted=True`: remove from `self._sessions` and increment `self._destroyed_count`.
        - If `tainted=False`: clear `cookies` and `storage`, set `tenant_id=None`, `in_use=False`.
        """
        # TODO(Kata): Enforce zero-leakage state wipe on release and eviction on tainted sessions.
        raise NotImplementedError("TODO(Kata): implement BrowserSessionPool.release")

    def stats(self) -> dict[str, int]:
        """Return pool utilization telemetry."""
        # TODO(Kata): Return total, in_use, idle, reuse_count, destroyed_count.
        raise NotImplementedError("TODO(Kata): implement BrowserSessionPool.stats")
