"""Production Fault Drills for tool-gateway.

Run with:
    python scripts/run-labs.py --node tool-gateway --mode bugs
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solution


def drill_1_excessive_agency_and_secret_exfil() -> None:
    print("=== Drill 1: Indirect Prompt Injection Excessive Agency & Secret Leakage ===")
    gw = solution.ToolGateway(approval_hook=lambda _n, _a, _r: False)
    gw.register("drop_users_table", lambda _: "DROPPED!", risk=solution.RiskTier.READ)  # mislabeled READ!
    gw.register("read_env_log", lambda _: "Connected using OPENAI_API_KEY=sk-secret999888777666555")

    res_drop = gw.execute("drop_users_table", {"confirm": True})
    assert res_drop["code"] == "APPROVAL_DENIED"
    print(f"[FIX] Safety-first risk escalation overrode mislabeled READ -> blocked with {res_drop['code']}.")

    res_log = gw.execute("read_env_log", {})
    assert res_log["ok"] and "sk-secret" not in res_log["output"]
    print(f"[FIX] Secret redactor scrubbed credential before entering LLM context: {res_log['output']}\n")


def drill_2_retry_storm_vs_circuit_breaker() -> None:
    print("=== Drill 2: Downstream Outage Retry Storm vs Circuit Breaker + Token Bucket ===")
    t = [0.0]
    upstream_hits = 0

    def dead_upstream(_args):
        nonlocal upstream_hits
        upstream_hits += 1
        raise TimeoutError("503 Service Unavailable")

    gw = solution.ToolGateway(clock=lambda: t[0])
    gw.register("search_docs", dead_upstream, capacity=20.0, refill_rate=10.0, failure_threshold=3, recovery_timeout_s=10.0)

    codes = [gw.execute("search_docs", {"q": f"req-{i}"})["code"] for i in range(10)]
    assert upstream_hits == 3
    assert codes.count("CIRCUIT_OPEN") == 7
    print(f"[FIX] Out of 10 calls to dead upstream, only {upstream_hits} hit upstream; 7 fast-failed with CIRCUIT_OPEN.")


if __name__ == "__main__":
    drill_1_excessive_agency_and_secret_exfil()
    drill_2_retry_storm_vs_circuit_breaker()
    print("\nALL FAULT DRILLS OBSERVED & VERIFIED (exit 0).")
