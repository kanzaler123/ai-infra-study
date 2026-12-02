"""Stage 1 Lab Reference Solution: Schema Validator, Parallel SSE Tool Parser & Bounded Validation Retry."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    raw_arguments: str


@dataclass
class _PartialCall:
    id: str = ""
    name: str = ""
    arg_chunks: list[str] = field(default_factory=list)


class SSEToolCallAssembler:
    """Reassemble interleaved OpenAI-style SSE text deltas and multi-index tool_calls."""

    def __init__(self) -> None:
        self.text_chunks: list[str] = []
        self._slots: dict[int, _PartialCall] = {}
        self.finish_reason: str | None = None

    def feed_line(self, raw_line: str) -> str | None:
        line = raw_line.strip()
        if not line.startswith("data:"):
            return None
        payload = line[5:].strip()
        if not payload or payload == "[DONE]":
            return None
        chunk = json.loads(payload)
        choices = chunk.get("choices") or []
        if not choices:
            return None
        choice = choices[0]
        if choice.get("finish_reason") is not None:
            self.finish_reason = choice["finish_reason"]
        delta = choice.get("delta") or {}
        text = delta.get("content")
        if text:
            self.text_chunks.append(text)
        for tc in delta.get("tool_calls") or []:
            idx = int(tc["index"])
            slot = self._slots.setdefault(idx, _PartialCall())
            if tc.get("id"):
                slot.id = tc["id"]
            fn = tc.get("function") or {}
            if fn.get("name"):
                slot.name += fn["name"]
            if fn.get("arguments"):
                slot.arg_chunks.append(fn["arguments"])
        return text

    def finalize(self) -> tuple[str, list[ToolCall]]:
        if self.finish_reason == "length":
            raise ValueError("Truncated LLM output (finish_reason=length); refusing to parse incomplete tool JSON.")
        calls = [
            ToolCall(id=slot.id, name=slot.name, raw_arguments="".join(slot.arg_chunks))
            for _, slot in sorted(self._slots.items())
        ]
        return "".join(self.text_chunks), calls


def _check_type(val: Any, expected: str) -> bool:
    if expected == "object":
        return isinstance(val, dict)
    if expected == "array":
        return isinstance(val, list)
    if expected == "string":
        return isinstance(val, str)
    if expected == "boolean":
        return isinstance(val, bool)
    if expected == "integer":
        return isinstance(val, int) and not isinstance(val, bool)
    if expected == "number":
        return isinstance(val, (int, float)) and not isinstance(val, bool)
    return True


def validate_schema(args: Any, schema: dict[str, Any], path: str = "$") -> list[str]:
    """Pure-stdlib JSON Schema validator returning a list of concise error descriptions."""
    errors: list[str] = []
    expected_type = schema.get("type")
    if expected_type and not _check_type(args, expected_type):
        errors.append(f"{path}: expected type '{expected_type}', got '{type(args).__name__}'")
        return errors

    if "enum" in schema and args not in schema["enum"]:
        errors.append(f"{path}: value {args!r} not in enum {schema['enum']!r}")

    if isinstance(args, (int, float)) and not isinstance(args, bool):
        if "minimum" in schema and args < schema["minimum"]:
            errors.append(f"{path}: value {args} < minimum {schema['minimum']}")
        if "maximum" in schema and args > schema["maximum"]:
            errors.append(f"{path}: value {args} > maximum {schema['maximum']}")

    if isinstance(args, str):
        if "minLength" in schema and len(args) < schema["minLength"]:
            errors.append(f"{path}: length {len(args)} < minLength {schema['minLength']}")
        if "maxLength" in schema and len(args) > schema["maxLength"]:
            errors.append(f"{path}: length {len(args)} > maxLength {schema['maxLength']}")

    if isinstance(args, dict):
        props = schema.get("properties") or {}
        for req in schema.get("required") or []:
            if req not in args:
                errors.append(f"{path}.{req}: missing required field")
        if schema.get("additionalProperties") is False:
            for key in sorted(args):
                if key not in props:
                    errors.append(f"{path}.{key}: unexpected additional property")
        for key, sub_schema in props.items():
            if key in args:
                errors.extend(validate_schema(args[key], sub_schema, f"{path}.{key}"))

    if isinstance(args, list) and "items" in schema:
        for i, item in enumerate(args):
            errors.extend(validate_schema(item, schema["items"], f"{path}[{i}]"))

    return errors


class ParallelToolDispatcher:
    """Validate and execute parallel tool calls while strictly maintaining 1:1 tool_call_id responses."""

    def __init__(self) -> None:
        self._registry: dict[str, tuple[dict[str, Any], Callable[[dict[str, Any]], Any]]] = {}

    def register(self, name: str, schema: dict[str, Any], fn: Callable[[dict[str, Any]], Any]) -> None:
        self._registry[name] = (schema, fn)

    def dispatch(self, calls: list[ToolCall]) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for call in calls:
            entry = self._registry.get(call.name)
            if entry is None:
                results.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.id,
                        "name": call.name,
                        "ok": False,
                        "error_kind": "UNKNOWN_TOOL",
                        "content": json.dumps({"error": "UNKNOWN_TOOL", "tool": call.name}, ensure_ascii=False),
                    }
                )
                continue

            schema, fn = entry
            try:
                parsed = json.loads(call.raw_arguments)
            except json.JSONDecodeError as exc:
                results.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.id,
                        "name": call.name,
                        "ok": False,
                        "error_kind": "JSON_PARSE_ERROR",
                        "content": json.dumps({"error": "JSON_PARSE_ERROR", "detail": str(exc)}, ensure_ascii=False),
                    }
                )
                continue

            schema_errors = validate_schema(parsed, schema)
            if schema_errors:
                results.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.id,
                        "name": call.name,
                        "ok": False,
                        "error_kind": "SCHEMA_VALIDATION_ERROR",
                        "content": json.dumps(
                            {"error": "SCHEMA_VALIDATION_ERROR", "errors": schema_errors},
                            ensure_ascii=False,
                        ),
                    }
                )
                continue

            try:
                output = fn(parsed)
                results.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.id,
                        "name": call.name,
                        "ok": True,
                        "error_kind": None,
                        "content": json.dumps(output, ensure_ascii=False) if not isinstance(output, str) else output,
                    }
                )
            except Exception as exc:
                results.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.id,
                        "name": call.name,
                        "ok": False,
                        "error_kind": "TOOL_RUNTIME_ERROR",
                        "content": json.dumps(
                            {"error": "TOOL_RUNTIME_ERROR", "detail": f"{type(exc).__name__}: {exc}"},
                            ensure_ascii=False,
                        ),
                    }
                )
        return results


def run_with_validation_retry(
    llm_fn: Callable[[list[dict[str, Any]]], list[ToolCall]],
    dispatcher: ParallelToolDispatcher,
    user_prompt: str,
    *,
    max_retries: int = 2,
) -> dict[str, Any]:
    """Run a bounded self-healing loop that feeds schema/JSON errors back to llm_fn up to max_retries."""
    messages: list[dict[str, Any]] = [{"role": "user", "content": user_prompt}]
    retries = 0
    last_results: list[dict[str, Any]] = []

    while True:
        calls = llm_fn(messages)
        messages.append(
            {
                "role": "assistant",
                "tool_calls": [{"id": c.id, "name": c.name, "arguments": c.raw_arguments} for c in calls],
            }
        )
        last_results = dispatcher.dispatch(calls)
        for res in last_results:
            messages.append({"role": "tool", "tool_call_id": res["tool_call_id"], "content": res["content"]})

        has_validation_err = any(
            res["error_kind"] in {"JSON_PARSE_ERROR", "SCHEMA_VALIDATION_ERROR"} for res in last_results
        )
        if not has_validation_err:
            all_ok = all(res["ok"] for res in last_results)
            return {"ok": all_ok, "retries": retries, "results": last_results, "messages": messages}

        if retries >= max_retries:
            return {"ok": False, "retries": retries, "results": last_results, "messages": messages}
        retries += 1
