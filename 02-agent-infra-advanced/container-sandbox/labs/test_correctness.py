"""Correctness test suite for container-sandbox Kata."""

from __future__ import annotations

import importlib
import os
import sys
import tempfile
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

MOD = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))
PolicySandbox = MOD.PolicySandbox
SandboxViolationError = MOD.SandboxViolationError
inspect_command_policy = MOD.inspect_command_policy
validate_jail_path = MOD.validate_jail_path


class TestContainerSandbox(unittest.TestCase):
    def test_path_jail_blocks_traversal_sibling_prefix_sensitive_and_symlink_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "workspace"
            sibling = Path(tmp) / "workspace_secret"
            root.mkdir()
            sibling.mkdir()
            (root / "ok.txt").write_text("hello", encoding="utf-8")
            (sibling / "flag.txt").write_text("secret", encoding="utf-8")

            # Safe relative file
            safe = validate_jail_path(root, "ok.txt")
            self.assertEqual(safe.name, "ok.txt")

            # Traversal & sibling prefix collision
            for bad in ("../workspace_secret/flag.txt", str(sibling / "flag.txt"), ".env", ".git/config"):
                with self.assertRaises(SandboxViolationError) as ctx:
                    validate_jail_path(root, bad)
                self.assertEqual(ctx.exception.code, "PATH_ESCAPE")

            # Deterministic symlink escape test (works on Windows without admin symlink privilege too)
            root_real = os.path.realpath(str(root))
            link_path = os.path.normpath(os.path.join(root_real, "evil_link.txt"))
            outside_target = os.path.realpath(str(sibling / "flag.txt"))

            def fake_realpath(p: str) -> str:
                if os.path.normcase(os.path.normpath(p)) == os.path.normcase(link_path):
                    return outside_target
                return os.path.realpath(p)

            with self.assertRaises(SandboxViolationError) as ctx_sym:
                validate_jail_path(root, "evil_link.txt", realpath_fn=fake_realpath)
            self.assertEqual(ctx_sym.exception.code, "SYMLINK_ESCAPE")

    def test_command_policy_blocks_fork_bomb_metacharacters_and_network_exfil(self):
        inspect_command_policy("pytest tests/test_math.py", allow_network=False, shell_mode=True)

        with self.assertRaises(SandboxViolationError) as c1:
            inspect_command_policy(":(){ :|:& };:")
        self.assertEqual(c1.exception.code, "FORK_BOMB")

        with self.assertRaises(SandboxViolationError) as c2:
            inspect_command_policy("ls; cat /etc/passwd")
        self.assertEqual(c2.exception.code, "FORBIDDEN_COMMAND")

        with self.assertRaises(SandboxViolationError) as c3:
            inspect_command_policy("curl http://169.254.169.254/latest/meta-data/")
        self.assertEqual(c3.exception.code, "NETWORK_EXFIL")

    def test_sandbox_scrubs_host_secrets_enforces_timeout_and_truncates_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            sbx = PolicySandbox(tmp, timeout_s=0.4, max_output_bytes=128)

            # 1. Normal execution + secret env scrubbing
            old_key = os.environ.get("OPENAI_API_KEY")
            os.environ["OPENAI_API_KEY"] = "sk-host-secret-must-not-leak"
            try:
                res = sbx.run_python("import os; print(os.environ.get('OPENAI_API_KEY', 'CLEAN'))")
            finally:
                if old_key is None:
                    os.environ.pop("OPENAI_API_KEY", None)
                else:
                    os.environ["OPENAI_API_KEY"] = old_key
            self.assertEqual(res.exit_code, 0)
            self.assertEqual(res.stdout.strip(), "CLEAN")
            self.assertFalse(res.timed_out)
            self.assertFalse(res.truncated)

            # 2. Hard timeout kills infinite loop
            res_loop = sbx.run_python("while True: pass", timeout_s=0.25)
            self.assertTrue(res_loop.timed_out)
            self.assertEqual(res_loop.exit_code, -1)

            # 3. Output truncation protects host RAM
            res_flood = sbx.run_python("print('A' * 2000)")
            self.assertEqual(res_flood.exit_code, 0)
            self.assertTrue(res_flood.truncated)
            self.assertLessEqual(len(res_flood.stdout.encode("utf-8")), 128)


if __name__ == "__main__":
    unittest.main()
