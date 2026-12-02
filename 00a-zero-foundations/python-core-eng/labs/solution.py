"""Stage 0A · python-core-eng 参考实现（纯 Python 标准库，零外部依赖）。"""

from __future__ import annotations

import functools
import time
from dataclasses import dataclass
from typing import Any, Callable, Iterable, Iterator, TypeVar

T = TypeVar("T")


@dataclass(frozen=True)
class ModelConfig:
    """不可变大模型推理配置，构造时自动执行参数边界校验。"""

    model: str
    temperature: float = 0.7
    max_tokens: int = 1024
    stop: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.model, str) or not self.model.strip():
            raise ValueError("model must be a non-empty string")
        if isinstance(self.temperature, bool) or not (0.0 <= float(self.temperature) <= 2.0):
            raise ValueError(f"temperature must be within [0.0, 2.0], got {self.temperature!r}")
        if isinstance(self.max_tokens, bool) or not isinstance(self.max_tokens, int) or self.max_tokens <= 0:
            raise ValueError(f"max_tokens must be a positive int, got {self.max_tokens!r}")
        if not isinstance(self.stop, tuple):
            raise ValueError("stop must be a tuple of strings")

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> ModelConfig:
        """从外部字典安全构建 ModelConfig，绝不修改输入字典。"""
        if "model" not in raw:
            raise ValueError("Missing required field: 'model'")
        stop_raw = raw.get("stop", ())
        if isinstance(stop_raw, str):
            stop_tuple = (stop_raw,)
        else:
            stop_tuple = tuple(stop_raw)
        return cls(
            model=raw["model"],
            temperature=raw.get("temperature", 0.7),
            max_tokens=raw.get("max_tokens", 1024),
            stop=stop_tuple,
        )


def chunk_stream(items: Iterable[T], chunk_size: int) -> Iterator[list[T]]:
    """惰性流式分块器：立即校验 chunk_size，按需 O(chunk_size) 内存产出块。"""
    if isinstance(chunk_size, bool) or not isinstance(chunk_size, int) or chunk_size <= 0:
        raise ValueError(f"chunk_size must be > 0, got {chunk_size!r}")

    def _generator() -> Iterator[list[T]]:
        buf: list[T] = []
        for item in items:
            buf.append(item)
            if len(buf) == chunk_size:
                yield buf
                buf = []
        if buf:
            yield buf

    return _generator()


class ManagedTimer:
    """异常安全的上下文计时器。"""

    def __init__(self) -> None:
        self.elapsed_ms: float = 0.0
        self.succeeded: bool = False
        self._start: float = 0.0

    def __enter__(self) -> ManagedTimer:
        self._start = time.perf_counter()
        self.succeeded = False
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> bool:
        self.elapsed_ms = (time.perf_counter() - self._start) * 1000.0
        self.succeeded = exc_type is None
        return False


def retry_on_exception(
    max_attempts: int = 3,
    exceptions: tuple[type[BaseException], ...] = (Exception,),
) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """重试装饰器工厂。"""
    if isinstance(max_attempts, bool) or not isinstance(max_attempts, int) or max_attempts < 1:
        raise ValueError(f"max_attempts must be >= 1, got {max_attempts!r}")

    def decorator(fn: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(fn)
        def wrapper(*args: Any, **kwargs: Any) -> T:
            for attempt in range(1, max_attempts + 1):
                try:
                    return fn(*args, **kwargs)
                except exceptions:
                    if attempt == max_attempts:
                        raise
            raise AssertionError("Unreachable")  # pragma: no cover

        return wrapper

    return decorator
