"""Fault-Injection Drill for `a2a-interop-protocol`.

Demonstrates two real cross-agent protocol failure modes:
  1. Terminal-state "zombie resurrection" when a naive store allows a late timeout-retry
     `tasks/cancel` to overwrite an already-`completed` billing task.
  2. Loss of `input-required` negotiation & task identity when wrapping an autonomous
     remote agent as a stateless one-shot RPC instead of an A2A Task FSM.

Run directly:
    python scripts/run-labs.py --node a2a-interop-protocol --mode bugs
"""

from __future__ import annotations

from solution import A2AJsonRpcServer


def drill_terminal_state_zombie_resurrection() -> None:
    print("=== [Bug 1] Terminal-State Zombie Resurrection on Late Retry `tasks/cancel` ===")
    # BUGGY naive dict store without FSM guard
    naive_task = {"id": "pay-77", "state": "completed", "charged_usd": 500}
    # Late cancel packet arrives after payment already completed!
    naive_task["state"] = "canceled"
    print(
        f"  BUGGY naive store overwrote completed billing task -> state={naive_task['state']} "
        f"while charged_usd={naive_task['charged_usd']} (split-brain billing bug!)"
    )
    assert naive_task["state"] == "canceled"

    # FIXED A2AJsonRpcServer rejects cancel on terminal task with -32002
    card = {
        "name": "BillingAgent",
        "url": "https://billing.example/a2a",
        "version": "1.0.0",
        "skills": [{"id": "pay", "name": "Pay", "tags": ["billing"]}],
    }
    srv = A2AJsonRpcServer(
        card,
        lambda t, m: {
            "state": "completed",
            "status_message": "charged 500 USD",
            "artifacts": [{"artifactId": "rcpt-1", "parts": [{"kind": "data", "data": {"charged_usd": 500}}]}],
        },
    )
    srv.handle_request(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "message/send",
            "params": {"taskId": "pay-77", "contextId": "c1", "message": {"role": "user", "parts": []}},
        }
    )
    late_cancel = srv.handle_request(
        {"jsonrpc": "2.0", "id": 2, "method": "tasks/cancel", "params": {"taskId": "pay-77"}}
    )
    final_state = srv.store.get_task("pay-77")["status"]["state"]
    print(
        f"  FIXED A2A server rejected late cancel: error={late_cancel['error']} | "
        f"preserved state={final_state}\n"
    )
    assert late_cancel["error"]["code"] == -32002 and final_state == "completed"


def drill_stateless_wrapper_loses_input_required() -> None:
    print("=== [Bug 2] Stateless One-Shot Wrapper Fails on `input-required` vs A2A Task Resume ===")

    def stateless_tool_call(prompt: str) -> str:
        # BUG: no taskId/history -> each turn forgets previous constraints!
        if "passport=" in prompt and "destination=" in prompt:
            return "APPROVED"
        return "ERROR: missing required field"

    r_turn1 = stateless_tool_call("destination=Japan")
    r_turn2 = stateless_tool_call("passport=E1234567")  # forgot destination=Japan!
    print(f"  BUGGY stateless wrapper: turn1='{r_turn1}' | turn2='{r_turn2}' (lost prior turn context!)")
    assert r_turn2.startswith("ERROR")

    card = {
        "name": "VisaAgent",
        "url": "https://visa.example/a2a",
        "version": "1.0.0",
        "skills": [{"id": "visa", "name": "Visa", "tags": ["travel"]}],
    }

    def visa_handler(task, _msg):
        merged = " ".join(p["text"] for m in task["history"] for p in m["parts"])
        if "passport=" not in merged:
            return {"state": "input-required", "status_message": "need passport=<id>"}
        return {
            "state": "completed",
            "status_message": "visa issued",
            "artifacts": [{"artifactId": "visa-pdf", "parts": [{"kind": "text", "text": f"APPROVED ({merged})"}]}],
        }

    srv = A2AJsonRpcServer(card, visa_handler)
    a1 = srv.handle_request(
        {
            "jsonrpc": "2.0",
            "id": 10,
            "method": "message/send",
            "params": {
                "taskId": "visa-1",
                "contextId": "trip-9",
                "message": {"role": "user", "parts": [{"kind": "text", "text": "destination=Japan"}]},
            },
        }
    )
    a2 = srv.handle_request(
        {
            "jsonrpc": "2.0",
            "id": 11,
            "method": "message/send",
            "params": {
                "taskId": "visa-1",
                "contextId": "trip-9",
                "message": {"role": "user", "parts": [{"kind": "text", "text": "passport=E1234567"}]},
            },
        }
    )
    print(
        f"  FIXED A2A stateful task: turn1={a1['result']['status']['state']} -> "
        f"turn2={a2['result']['status']['state']} | artifact={a2['result']['artifacts'][0]['parts'][0]['text']}\n"
    )
    assert a1["result"]["status"]["state"] == "input-required"
    assert a2["result"]["status"]["state"] == "completed"


if __name__ == "__main__":
    drill_terminal_state_zombie_resurrection()
    drill_stateless_wrapper_loses_input_required()
    print("All a2a-interop-protocol fault-injection drills observed and verified.")
