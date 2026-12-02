"""Kata Exercise: Safe AST-Gated CodeAct Executor & Cost Model (`codeact-agent-paradigm`).

Run tests:
    python scripts/run-labs.py --node codeact-agent-paradigm
"""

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


def extract_code_blocks(llm_output: str) -> list[str]:
    """Extract fenced code blocks (```python ...```, ```py ...```, or ``` ...```).

    Returns a list of stripped non-empty code strings in order of appearance.
    """
    # TODO(Kata): Parse Markdown fenced code blocks from llm_output.
    raise NotImplementedError("TODO(Kata): implement extract_code_blocks")


def validate_codeact_ast(
    code: str,
    allowed_tools: set[str],
    existing_vars: set[str] | None = None,
) -> list[str]:
    """Statically audit Python code against the CodeAct AST allowlist policy.

    Violations to catch (return empty list [] when safe):
      1. SyntaxError -> return `[f"syntax error: {exc.msg}"]`.
      2. `ast.Import` or `ast.ImportFrom` -> `"import statements are forbidden"`.
      3. `ast.Global`, `ast.Nonlocal`, `ast.ClassDef`, `ast.AsyncFunctionDef`
         -> `f"disallowed construct: {type(node).__name__}"`.
      4. `ast.Attribute` with `node.attr.startswith("_")`
         -> `f"dunder/private attribute access forbidden: {node.attr}"`.
      5. `ast.Name` with `node.id in FORBIDDEN_NAMES`
         -> `f"forbidden identifier: {node.id}"`.
      6. `ast.Call` where `isinstance(node.func, ast.Name)` and `node.func.id` is NOT in
         `set(SAFE_BUILTINS) | {"print"} | allowed_tools | local_defs | local_assigned | (existing_vars or set())`
         -> `f"unapproved call target: {node.func.id}"`.
    """
    # TODO(Kata): Walk the AST and enforce all 6 CodeAct security invariants.
    raise NotImplementedError("TODO(Kata): implement validate_codeact_ast")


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
        """Validate and execute one CodeAct turn while persisting safe user variables.

        Behavior:
          1. Run `validate_codeact_ast(code, set(self.tools.keys()), set(self.state.keys()))`.
             If any violations exist, DO NOT execute; return:
             `{"ok": False, "stdout": "", "error": "; ".join(violations), "tool_calls": 0, "state_keys": sorted(self.state)}`.
          2. Wrap every tool so each invocation increments `tool_calls`; if `tool_calls > self.max_tool_calls`,
             raise `RuntimeError("max_tool_calls exceeded")`.
          3. Provide a captured `print(...)` function; if total stdout exceeds `self.max_stdout_chars`,
             truncate to `self.max_stdout_chars` chars and append `"...[truncated]"`.
          4. Execute in an isolated namespace seeded with `SAFE_BUILTINS`, `print`, wrapped tools,
             and a shallow copy of `self.state`.
          5. On success, commit new/updated non-private user variables (excluding `__builtins__`,
             `print`, tool names, and `_`-prefixed names) back into `self.state`.
          6. On runtime exception, DO NOT corrupt `self.state`; return `ok=False` with
             `error=f"{type(exc).__name__}: {exc}"`.
        """
        # TODO(Kata): Implement AST-gated stateful execution with tool call limit & stdout budget.
        raise NotImplementedError("TODO(Kata): implement SafeCodeActExecutor.execute")


def compare_json_vs_codeact_cost(
    num_items: int,
    prompt_tokens: int,
    item_payload_tokens: int,
    tool_call_overhead_tokens: int = 80,
    summary_tokens: int = 120,
) -> dict[str, Any]:
    """Compare LLM turns and total token cost: sequential JSON tool calling vs CodeAct loop.

    Raises ValueError if `num_items < 1` or `prompt_tokens <= 0` or `item_payload_tokens < 0`.

    Sequential JSON model (`num_items + 1` turns):
      - Turn t in 0..num_items: input = `prompt_tokens + t * (tool_call_overhead_tokens + item_payload_tokens)`
      - Total output = `num_items * tool_call_overhead_tokens + summary_tokens`
      - `json_total_tokens` = sum of all turn inputs + total output

    CodeAct model (`2` turns):
      - Script tokens = `2 * tool_call_overhead_tokens`
      - Turn 1: input = `prompt_tokens`, output = `script_tokens`
      - Turn 2: input = `prompt_tokens + script_tokens + summary_tokens`, output = `summary_tokens`
      - `codeact_total_tokens` = sum of inputs + outputs across the 2 turns

    Returns:
      {
          "json_turns": int,
          "codeact_turns": int,
          "json_total_tokens": int,
          "codeact_total_tokens": int,
          "token_savings_ratio": float,   # 1.0 - codeact_total_tokens / json_total_tokens
      }
    """
    # TODO(Kata): Compute exact turn and quadratic-vs-constant token budgets.
    raise NotImplementedError("TODO(Kata): implement compare_json_vs_codeact_cost")
