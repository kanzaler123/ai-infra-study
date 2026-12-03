"""Reference Solution: A2A Agent Card Discovery, Async Task FSM & JSON-RPC Server (`a2a-interop-protocol`)."""

from __future__ import annotations

import copy
from typing import Any, Callable

TERMINAL_STATES: set[str] = {"completed", "failed", "canceled", "rejected"}

VALID_TRANSITIONS: dict[str, set[str]] = {
    "submitted": {"working", "canceled", "rejected", "failed"},
    "working": {"input-required", "auth-required", "completed", "failed", "canceled"},
    "input-required": {"working", "canceled", "failed"},
    "auth-required": {"working", "canceled", "failed"},
}

VALID_PART_KINDS: set[str] = {"text", "file", "data"}


def validate_agent_card(card: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not isinstance(card, dict):
        return ["card must be a dict"]

    for field in ("name", "url", "version"):
        val = card.get(field)
        if not isinstance(val, str) or not val.strip():
            errors.append(f"missing or invalid string field: {field}")

    url = card.get("url")
    if isinstance(url, str) and url.strip() and not (url.startswith("http://") or url.startswith("https://")):
        errors.append("url must start with http:// or https://")

    if "capabilities" in card and not isinstance(card["capabilities"], dict):
        errors.append("capabilities must be a dict")

    skills = card.get("skills")
    if not isinstance(skills, list) or len(skills) == 0:
        errors.append("skills must be a non-empty list")
    else:
        for idx, skill in enumerate(skills):
            if not isinstance(skill, dict):
                errors.append(f"skills[{idx}] must be a dict")
                continue
            for sf in ("id", "name"):
                sv = skill.get(sf)
                if not isinstance(sv, str) or not sv.strip():
                    errors.append(f"skills[{idx}] missing valid {sf}")
            tags = skill.get("tags")
            if not isinstance(tags, list) or not tags or not all(isinstance(t, str) and t.strip() for t in tags):
                errors.append(f"skills[{idx}] must have non-empty string tags")

    return errors


def discover_matching_agents(
    cards: list[dict[str, Any]],
    required_tag: str,
    require_streaming: bool = False,
    required_input_mode: str | None = None,
) -> list[dict[str, Any]]:
    target_tag = required_tag.strip().lower()
    matched: list[dict[str, Any]] = []

    for card in cards:
        if validate_agent_card(card):
            continue
        if require_streaming and card.get("capabilities", {}).get("streaming") is not True:
            continue

        default_modes = card.get("defaultInputModes", [])
        skill_ok = False
        for skill in card["skills"]:
            tags_lower = {t.strip().lower() for t in skill["tags"]}
            if target_tag not in tags_lower:
                continue
            if required_input_mode is not None:
                modes = skill.get("inputModes", default_modes)
                if required_input_mode not in modes:
                    continue
            skill_ok = True
            break

        if skill_ok:
            matched.append(card)

    matched.sort(key=lambda c: str(c["name"]))
    return matched


class A2ATaskStore:
    """In-memory A2A Task store enforcing strict FSM transitions and Artifact reassembly."""

    def __init__(self) -> None:
        self._tasks: dict[str, dict[str, Any]] = {}

    def create_task(
        self,
        task_id: str,
        context_id: str,
        initial_message: dict[str, Any],
    ) -> dict[str, Any]:
        if task_id in self._tasks:
            raise ValueError(f"duplicate task_id: {task_id}")
        status = {"state": "submitted", "message": None}
        task: dict[str, Any] = {
            "id": task_id,
            "contextId": context_id,
            "status": status,
            "history": [initial_message],
            "state_history": [dict(status)],
            "artifacts": [],
        }
        self._tasks[task_id] = task
        return task

    def get_task(self, task_id: str) -> dict[str, Any]:
        if task_id not in self._tasks:
            raise KeyError(f"unknown task_id: {task_id}")
        return self._tasks[task_id]

    def transition(
        self,
        task_id: str,
        new_state: str,
        status_message: str | None = None,
    ) -> dict[str, Any]:
        task = self.get_task(task_id)
        cur = task["status"]["state"]
        allowed = VALID_TRANSITIONS.get(cur, set())
        if new_state not in allowed:
            raise ValueError(f"illegal transition: {cur} -> {new_state}")
        status = {"state": new_state, "message": status_message}
        task["status"] = status
        task["state_history"].append(dict(status))
        return task

    def add_artifact(
        self,
        task_id: str,
        artifact_id: str,
        parts: list[dict[str, Any]],
        append: bool = False,
    ) -> dict[str, Any]:
        task = self.get_task(task_id)
        if task["status"]["state"] in {"canceled", "rejected"}:
            raise ValueError(f"cannot attach artifact to task in state {task['status']['state']}")
        if not parts:
            raise ValueError("artifact parts must be non-empty")
        for part in parts:
            if not isinstance(part, dict) or part.get("kind") not in VALID_PART_KINDS:
                raise ValueError(f"invalid part kind: {part}")

        if append:
            for existing in task["artifacts"]:
                if existing["artifactId"] == artifact_id:
                    existing["parts"].extend(parts)
                    return existing

        artifact = {"artifactId": artifact_id, "parts": list(parts)}
        task["artifacts"].append(artifact)
        return artifact


class A2AJsonRpcServer:
    """Minimal A2A-compatible JSON-RPC 2.0 dispatcher with multi-turn `input-required` support."""

    def __init__(
        self,
        agent_card: dict[str, Any],
        handler: Callable[[dict[str, Any], dict[str, Any]], dict[str, Any]],
        store: A2ATaskStore | None = None,
    ) -> None:
        self.agent_card = agent_card
        self.handler = handler
        self.store = store if store is not None else A2ATaskStore()

    @staticmethod
    def _ok(req_id: Any, result: Any) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": req_id, "result": copy.deepcopy(result)}

    @staticmethod
    def _err(req_id: Any, code: int, message: str) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}

    def handle_request(self, payload: dict[str, Any]) -> dict[str, Any]:
        req_id = payload.get("id") if isinstance(payload, dict) else None
        if not isinstance(payload, dict) or payload.get("jsonrpc") != "2.0":
            return self._err(req_id, -32600, "Invalid Request: jsonrpc must be '2.0'")
        method = payload.get("method")
        if not isinstance(method, str) or not method:
            return self._err(req_id, -32600, "Invalid Request: missing method")
        params = payload.get("params") or {}
        if not isinstance(params, dict):
            return self._err(req_id, -32602, "Invalid params: expected dict")

        if method == "agent/authenticatedExtendedCard":
            return self._ok(req_id, self.agent_card)

        if method == "tasks/get":
            tid = params.get("id", params.get("taskId"))
            if not isinstance(tid, str) or not tid:
                return self._err(req_id, -32602, "Missing id")
            try:
                return self._ok(req_id, self.store.get_task(tid))
            except KeyError as exc:
                return self._err(req_id, -32001, str(exc))

        if method == "tasks/cancel":
            tid = params.get("id", params.get("taskId"))
            if not isinstance(tid, str) or not tid:
                return self._err(req_id, -32602, "Missing id")
            try:
                task = self.store.transition(tid, "canceled", "canceled by client")
                return self._ok(req_id, task)
            except KeyError as exc:
                return self._err(req_id, -32001, str(exc))
            except ValueError as exc:
                return self._err(req_id, -32002, str(exc))

        if method == "message/send":
            tid = params.get("taskId")
            cid = params.get("contextId")
            msg = params.get("message")
            if not (isinstance(tid, str) and tid and isinstance(cid, str) and cid and isinstance(msg, dict)):
                return self._err(req_id, -32602, "message/send requires taskId, contextId, and message")

            try:
                existing = self.store.get_task(tid)
            except KeyError:
                existing = None

            if existing is None:
                task = self.store.create_task(tid, cid, msg)
                self.store.transition(tid, "working", "started")
            else:
                if existing["status"]["state"] != "input-required":
                    return self._err(
                        req_id,
                        -32002,
                        f"task {tid} in state {existing['status']['state']} cannot accept message",
                    )
                existing["history"].append(msg)
                task = self.store.transition(tid, "working", "resumed with client input")

            outcome = self.handler(task, msg)
            for art in outcome.get("artifacts", []):
                self.store.add_artifact(
                    tid,
                    artifact_id=art["artifactId"],
                    parts=art["parts"],
                    append=bool(art.get("append", False)),
                )
            try:
                updated = self.store.transition(
                    tid,
                    outcome["state"],
                    outcome.get("status_message"),
                )
            except ValueError as exc:
                return self._err(req_id, -32002, str(exc))
            return self._ok(req_id, updated)

        return self._err(req_id, -32601, f"Method not found: {method}")
