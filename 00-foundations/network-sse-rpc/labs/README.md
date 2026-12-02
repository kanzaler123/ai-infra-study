# Lab Kata · SSE 流式帧解析与 JSON-RPC 2.0 路由 (`network-sse-rpc`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，零外部依赖）
- **文件清单**：
  - `exercise.py`：你的红→绿 TDD Kata 骨架（含 `# TODO(Kata)`）
  - `solution.py`：参考实现（供 `--mode solution` 对照）
  - `test_correctness.py`：4 项自动化正确性测试（通过 `LAB_TARGET` 切换目标）
  - `bugs.py`：线协议故障注入演练（SSE 拆包丢失多行载荷 + JSON-RPC 缺失 `id` 错位配对）

## Red → Green → Refactor 通关流程

```bash
# 1. 确认初始 RED [TODO]
python scripts/run-labs.py --node network-sse-rpc

# 2. 编辑 ./labs/exercise.py，补全 SSEParser、JSON-RPC 编解码与 JsonRpcResponseRouter
# 3. 验证 4/4 PASS（GREEN）
python scripts/run-labs.py --node network-sse-rpc

# 4. 运行故障注入演练
python scripts/run-labs.py --node network-sse-rpc --mode bugs

# 5. 对照参考答案
python scripts/run-labs.py --node network-sse-rpc --mode solution --no-record
```

## 三阶渐进提示（卡壳再点开）

<details>
<summary>提示 1：为什么必须在拼接后再替换 `\r\n`？</summary>

TCP 字节流可能在任意字节位置切包——如果上一包末尾是 `"\r"`、下一包开头是 `"\n"`，先对单个 chunk 做 `.replace("\r\n", "\n")` 会漏掉这个跨包换行！先 `self._buf = (self._buf + chunk).replace("\r\n", "\n")`，再循环 `while "\n\n" in self._buf:` 切帧即可根治。

</details>

<details>
<summary>提示 2：WHATWG SSE 规范里的“单空格剥离”规则</summary>

用 `field, sep, val = line.partition(":")` 拆分字段后，规范要求**最多只剥离冒号后的一个空格**（`if sep and val.startswith(" "): val = val[1:]`），千万不要用 `val.lstrip()`，否则 `data:  indented` 会丢掉原本合法的缩进空格。

</details>

<details>
<summary>提示 3：JSON-RPC 2.0 的 `Notification` 与乱序 `id` 路由</summary>

`Notification` 严禁携带 `"id"` 字段；在 `JsonRpcResponseRouter.feed_line()` 中，先检查 `"id" not in msg and "method" in msg` 归类为 `notification`，其余回包严格查 `msg.get("id") in self._pending` 并移入 `self._resolved[req_id]`，未知 ID 记入 `unknown_responses` 防止静默丢包。

</details>
