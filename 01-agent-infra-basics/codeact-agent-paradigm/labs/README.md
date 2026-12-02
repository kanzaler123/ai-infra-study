# Lab Kata · AST 白名单安全 CodeAct 执行器与 Token 账本 (`codeact-agent-paradigm`)

- **硬件适配**：
  - Tier 0 (纯 Python stdlib，零外部依赖)：完整实现代码块提取、AST 安全白名单校验（反 `__subclasses__` 逃逸）、持久化 REPL `SafeCodeActExecutor`（带工具调用次数熔断与 stdout 截断）以及 JSON vs CodeAct 多轮 Token 账本对比。
- **文件清单**：
  - `exercise.py`：红→绿 TDD Kata 骨架（含 `# TODO(Kata)`）
  - `solution.py`：参考实现（供 `--mode solution` 验证）
  - `test_correctness.py`：5 项自动化正确性测试（通过 `LAB_TARGET` 切换目标）
  - `bugs.py`：生产故障注入演练（正则黑名单被无 `import` dunder 链绕过 + 20 项串行 JSON 工具调用引发 50× Token 爆炸）

## Red → Green → Refactor 通关流程

```bash
# 1. 确认初始 RED [TODO]
python scripts/run-labs.py --node codeact-agent-paradigm

# 2. 编辑 ./labs/exercise.py，补全全部 TODO
# 3. 再次运行直到 5/5 PASS（GREEN）
python scripts/run-labs.py --node codeact-agent-paradigm

# 4. 演练黑名单逃逸与 JSON 轮次 Token 爆炸
python scripts/run-labs.py --node codeact-agent-paradigm --mode bugs
```

## 三阶渐进提示（卡壳再点开）

<details>
<summary>提示 1：AST 校验必须拦截的四类高危语法</summary>

1. `ast.Import` / `ast.ImportFrom` -> 直接拒绝；
2. `ast.Attribute` 且 `node.attr.startswith("_")` -> 斩断 `__class__` / `__bases__` / `__subclasses__` / `__globals__` 逃逸链；
3. `ast.Name` 且 `node.id` 在危险标识黑名单（`eval`, `exec`, `compile`, `__import__`, `open`, `getattr`, `setattr`, `delattr`, `globals`, `locals`, `vars`, `breakpoint`, `input`）内 -> 拒绝；
4. `ast.Call` 且 `isinstance(node.func, ast.Name)` -> 调用名必须在 `SAFE_BUILTINS | {"print"} | allowed_tools | local_defs | local_assigned_names` 中。

</details>

<details>
<summary>提示 2：持久化 REPL `state` 与工具调用预算熔断</summary>

在 `SafeCodeActExecutor.execute(code)` 中：
- 为每个工具包一层闭包 `wrapped(*args, **kwargs)`，每次调用前先递增 `tool_calls`，若 `tool_calls > self.max_tool_calls` 直接抛出 `RuntimeError("max_tool_calls exceeded")`；
- 执行环境采用浅拷贝 `env = {"__builtins__": SAFE_BUILTINS, "print": captured_print, **wrapped_tools, **self.state}`；仅当执行成功（未抛异常）时，把新产生且非 `_` 开头、非工具/内置键的变量写回 `self.state`，这样某步出错不会污染之前的合法状态！

</details>

<details>
<summary>提示 3：JSON 串行调用的等差数列二次方 Token 公式</summary>

JSON 串行模式下共执行 `num_items + 1` 轮 LLM 调用（`t = 0, 1, ..., num_items`）：
- 第 `t` 轮的输入 Token = `prompt_tokens + t * (tool_call_overhead_tokens + item_payload_tokens)`；
- 总输出 Token = `num_items * tool_call_overhead_tokens + summary_tokens`。
CodeAct 模式下固定仅 `2` 轮：
- Turn 1 输入 `prompt_tokens`，输出脚本 `2 * tool_call_overhead_tokens`；
- Turn 2 输入 `prompt_tokens + 2 * tool_call_overhead_tokens + summary_tokens`，输出最终答复 `summary_tokens`。

</details>
