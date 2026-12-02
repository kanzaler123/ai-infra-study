"""Stage 0A · python-core-eng 红灯驱动 Kata 练习模板。

运行测试（初始应全部红灯 [TODO]）：
    python scripts/run-labs.py --node python-core-eng
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Iterable, Iterator, TypeVar

T = TypeVar("T")


@dataclass(frozen=True)
class ModelConfig:
    """不可变大模型推理配置，构造时自动执行参数边界校验。

    校验规则（违反任意一条均抛出 ValueError）：
    - `model`: 去除空白后必须非空字符串
    - `temperature`: 必须满足 `0.0 <= temperature <= 2.0`
    - `max_tokens`: 必须为大于 0 的整数（注意 bool 在 Python 中是 int 子类，需排除或校验）
    """

    model: str
    temperature: float = 0.7
    max_tokens: int = 1024
    stop: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        # TODO(Kata): 校验 model / temperature / max_tokens 合法性
        raise NotImplementedError("TODO(Kata): implement ModelConfig.__post_init__")

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> ModelConfig:
        """从外部字典安全构建 ModelConfig，禁止修改调用方传入的 raw 字典。

        若 raw 缺少必填项 `model` 应抛出 ValueError 或 KeyError；
        若 `stop` 为 list 等可迭代对象，应转为不可变 tuple[str, ...]。
        """
        # TODO(Kata): 从字典构建不可变 ModelConfig
        raise NotImplementedError("TODO(Kata): implement ModelConfig.from_dict")


def chunk_stream(items: Iterable[T], chunk_size: int) -> Iterator[list[T]]:
    """惰性流式分块器：将任意可迭代对象按固定大小切分为列表块产出。

    要求：
    1. 若 `chunk_size <= 0`，在调用 `chunk_stream(...)` 时立刻抛出 ValueError（不要等到 next() 才抛）。
    2. 严禁先将 `items` 全量转成 list，必须支持无限迭代器（O(chunk_size) 额外内存）。
    3. 最后一块若不足 `chunk_size` 且非空，也应如实产出；空输入不产出任何块。
    """
    # TODO(Kata): 立即校验 chunk_size 并返回惰性分块生成器
    raise NotImplementedError("TODO(Kata): implement chunk_stream")


class ManagedTimer:
    """异常安全的上下文计时器。

    用法：
        with ManagedTimer() as timer:
            do_work()
        print(timer.elapsed_ms, timer.succeeded)

    要求：
    - `__enter__` 记录起点时间（`time.perf_counter()`）并返回 self。
    - `__exit__` 计算 `elapsed_ms >= 0.0`；若无异常则 `succeeded = True`，有异常则 `succeeded = False`。
    - `__exit__` 必须返回 False，绝不吞掉代码块内抛出的异常。
    """

    def __init__(self) -> None:
        self.elapsed_ms: float = 0.0
        self.succeeded: bool = False
        self._start: float = 0.0

    def __enter__(self) -> ManagedTimer:
        # TODO(Kata): 记录起始 perf_counter 并返回 self
        raise NotImplementedError("TODO(Kata): implement ManagedTimer.__enter__")

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> bool:
        # TODO(Kata): 计算 elapsed_ms、设置 succeeded 并返回 False
        raise NotImplementedError("TODO(Kata): implement ManagedTimer.__exit__")


def retry_on_exception(
    max_attempts: int = 3,
    exceptions: tuple[type[BaseException], ...] = (Exception,),
) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """重试装饰器工厂。

    要求：
    1. 若 `max_attempts < 1`，立即抛出 ValueError。
    2. 仅捕获 `exceptions` 中指定的异常并重试，最多执行 `max_attempts` 次；若全部失败则重新抛出最后一次异常。
    3. 非 `exceptions` 类型的异常必须立即向外传播，不重试。
    4. 使用 `@functools.wraps(fn)` 保留被装饰函数的 `__name__` 和 `__doc__`。
    """
    # TODO(Kata): 实现带参数校验与 functools.wraps 的重试装饰器
    raise NotImplementedError("TODO(Kata): implement retry_on_exception")
