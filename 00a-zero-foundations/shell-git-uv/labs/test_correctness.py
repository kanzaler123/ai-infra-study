"""Stage 0A · shell-git-uv 自动化单元测试。"""

from __future__ import annotations

import importlib
import os
import unittest

mod = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))


class TestShellGitUv(unittest.TestCase):
    def test_parse_dotenv_handles_quotes_comments_and_export(self) -> None:
        raw = """
        # Top comment
        export OPENAI_API_KEY="sk-test-abc=123#notcomment" # inline comment after quote
        MODEL_NAME = gpt-4o-mini   # trailing comment
        RAW_SINGLE='hello # world'
        BASE_URL=https://api.example.com/v1?a=1&b=2
        """
        parsed = mod.parse_dotenv(raw)
        self.assertEqual(parsed["OPENAI_API_KEY"], "sk-test-abc=123#notcomment")
        self.assertEqual(parsed["MODEL_NAME"], "gpt-4o-mini")
        self.assertEqual(parsed["RAW_SINGLE"], "hello # world")
        self.assertEqual(parsed["BASE_URL"], "https://api.example.com/v1?a=1&b=2")

    def test_parse_dotenv_rejects_malformed_lines(self) -> None:
        with self.assertRaises(ValueError):
            mod.parse_dotenv("INVALID_LINE_NO_EQUALS")
        with self.assertRaises(ValueError):
            mod.parse_dotenv("=missing_key")

    def test_resolve_executable_respects_path_order_and_shadowing(self) -> None:
        fs = {
            "/usr/bin/python",
            "/project/.venv/bin/python",
            "/usr/local/bin/uv",
        }
        # System path first -> shadowed by system python
        self.assertEqual(
            mod.resolve_executable("python", "/usr/bin:/project/.venv/bin", fs),
            "/usr/bin/python",
        )
        # Venv path first -> resolves to project venv
        self.assertEqual(
            mod.resolve_executable("python", ":/project/.venv/bin/:/usr/bin", fs),
            "/project/.venv/bin/python",
        )
        # Direct explicit path & missing binary
        self.assertEqual(
            mod.resolve_executable("/usr/local/bin/uv", "/usr/bin", fs),
            "/usr/local/bin/uv",
        )
        self.assertIsNone(mod.resolve_executable("nonexistent", "/usr/bin:/usr/local/bin", fs))

    def test_check_lockfile_drift_semver_and_constraints(self) -> None:
        declared = {
            "httpx": ">=0.27.0,<1.0.0",
            "pydantic": "~=2.6.0",
            "numpy": ">=1.2.0",
            "uvicorn": "==0.30.1",
            "pytest": ">=8.0.0",
        }
        locked = {
            "httpx": "0.28.1",      # ok
            "pydantic": "2.7.0",    # incompatible with ~=2.6.0 (needs <2.7.0)
            "numpy": "1.10.0",      # ok (1.10.0 > 1.2.0; string compare bug fails here!)
            "uvicorn": "0.30.0",    # incompatible with ==0.30.1
            "anyio": "4.4.0",       # extra transitive dep
        }
        report = mod.check_lockfile_drift(declared, locked)
        self.assertEqual(report["missing"], ["pytest"])
        self.assertEqual(report["extra"], ["anyio"])
        self.assertEqual(report["incompatible"], ["pydantic", "uvicorn"])

    def test_build_commit_graph_ancestry_with_merge_and_diamond(self) -> None:
        #   c0
        #  /  \
        # c1  c2
        #  \  /
        #   c3 (merge) -> c4 (HEAD), plus unreachable branch c9
        commits = {
            "c0": [],
            "c1": ["c0"],
            "c2": ["c0"],
            "c3": ["c1", "c2"],
            "c4": ["c3"],
            "c9": ["c0"],
        }
        ancestry = mod.build_commit_graph_ancestry(commits, "c4")
        self.assertEqual(ancestry, ["c4", "c3", "c1", "c2", "c0"])
        self.assertNotIn("c9", ancestry)

        with self.assertRaises(KeyError):
            mod.build_commit_graph_ancestry(commits, "deadbeef")


if __name__ == "__main__":
    unittest.main()
