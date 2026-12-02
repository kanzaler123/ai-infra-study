import importlib
import os
import unittest

mod = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))
extract_code_blocks = mod.extract_code_blocks
validate_codeact_ast = mod.validate_codeact_ast
SafeCodeActExecutor = mod.SafeCodeActExecutor
compare_json_vs_codeact_cost = mod.compare_json_vs_codeact_cost


class TestCodeActParadigm(unittest.TestCase):
    def test_extract_code_blocks(self):
        reply = (
            "先查询所有价格：\n"
            "```python\nx = [1, 2, 3]\nprint(sum(x))\n```\n"
            "再过滤：\n"
            "```py\ny = [i for i in x if i > 1]\n```\n"
            "无语言标签块：\n"
            "```\nprint(len(y))\n```"
        )
        blocks = extract_code_blocks(reply)
        self.assertEqual(len(blocks), 3)
        self.assertEqual(blocks[0], "x = [1, 2, 3]\nprint(sum(x))")
        self.assertEqual(blocks[2], "print(len(y))")
        self.assertEqual(extract_code_blocks("plain text without fences"), [])

    def test_ast_blocks_imports_dunders_and_forbidden_builtins(self):
        # Safe multi-tool loop passes
        safe = "vals = [get_price(i) for i in range(4)]\nprint(sum(vals))"
        self.assertEqual(validate_codeact_ast(safe, {"get_price"}), [])

        # Import blocked
        v_imp = validate_codeact_ast("import os\nos.system('id')", {"get_price"})
        self.assertTrue(any("import" in v.lower() for v in v_imp))

        # Classic no-import dunder escape blocked
        escape = "().__class__.__bases__[0].__subclasses__()"
        v_esc = validate_codeact_ast(escape, {"get_price"})
        self.assertGreaterEqual(len(v_esc), 3)
        self.assertTrue(any("dunder" in v.lower() or "private" in v.lower() for v in v_esc))

        # Forbidden reflection / eval / unknown calls blocked
        v_ref = validate_codeact_ast("getattr(x, 'y')\neval('1+1')\nsecret_tool()", {"get_price"})
        self.assertTrue(any("getattr" in v for v in v_ref))
        self.assertTrue(any("eval" in v for v in v_ref))
        self.assertTrue(any("secret_tool" in v for v in v_ref))

    def test_stateful_repl_persists_variables_and_isolates_errors(self):
        catalog = {1: 120, 2: 450, 3: 80, 4: 990}
        exe = SafeCodeActExecutor(tools={"get_price": lambda k: catalog[k]})

        r1 = exe.execute("prices = [get_price(k) for k in [1, 2, 3, 4]]\nprint('count:', len(prices))")
        self.assertTrue(r1["ok"])
        self.assertEqual(r1["tool_calls"], 4)
        self.assertIn("count: 4", r1["stdout"])
        self.assertIn("prices", r1["state_keys"])

        # Step 2 reuses `prices` from persistent state without re-calling tool
        r2 = exe.execute("high = [p for p in prices if p >= 400]\nprint('high_sum:', sum(high))")
        self.assertTrue(r2["ok"])
        self.assertEqual(r2["tool_calls"], 0)
        self.assertIn("high_sum: 1440", r2["stdout"])

        # Step 3 fails at runtime -> must NOT destroy previously committed state
        r3 = exe.execute("prices = 'corrupted'\nx = 1 / 0")
        self.assertFalse(r3["ok"])
        self.assertIn("ZeroDivisionError", r3["error"])
        self.assertEqual(exe.state["prices"], [120, 450, 80, 990])

    def test_tool_call_budget_and_stdout_truncation(self):
        exe = SafeCodeActExecutor(
            tools={"ping": lambda i: i * 2},
            max_stdout_chars=30,
            max_tool_calls=3,
        )
        r_over = exe.execute("res = [ping(i) for i in range(5)]")
        self.assertFalse(r_over["ok"])
        self.assertIn("max_tool_calls exceeded", r_over["error"])
        self.assertGreater(r_over["tool_calls"], 3)

        r_trunc = exe.execute("print('A' * 100)")
        self.assertTrue(r_trunc["ok"])
        self.assertTrue(r_trunc["stdout"].endswith("...[truncated]"))
        self.assertEqual(len(r_trunc["stdout"]), 30 + len("...[truncated]"))

    def test_json_vs_codeact_quadratic_token_savings(self):
        stats = compare_json_vs_codeact_cost(
            num_items=20,
            prompt_tokens=1000,
            item_payload_tokens=500,
            tool_call_overhead_tokens=80,
            summary_tokens=120,
        )
        self.assertEqual(stats["json_turns"], 21)
        self.assertEqual(stats["codeact_turns"], 2)
        self.assertGreater(stats["json_total_tokens"], 100_000)
        self.assertLess(stats["codeact_total_tokens"], 3_000)
        self.assertGreater(stats["token_savings_ratio"], 0.95)

        with self.assertRaises(ValueError):
            compare_json_vs_codeact_cost(0, 1000, 500)


if __name__ == "__main__":
    unittest.main()
