"""Stage 0A · python-core-eng 自动化单元测试。"""

from __future__ import annotations

import dataclasses
import importlib
import itertools
import os
import time
import unittest

mod = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))


class TestPythonCoreEng(unittest.TestCase):
    def test_model_config_validation_immutability_and_from_dict(self) -> None:
        raw = {"model": "qwen2.5-7b", "temperature": 0.2, "max_tokens": 256, "stop": ["\n\n", "END"]}
        raw_snapshot = dict(raw)
        cfg = mod.ModelConfig.from_dict(raw)

        self.assertEqual(raw, raw_snapshot)
        self.assertEqual(cfg.model, "qwen2.5-7b")
        self.assertEqual(cfg.stop, ("\n\n", "END"))

        with self.assertRaises(dataclasses.FrozenInstanceError):
            cfg.temperature = 1.5  # type: ignore[misc]

        with self.assertRaises(ValueError):
            mod.ModelConfig(model="   ")
        with self.assertRaises(ValueError):
            mod.ModelConfig(model="gpt-4o", temperature=2.5)
        with self.assertRaises(ValueError):
            mod.ModelConfig(model="gpt-4o", max_tokens=0)

    def test_chunk_stream_is_truly_lazy_on_infinite_iterator(self) -> None:
        with self.assertRaises(ValueError):
            mod.chunk_stream([1, 2, 3], 0)

        # 无限流如果内部错误调用了 list(items)，这里会直接挂死或 OOM
        infinite = itertools.count(1)
        chunks = mod.chunk_stream(infinite, 3)
        self.assertEqual(next(chunks), [1, 2, 3])
        self.assertEqual(next(chunks), [4, 5, 6])

        # 有限非整除流与空流
        self.assertEqual(list(mod.chunk_stream([10, 20, 30, 40, 50], 2)), [[10, 20], [30, 40], [50]])
        self.assertEqual(list(mod.chunk_stream([], 4)), [])

    def test_managed_timer_success_and_exception_propagation(self) -> None:
        with mod.ManagedTimer() as ok_timer:
            time.sleep(0.01)
        self.assertTrue(ok_timer.succeeded)
        self.assertGreaterEqual(ok_timer.elapsed_ms, 5.0)

        err_timer = mod.ManagedTimer()
        with self.assertRaises(KeyError):
            with err_timer:
                raise KeyError("boom")
        self.assertFalse(err_timer.succeeded)
        self.assertGreaterEqual(err_timer.elapsed_ms, 0.0)

    def test_retry_on_exception_recovery_exhaustion_and_wraps(self) -> None:
        with self.assertRaises(ValueError):
            mod.retry_on_exception(max_attempts=0)

        calls = {"n": 0}

        @mod.retry_on_exception(max_attempts=3, exceptions=(RuntimeError,))
        def flaky_fetch(x: int) -> int:
            """Fetch helper docstring."""
            calls["n"] += 1
            if calls["n"] < 3:
                raise RuntimeError("transient")
            return x * 10

        self.assertEqual(flaky_fetch.__name__, "flaky_fetch")
        self.assertEqual(flaky_fetch.__doc__, "Fetch helper docstring.")
        self.assertEqual(flaky_fetch(7), 70)
        self.assertEqual(calls["n"], 3)

        # 不匹配的异常类型不得重试，应立刻传播
        bad_calls = {"n": 0}

        @mod.retry_on_exception(max_attempts=4, exceptions=(RuntimeError,))
        def type_mismatch() -> None:
            bad_calls["n"] += 1
            raise ValueError("fatal client error")

        with self.assertRaises(ValueError):
            type_mismatch()
        self.assertEqual(bad_calls["n"], 1)

    def test_pipeline_integration(self) -> None:
        cfg = mod.ModelConfig.from_dict({"model": "mini-llm", "max_tokens": 128})
        attempts = {"count": 0}

        @mod.retry_on_exception(max_attempts=2, exceptions=(ConnectionError,))
        def process_chunk(chunk: list[int]) -> int:
            attempts["count"] += 1
            if attempts["count"] == 1:
                raise ConnectionError("blip")
            return sum(chunk)

        with mod.ManagedTimer() as t:
            out = [process_chunk(c) for c in mod.chunk_stream(range(1, 6), 2)]

        self.assertEqual(cfg.model, "mini-llm")
        self.assertTrue(t.succeeded)
        self.assertEqual(out, [3, 7, 5])


if __name__ == "__main__":
    unittest.main()
