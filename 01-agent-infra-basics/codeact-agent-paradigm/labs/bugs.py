"""Fault-Injection Drill for `codeact-agent-paradigm`.

Demonstrates two real production failure modes:
  1. Naive string-blacklist sandbox bypassed by a zero-import `__subclasses__` object-graph chain,
     vs AST allowlist + dunder blocking catching it before execution.
  2. Quadratic O(N^2) context token explosion under sequential JSON tool calling vs O(1) CodeAct loop.

Run directly:
    python scripts/run-labs.py --node codeact-agent-paradigm --mode bugs
"""

from __future__ import annotations

from solution import SafeCodeActExecutor, compare_json_vs_codeact_cost


def naive_blacklist_check(code: str) -> bool:
    """BUGGY pattern seen in naive wrappers: blocks literal 'import'/'os'/'open' substrings."""
    banned = ["import ", "os.", "subprocess", "open(", "eval(", "exec("]
    return not any(tok in code for tok in banned)


def drill_blacklist_escape_vs_ast_gate() -> None:
    print("=== [Bug 1] Naive String Blacklist Bypassed by Zero-Import `__subclasses__` Escape ===")
    # Read-only safe demonstration of object-graph introspection with zero 'import' or 'os.' tokens!
    payload = "subs = ().__class__.__bases__[0].__subclasses__()\nprint('leaked subclasses:', len(subs))"

    naive_passed = naive_blacklist_check(payload)
    print(f"  BUGGY string blacklist allowed payload? {naive_passed}  <- BYPASSED! (0 banned substrings)")
    assert naive_passed is True

    # Demonstrate what happens if executed directly even with empty __builtins__
    ns: dict = {"__builtins__": {"len": len, "print": lambda *a: None}}
    exec(payload, ns, ns)
    print(f"  Even with stripped __builtins__, payload enumerated {len(ns['subs'])} host Python classes!")
    assert len(ns["subs"]) > 50

    # FIXED: AST allowlist + dunder blocking catches every dunder attribute pre-execution
    exe = SafeCodeActExecutor(tools={})
    res = exe.execute(payload)
    print(f"  FIXED SafeCodeActExecutor blocked? ok={res['ok']} | error={res['error']}\n")
    assert res["ok"] is False and "dunder" in res["error"].lower()


def drill_json_quadratic_token_explosion() -> None:
    print("=== [Bug 2] Sequential JSON Tool Calling O(N^2) Token Explosion vs CodeAct Loop ===")
    for n in (5, 20, 50):
        stats = compare_json_vs_codeact_cost(
            num_items=n,
            prompt_tokens=1000,
            item_payload_tokens=500,
            tool_call_overhead_tokens=80,
            summary_tokens=120,
        )
        print(
            f"  N={n:2d} items | JSON: {stats['json_turns']:2d} turns, {stats['json_total_tokens']:7d} tok "
            f"| CodeAct: {stats['codeact_turns']} turns, {stats['codeact_total_tokens']:5d} tok "
            f"| Saved: {stats['token_savings_ratio'] * 100:5.1f}%"
        )
    s50 = compare_json_vs_codeact_cost(50, 1000, 500)
    assert s50["token_savings_ratio"] > 0.99
    print()


if __name__ == "__main__":
    drill_blacklist_escape_vs_ast_gate()
    drill_json_quadratic_token_explosion()
    print("All codeact-agent-paradigm fault-injection drills observed and verified.")
