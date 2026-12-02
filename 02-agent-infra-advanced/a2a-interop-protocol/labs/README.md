# Lab Kata · A2A Agent Card 发现、异步 Task 状态机与 JSON-RPC 服务器 (`a2a-interop-protocol`)

- **硬件适配**：
  - Tier 0 (纯 Python stdlib，零外部依赖)：手写兼容 A2A 核心协议的 Agent Card 校验器、按技能/流式/模态筛选的发现引擎、严格终态保护的 `A2ATaskStore`（含 `Artifact` 分块拼装）与 `A2AJsonRpcServer`（支持 `message/send`、`input-required` 多轮续跑、`tasks/get`、`tasks/cancel`）。
- **文件清单**：
  - `exercise.py`：红→绿 TDD Kata 骨架（含 `# TODO(Kata)`）
  - `solution.py`：参考实现（供 `--mode solution` 验证）
  - `test_correctness.py`：5 项自动化正确性测试（通过 `LAB_TARGET` 切换目标）
  - `bugs.py`：生产故障注入演练（终态 Task 晚到重试触发“僵尸复活”事故 + 同步黑盒包装丢失 `input-required` 多轮协商）

## Red → Green → Refactor 通关流程

```bash
# 1. 确认初始 RED [TODO]
python scripts/run-labs.py --node a2a-interop-protocol

# 2. 编辑 ./labs/exercise.py，补全全部 TODO
# 3. 再次运行直到 5/5 PASS（GREEN）
python scripts/run-labs.py --node a2a-interop-protocol

# 4. 演练终态覆盖与同步封装失效事故
python scripts/run-labs.py --node a2a-interop-protocol --mode bugs
```

## 三阶渐进提示（卡壳再点开）

<details>
<summary>提示 1：Agent Card 校验与多条件发现排序</summary>

1. `validate_agent_card` 需检查 `name`/`url`/`version` 均为非空字符串且 `url` 以 `http://` 或 `https://` 开头；`skills` 为非空列表且每个 skill 具备非空字符串 `id`、`name` 与非空字符串列表 `tags`。
2. `discover_matching_agents` 先跳过未通过 `validate_agent_card` 的非法名片；检查 `require_streaming` 时核对 `card.get("capabilities", {}).get("streaming") is True`；检查 `required_input_mode` 时优先看 skill 自身的 `inputModes`，缺失时回退到 `card.get("defaultInputModes", [])`。最后按 `card["name"]` 升序稳定排序返回。

</details>

<details>
<summary>提示 2：`A2ATaskStore` 严格状态转换表与 Artifact 增量拼装</summary>

- 定义合法转换表：
  - `submitted` -> `{"working", "canceled", "rejected", "failed"}`
  - `working` -> `{"input-required", "auth-required", "completed", "failed", "canceled"}`
  - `input-required` / `auth-required` -> `{"working", "canceled", "failed"}`
  - 四大终态（`completed` / `failed` / `canceled` / `rejected`）允许的下一状态为空集 `set()`！
- `add_artifact` 校验每个 part 的 `kind` 必在 `{"text", "file", "data"}` 中；当 `append=True` 且已有同 `artifactId` 时，将新 `parts` 直接追加到该 Artifact 的 `parts` 列表中。

</details>

<details>
<summary>提示 3：`A2AJsonRpcServer.handle_request` 的多轮 `input-required` 续跑与错误码</summary>

- `jsonrpc != "2.0"` 或缺少 `method` -> 返回错误码 `-32600`；未知方法 -> `-32601`；缺必要参数 -> `-32602`；任务不存在 -> `-32001`；非法状态迁移（如向已 `completed` 任务发 `message/send` 或 `tasks/cancel`） -> `-32002`。
- 处理 `message/send` 时：若 `taskId` 不存在则新建并 `submitted -> working`；若已存在且处于 `input-required` 则追加消息到 `history` 并 `input-required -> working`；再调用 `self.handler(task, message)` 依据返回的 `state`、`status_message`、`artifacts` 写入产物并完成本次状态跃迁。

</details>
