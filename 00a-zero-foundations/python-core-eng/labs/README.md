# Lab · Python 工程核心语法 Kata (`python-core-eng`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，零外部依赖）
- **红灯/绿灯验证**：`python scripts/run-labs.py --node python-core-eng`
- **参考答案自检**：`python scripts/run-labs.py --node python-core-eng --mode solution --no-record`
- **故障演练观察**：`python scripts/run-labs.py --node python-core-eng --mode bugs`

## Kata 动手步骤

1. 先运行 `python scripts/run-labs.py --node python-core-eng`，确认初始为 **`[TODO]` 红灯**。
2. 打开 `exercise.py`，依次实现 4 个高频工程组件：
   - `ModelConfig`：不可变 `@dataclass(frozen=True)`，带 `__post_init__` 参数边界校验与不污染输入字典的 `from_dict(raw)` 类方法。
   - `chunk_stream(items, chunk_size)`：惰性分块生成器，**禁止**先 `list(items)`，必须能在无限迭代器上 $O(\text{chunk\_size})$ 内存工作。
   - `ManagedTimer`：上下文管理器，用 `time.perf_counter()` 记录 `elapsed_ms` 与 `succeeded` 状态，且绝不吞掉代码块内抛出的异常。
   - `retry_on_exception(max_attempts, exceptions)`：带参数的重试装饰器工厂，用 `@functools.wraps` 保留函数元信息，仅重试指定异常类型。
3. 跑通 5/5 单元测试绿灯！

## 分级提示（卡壳时再展开）

<details>
<summary>提示 1：ModelConfig.from_dict 如何做到不可变且不修改原始 raw 字典？</summary>

- 读取 `raw["model"]`、`raw.get("temperature", 0.7)`、`raw.get("max_tokens", 1024)`、`raw.get("stop", ())`。
- 用 `tuple(raw_stop)` 把传入的 `list` 转成不可变 `tuple`，绝对不要调用 `raw.pop(...)`！
- 校验规则写在 `__post_init__` 中，这样无论直接 `ModelConfig(...)` 还是 `ModelConfig.from_dict(...)` 都会统一执行校验。

</details>

<details>
<summary>提示 2：为什么 chunk_stream 必须在迭代之前先检查 chunk_size <= 0？</summary>

- 注意 Python 生成器函数的“延迟执行陷阱”：如果直接把 `if chunk_size <= 0: raise ValueError` 写在含 `yield` 的函数体里，调用 `chunk_stream(items, 0)` 时**不会立刻抛错**，要等到第一次 `next()` 才会触发！
- 解法：把 `chunk_stream` 拆成一个外层校验函数（立刻检查 `chunk_size <= 0` 抛 `ValueError`），校验通过后返回内层生成器 `_gen()`。

</details>

<details>
<summary>提示 3：retry_on_exception 的三层嵌套结构怎么写？</summary>

- 外层：`def retry_on_exception(max_attempts=3, exceptions=(Exception,)):` —— 先校验 `max_attempts >= 1`（否则抛 `ValueError`）。
- 中层：`def decorator(fn):` —— 接收目标函数，用 `@functools.wraps(fn)` 修饰内层 `wrapper`。
- 内层：`def wrapper(*args, **kwargs):` —— 循环 `for attempt in range(1, max_attempts + 1): try: return fn(...) except exceptions: if attempt == max_attempts: raise`。非匹配异常会自动直接穿透，不触发重试。

</details>

## 故障演练 (`bugs.py`) 说明

运行 `python scripts/run-labs.py --node python-core-eng --mode bugs` 可直观看到两个高频 Python 工程坑点：
1. **Bug 1（可变默认参数串台）**：`def add_message(msg, history=[])` 导致 Alice 和 Bob 两位用户的聊天记录互相泄漏。
2. **Bug 2（浅拷贝篡改共享嵌套字典）**：`cfg2 = cfg1.copy()` 后修改 `cfg2["headers"]["X-User"]`，意外把 `cfg1` 的请求头也一起改坏。
