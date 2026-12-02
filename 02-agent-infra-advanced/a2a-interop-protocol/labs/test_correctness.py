import importlib
import os
import unittest

mod = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))
validate_agent_card = mod.validate_agent_card
discover_matching_agents = mod.discover_matching_agents
A2ATaskStore = mod.A2ATaskStore
A2AJsonRpcServer = mod.A2AJsonRpcServer


def sample_cards():
    return [
        {
            "name": "ZetaInvoiceAgent",
            "url": "https://zeta.example.com/a2a",
            "version": "1.2.0",
            "capabilities": {"streaming": True, "pushNotifications": True},
            "defaultInputModes": ["text/plain", "application/pdf"],
            "skills": [
                {"id": "inv-audit", "name": "Invoice Audit", "tags": ["finance", "invoice"]},
            ],
        },
        {
            "name": "AlphaFinanceAgent",
            "url": "https://alpha.example.com/a2a",
            "version": "2.0.0",
            "capabilities": {"streaming": False},
            "defaultInputModes": ["text/plain", "application/json"],
            "skills": [
                {
                    "id": "tax-check",
                    "name": "Tax Check",
                    "tags": ["Finance", "tax"],
                    "inputModes": ["application/pdf", "application/json"],
                },
            ],
        },
        {
            "name": "BrokenCard",
            "url": "ftp://invalid.example.com",
            "version": "",
            "skills": [],
        },
    ]


class TestA2AInteropProtocol(unittest.TestCase):
    def test_agent_card_validation_and_discovery(self):
        cards = sample_cards()
        self.assertEqual(validate_agent_card(cards[0]), [])
        self.assertEqual(validate_agent_card(cards[1]), [])
        self.assertGreaterEqual(len(validate_agent_card(cards[2])), 3)

        # Tag match (case-insensitive) + alphabetical sort
        all_fin = discover_matching_agents(cards, required_tag="finance")
        self.assertEqual([c["name"] for c in all_fin], ["AlphaFinanceAgent", "ZetaInvoiceAgent"])

        # Require streaming + application/pdf
        stream_pdf = discover_matching_agents(
            cards,
            required_tag="FINANCE",
            require_streaming=True,
            required_input_mode="application/pdf",
        )
        self.assertEqual([c["name"] for c in stream_pdf], ["ZetaInvoiceAgent"])

    def test_task_fsm_rejects_illegal_and_terminal_transitions(self):
        store = A2ATaskStore()
        t = store.create_task("t-1", "ctx-1", {"role": "user", "parts": [{"kind": "text", "text": "hi"}]})
        self.assertEqual(t["status"]["state"], "submitted")

        # Duplicate task_id rejected
        with self.assertRaises(ValueError):
            store.create_task("t-1", "ctx-1", {"role": "user", "parts": []})

        # Cannot jump submitted -> completed directly
        with self.assertRaises(ValueError):
            store.transition("t-1", "completed")

        store.transition("t-1", "working")
        store.transition("t-1", "completed", "finished")
        self.assertEqual(len(t["state_history"]), 3)

        # Terminal state must reject all further transitions (including cancel!)
        with self.assertRaises(ValueError):
            store.transition("t-1", "canceled")
        with self.assertRaises(ValueError):
            store.transition("t-1", "working")

    def test_artifact_multimodal_validation_and_streaming_append(self):
        store = A2ATaskStore()
        store.create_task("t-art", "ctx-2", {"role": "user", "parts": [{"kind": "text", "text": "gen report"}]})
        store.transition("t-art", "working")

        store.add_artifact("t-art", "report-1", [{"kind": "text", "text": "Part 1: "}], append=False)
        art = store.add_artifact(
            "t-art",
            "report-1",
            [{"kind": "text", "text": "Part 2"}, {"kind": "data", "data": {"total": 42}}],
            append=True,
        )
        self.assertEqual(len(art["parts"]), 3)
        self.assertEqual(len(store.get_task("t-art")["artifacts"]), 1)

        with self.assertRaises(ValueError):
            store.add_artifact("t-art", "bad", [{"kind": "executable_binary", "blob": "xxx"}])

        store.transition("t-art", "canceled")
        with self.assertRaises(ValueError):
            store.add_artifact("t-art", "late", [{"kind": "text", "text": "too late"}])

    def test_jsonrpc_multi_turn_input_required_and_completion(self):
        card = sample_cards()[0]

        def booking_handler(task, _msg):
            corpus = " ".join(p.get("text", "") for m in task["history"] for p in m.get("parts", []))
            if "date=" not in corpus:
                return {"state": "input-required", "status_message": "need date=YYYY-MM-DD", "artifacts": []}
            return {
                "state": "completed",
                "status_message": "booked",
                "artifacts": [
                    {
                        "artifactId": "ticket-01",
                        "parts": [{"kind": "data", "data": {"confirmed": True, "notes": corpus}}],
                    }
                ],
            }

        srv = A2AJsonRpcServer(card, booking_handler)

        # Turn 1: incomplete input -> pauses in input-required
        r1 = srv.handle_request(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "message/send",
                "params": {
                    "taskId": "job-100",
                    "contextId": "sess-9",
                    "message": {"role": "user", "parts": [{"kind": "text", "text": "book flight SFO->NRT"}]},
                },
            }
        )
        self.assertEqual(r1["result"]["status"]["state"], "input-required")

        # Turn 2: supply missing info on same taskId -> resumes and completes with Artifact
        r2 = srv.handle_request(
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "message/send",
                "params": {
                    "taskId": "job-100",
                    "contextId": "sess-9",
                    "message": {"role": "user", "parts": [{"kind": "text", "text": "date=2026-08-10"}]},
                },
            }
        )
        self.assertEqual(r2["result"]["status"]["state"], "completed")
        self.assertEqual(len(r2["result"]["artifacts"]), 1)
        self.assertTrue(r2["result"]["artifacts"][0]["parts"][0]["data"]["confirmed"])

        # Turn 3: late retry or cancel against completed task -> JSON-RPC -32002 error
        r_late = srv.handle_request(
            {"jsonrpc": "2.0", "id": 3, "method": "tasks/cancel", "params": {"taskId": "job-100"}}
        )
        self.assertEqual(r_late["error"]["code"], -32002)

    def test_jsonrpc_cancel_and_error_codes(self):
        srv = A2AJsonRpcServer(sample_cards()[0], lambda t, m: {"state": "input-required"})
        self.assertEqual(srv.handle_request({"jsonrpc": "1.0", "id": 1, "method": "tasks/get"})["error"]["code"], -32600)
        self.assertEqual(srv.handle_request({"jsonrpc": "2.0", "id": 2, "method": "unknown/op"})["error"]["code"], -32601)
        self.assertEqual(
            srv.handle_request({"jsonrpc": "2.0", "id": 3, "method": "tasks/get", "params": {"taskId": "missing"}})[
                "error"
            ]["code"],
            -32001,
        )

        # Create an input-required task and cleanly cancel it
        srv.handle_request(
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "message/send",
                "params": {"taskId": "job-c", "contextId": "c", "message": {"role": "user", "parts": []}},
            }
        )
        rc = srv.handle_request({"jsonrpc": "2.0", "id": 5, "method": "tasks/cancel", "params": {"taskId": "job-c"}})
        self.assertEqual(rc["result"]["status"]["state"], "canceled")
        ext = srv.handle_request({"jsonrpc": "2.0", "id": 6, "method": "agent/authenticatedExtendedCard"})
        self.assertEqual(ext["result"]["name"], "ZetaInvoiceAgent")


if __name__ == "__main__":
    unittest.main()
