"""Reference Solution: Safe AST-Gated CodeAct Executor & Cost Model (`codeact-agent-paradigm`)."""

from __future__ import annotations

import ast
import re
from typing import Any, Callable

SAFE_BUILTINS: dict[str, Any] = {
    "len": len,
    "sum": sum,
    "min": min,
    "max": max,
    "sorted": sorted,
    "range": range,
    "enumerate": enumerate,
    "zip": zip,
    "abs": abs,
    "round": round,
    "int": int,
    "float": float,
    "str": str,
    "bool": bool,
    "list": list,
    "dict": dict,
    "set": set,
    "tuple": tuple,
    "any": any,
    "all": all,
}

FORBIDDEN_NAMES: set[str] = {
    "eval",
    "exec",
    "compile",
    "__import__",
    "open",
    "getattr",
    "setattr",
    "delattr",
    "globals",
    "locals",
    "vars",
    "breakpoint",
    "input",
}

_FENCE_RE = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.DOTALL | re.IGNORECASE)


def extract_code_blocks(llm_output: str) -> list[str]:
    blocks: list[str] = []
    for match in _FENCE_RE.finditer(llm_output):
        snippet = match.group(1).strip()
        if snippet:
            blocks.append(snippet)
    return blocks


def validate_codeact_ast(
    code: str,
    allowed_tools: set[str],
    existing_vars: set[str] | None = None,
) -> list[str]:
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return [f"syntax error: {exc.msg}"]

    local_defs = {
        node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)
    }
    local_assigned = {
        node.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store)
    }
    allowed_calls = (
        set(SAFE_BUILTINS)
        | {"print"}
        | set(allowed_tools)
        | local_defs
        | local_assigned
        | set(existing_vars or set())
    )

    violations: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            violations.append("import statements are forbidden")
        elif isinstance(node, (ast.Global, ast.Nonlocal, ast.ClassDef, ast.AsyncFunctionDef)):
            violations.append(f"disallowed construct: {type(node).__name__}")
        elif isinstance(node, ast.Attribute) and node.attr.startswith("_"):
            violations.append(f"dunder/private attribute access forbidden: {node.attr}")
        elif isinstance(node, ast.Name) and node.id in FORBIDDEN_NAMES:
            violations.append(f"forbidden identifier: {node.id}")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id not in allowed_calls:
                violations.append(f"unapproved call target: {node.func.id}")
    return violations


class SafeCodeActExecutor:
    """Stateful multi-turn CodeAct REPL with AST validation, tool-call cap & stdout truncation."""

    def __init__(
        self,
        tools: dict[str, Callable[..., Any]],
        max_stdout_chars: int = 2000,
        max_tool_calls: int = 20,
    ) -> None:
        self.tools = dict(tools)
        self.max_stdout_chars = max_stdout_chars
        self.max_tool_calls = max_tool_calls
        self.state: dict[str, Any] = {}

    def execute(self, code: str) -> dict[str, Any]:
        violations = validate_codeact_ast(
            code,
            allowed_tools=set(self.tools.keys()),
            existing_vars=set(self.state.keys()),
        )
        if violations:
            return {
                "ok": False,
                "stdout": "",
                "error": "; ".join(violations),
                "tool_calls": 0,
                "state_keys": sorted(self.state.keys()),
            }

        tool_calls = 0

        def make_wrapped(fn: Callable[..., Any]) -> Callable[..., Any]:
            def wrapped(*args: Any, **kwargs: Any) -> Any:
                nonlocal tool_calls
                tool_calls += 1
                if tool_calls > self.max_tool_calls:
                    raise RuntimeError("max_tool_calls exceeded")
                return fn(*args, **kwargs)

            return wrapped

        wrapped_tools = {name: make_wrapped(fn) for name, fn in self.tools.items()}
        stdout_parts: list[str] = []

        def captured_print(*args: Any, sep: str = " ", end: str = "\n") -> None:
            stdout_parts.append(sep.join(str(a) for a in args) + end)

        env: dict[str, Any] = {
            "__builtins__": dict(SAFE_BUILTINS),
            "print": captured_print,
            **wrapped_tools,
            **self.state,
        }

        try:
            compiled = compile(code, "<codeact>", "exec")
            exec(compiled, env, env)
        except Exception as exc:
            raw_out = "".join(stdout_parts)
            if len(raw_out) > self.max_stdout_chars:
                raw_out = raw_out[: self.max_stdout_chars] + "...[truncated]"
            return {
                "ok": False,
                "stdout": raw_out,
                "error": f"{type(exc).__name__}: {exc}",
                "tool_calls": tool_calls,
                "state_keys": sorted(self.state.keys()),
            }

        reserved = {"__builtins__", "print"} | set(self.tools.keys())
        new_state: dict[str, Any] = {}
        for key, val in env.items():
            if key in reserved or key.startswith("_"):
                continue
            new_state[key] = val
        self.state = new_state

        raw_out = "".join(stdout_parts)
        if len(raw_out) > self.max_stdout_chars:
            raw_out = raw_out[: self.max_stdout_chars] + "...[truncated]"

        return {
            "ok": True,
            "stdout": raw_out,
            "error": None,
            "tool_calls": tool_calls,
            "state_keys": sorted(self.state.keys()),
        }


def compare_json_vs_codeact_cost(
    num_items: int,
    prompt_tokens: int,
    item_payload_tokens: int,
    tool_call_overhead_tokens: int = 80,
    summary_tokens: int = 120,
) -> dict[str, Any]:
    if num_items < 1 or prompt_tokens <= 0 or item_payload_tokens < 0:
        raise ValueError("num_items must be >= 1, prompt_tokens > 0, item_payload_tokens >= 0")

    json_turns = num_items + 1
    per_turn_growth = tool_call_overhead_tokens + item_payload_tokens
    json_input = sum(prompt_tokens + t * per_turn_growth for t in range(num_items + 1))
    json_output = num_items * tool_call_overhead_tokens + summary_tokens
    json_total = json_input + json_output

    codeact_turns = 2
    script_tokens = 2 * tool_call_overhead_tokens
    codeact_input = prompt_tokens + (prompt_tokens + script_tokens + summary_tokens)
    codeact_output = script_tokens + summary_tokens
    codeact_total = codeact_input + codeact_output

    return {
        "json_turns": json_turns,
        "codeact_turns": codeact_turns,
        "json_total_tokens": json_total,
        "codeact_total_tokens": codeact_total,
        "token_savings_ratio": 1.0 - (codeact_total / json_total),
    }
