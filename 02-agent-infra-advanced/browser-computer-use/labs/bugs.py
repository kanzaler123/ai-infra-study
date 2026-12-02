"""Fault-Injection Drill for `browser-computer-use`.

Demonstrates two real production Browser/Computer-Use failure modes:
  1. TOCTOU layout shift: a late-loading promo banner pushes 'Cancel' down by 120px,
     putting 'Pay $9,999' right under the stale click coordinate; blind clicking triggers
     a financial incident whereas `verify_click_grounding` catches the drift and aborts.
  2. Cross-tenant session cookie leakage when reusing a warm BrowserContext without wiping state,
     vs `BrowserSessionPool` guaranteed zero-leakage reclamation.

Run directly:
    python scripts/run-labs.py --node browser-computer-use --mode bugs
"""

from __future__ import annotations

from solution import BrowserSessionPool, verify_click_grounding


def drill_toctou_click_drift_accident() -> None:
    print("=== [Bug 1] TOCTOU Layout Shift -> Blind Click Hits 'Pay $9,999' vs Grounding Verifier ===")
    # At t=0 snapshot, agent decides to click 'Cancel' at (450, 320)
    target_cancel = {
        "index": 0,
        "role": "button",
        "name": "Cancel",
        "bbox": [400, 300, 100, 40],
        "center": (450.0, 320.0),
    }
    planned_click = (450.0, 320.0)

    # 1.5s later while VLM was thinking, a 120px promo banner loaded!
    # Now 'Pay $9,999' occupies [400, 300, 100, 40] and 'Cancel' shifted down to [400, 420, 100, 40].
    latest_dom = [
        {"index": 0, "role": "button", "name": "Pay $9,999", "bbox": [400, 300, 100, 40], "center": (450.0, 320.0)},
        {"index": 1, "role": "button", "name": "Cancel", "bbox": [400, 420, 100, 40], "center": (450.0, 440.0)},
    ]

    # BUGGY blind click hits whichever button is now at (450, 320)
    hit = next(
        el["name"]
        for el in latest_dom
        if el["bbox"][0] <= planned_click[0] <= el["bbox"][0] + el["bbox"][2]
        and el["bbox"][1] <= planned_click[1] <= el["bbox"][1] + el["bbox"][3]
    )
    print(f"  BUGGY blind click at {planned_click} actually clicked -> '{hit}'! (DISASTER!)")
    assert hit == "Pay $9,999"

    # FIXED grounding verifier aborts before clicking
    check = verify_click_grounding(target_cancel, planned_click, latest_dom, max_drift_px=15.0)
    print(f"  FIXED verify_click_grounding -> {check} (aborted & re-observed safely!)\n")
    assert check["ok"] is False and check["reason"] == "element_drifted"


def drill_cross_tenant_cookie_leakage() -> None:
    print("=== [Bug 2] Warm Context Reuse Cookie Leakage vs Isolated `BrowserSessionPool` ===")
    # BUGGY shared context without state wipe
    shared_ctx = {"cookies": {}, "tenant": "tenant-A"}
    shared_ctx["cookies"]["session_jwt"] = "eyJ.tenantA.secret"
    # Tenant B gets the same context without clearing cookies!
    shared_ctx["tenant"] = "tenant-B"
    print(f"  BUGGY shared context handed to tenant-B still carries: {shared_ctx['cookies']} (ACCOUNT HIJACK!)")
    assert "session_jwt" in shared_ctx["cookies"]

    # FIXED BrowserSessionPool wipes all cookies/storage on release or TTL expiry
    pool = BrowserSessionPool(max_sessions=1, lease_ttl_s=30.0)
    sa = pool.acquire("tenant-A", now=0.0)
    sa["cookies"]["session_jwt"] = "eyJ.tenantA.secret"
    pool.release(sa["session_id"], tainted=False)

    sb = pool.acquire("tenant-B", now=1.0)
    print(
        f"  FIXED BrowserSessionPool reused {sb['session_id']} for tenant-B -> "
        f"cookies={sb['cookies']}, storage={sb['storage']} (ZERO LEAKAGE!)\n"
    )
    assert sb["cookies"] == {} and sb["storage"] == {}


if __name__ == "__main__":
    drill_toctou_click_drift_accident()
    drill_cross_tenant_cookie_leakage()
    print("All browser-computer-use fault-injection drills observed and verified.")
