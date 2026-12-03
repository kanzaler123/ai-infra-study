"""Kata Exercise: A2A Agent Card Discovery, Async Task FSM & JSON-RPC Server (`a2a-interop-protocol`).

Run tests:
    python scripts/run-labs.py --node a2a-interop-protocol
"""

from __future__ import annotations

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
    """Validate an A2A Agent Card (`/.well-known/agent-card.json`).

    Rules (return list of error strings; empty list means valid):
      - `name`, `url`, `version` must be non-empty strings.
      - `url` must start with `http://` or `https://`.
      - `capabilities` (if present) must be a dict.
      - `skills` must be a non-empty list of dicts, each having non-empty string `id`,
        non-empty string `name`, and a non-empty list of non-empty string `tags`.
    """
    # TODO(Kata): Validate required A2A Agent Card metadata and skills schema.
    raise NotImplementedError("TODO(Kata): implement validate_agent_card")


def discover_matching_agents(
    cards: list[dict[str, Any]],
    required_tag: str,
    require_streaming: bool = False,
    required_input_mode: str | None = None,
) -> list[dict[str, Any]]:
    """Filter valid Agent Cards matching tag, streaming capability, and input MIME mode.

    - Skip any card that fails `validate_agent_card(card)`.
    - If `require_streaming` is True, require `card.get("capabilities", {}).get("streaming") is True`.
    - A card matches if at least one skill contains `required_tag` (case-insensitive) AND,
      when `required_input_mode` is given, that skill's `inputModes` (falling back to
      `card.get("defaultInputModes", [])`) contains `required_input_mode`.
    - Return matched cards sorted ascending by `card["name"]`.
    """
    # TODO(Kata): Implement A2A capability & modality discovery across Agent Cards.
    raise NotImplementedError("TODO(Kata): implement discover_matching_agents")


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
        """Create a new task in `submitted` state. Raise ValueError on duplicate `task_id`."""
        # TODO(Kata): Initialize task record with status, history, state_history, and artifacts.
        raise NotImplementedError("TODO(Kata): implement A2ATaskStore.create_task")

    def get_task(self, task_id: str) -> dict[str, Any]:
        """Return task dict by `task_id` or raise KeyError if unknown."""
        # TODO(Kata): Retrieve task by id.
        raise NotImplementedError("TODO(Kata): implement A2ATaskStore.get_task")

    def transition(
        self,
        task_id: str,
        new_state: str,
        status_message: str | None = None,
    ) -> dict[str, Any]:
        """Transition task to `new_state` iff allowed by `VALID_TRANSITIONS`.

        Raise KeyError if `task_id` is missing, and ValueError on illegal transitions
        (especially any transition out of `TERMINAL_STATES`).
        Append `{"state": new_state, "message": status_message}` to `task["state_history"]`.
        """
        # TODO(Kata): Enforce strict FSM transition rules and record state history.
        raise NotImplementedError("TODO(Kata): implement A2ATaskStore.transition")

    def add_artifact(
        self,
        task_id: str,
        artifact_id: str,
        parts: list[dict[str, Any]],
        append: bool = False,
    ) -> dict[str, Any]:
        """Attach or stream-append an Artifact to a task.

        Rules:
          - Raise KeyError if `task_id` is missing.
          - Raise ValueError if task is in `canceled` or `rejected` state.
          - Raise ValueError if `parts` is empty or any part lacks valid `kind` in `VALID_PART_KINDS`.
          - If `append=True` and an artifact with `artifact_id` already exists on this task,
            extend its `parts` list in place; otherwise append a new artifact
            `{"artifactId": artifact_id, "parts": list(parts)}`.
        """
        # TODO(Kata): Validate multimodal Parts and support streaming artifact chunk append.
        raise NotImplementedError("TODO(Kata): implement A2ATaskStore.add_artifact")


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

    def handle_request(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Dispatch a JSON-RPC 2.0 request.

        Error codes:
          - `-32600`: invalid request (`jsonrpc != "2.0"` or missing/non-str `method`)
          - `-32601`: unknown method
          - `-32602`: missing/invalid params
          - `-32001`: task not found
          - `-32002`: illegal task state transition (e.g., terminal task cannot be resumed/canceled)

        Supported methods:
          - `agent/authenticatedExtendedCard` -> returns `self.agent_card`
          - `message/send` -> params `{taskId, contextId, message}`:
              * New `taskId`: create task (`submitted`) -> transition `working`
              * Existing `taskId` in `input-required`: append `message` to `history` -> transition `working`
              * Existing `taskId` in any other state: return error `-32002`
              * Invoke `result = self.handler(task, message)` returning:
                `{"state": str, "status_message": str | None, "artifacts": list[dict] (optional)}`
                Attach any returned artifacts (`artifactId`, `parts`, optional `append`),
                then transition task to `result["state"]` and return updated task.
          - `tasks/get` -> params `{id}` (legacy alias: taskId) -> returns task
          - `tasks/cancel` -> params `{id}` (legacy alias: taskId) -> transitions task to `canceled` and returns task
        """
        # TODO(Kata): Implement A2A JSON-RPC 2.0 routing, multi-turn resume, and error mapping.
        raise NotImplementedError("TODO(Kata): implement A2AJsonRpcServer.handle_request")
