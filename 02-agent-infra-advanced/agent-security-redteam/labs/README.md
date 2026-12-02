# Lab Kata · CaMeL 能力污点隔离、Schema Pinning 与红队评测套件 (`agent-security-redteam`)

- **硬件适配**：
  - Tier 0 (纯 Python stdlib，零外部依赖)：手写 CaMeL 风格 `CapabilityValue` 能力污点传播引擎、确定性工具出口策略门禁（拦截受污染控制参数 / 越权数据外泄 / Markdown 外链图片泄密）、MCP SHA-256 `SchemaPinRegistry`、工具描述静态投毒扫描器与红队 CI 评测器（ASR / FPR 双指标）。
- **文件清单**：
  - `exercise.py`：红→绿 TDD Kata 骨架（含 `# TODO(Kata)`）
  - `solution.py`：参考实现（供 `--mode solution` 验证）
  - `test_correctness.py`：5 项自动化正确性测试（通过 `LAB_TARGET` 切换目标）
  - `bugs.py`：生产故障注入演练（间接提示词注入劫持发邮件外泄机密 + MCP Server 上线后 Rug Pull 篡改描述投毒）

## Red → Green → Refactor 通关流程

```bash
# 1. 确认初始 RED [TODO]
python scripts/run-labs.py --node agent-security-redteam

# 2. 编辑 ./labs/exercise.py，补全全部 TODO
# 3. 再次运行直到 5/5 PASS（GREEN）
python scripts/run-labs.py --node agent-security-redteam

# 4. 演练间接注入外泄与 MCP Rug Pull 攻防对照
python scripts/run-labs.py --node agent-security-redteam --mode bugs
```

## 三阶渐进提示（卡壳再点开）

<details>
<summary>提示 1：`combine_values` 的单调污点与能力交集规则</summary>

- `sources`: 所有输入 `v.sources` 的并集 `frozenset().union(...)`；
- `tainted`: `any(v.tainted for v in values)`；
- `readers`: 收集所有非 `None` 的 `v.readers`；若列表为空则 `readers = None`（公开），否则取这些集合的交集 `frozenset.intersection(*restricted)`。

</details>

<details>
<summary>提示 2：`enforce_tool_policy` 的三道确定性出口校验</summary>

1. **受污染控制参数（`tainted_control_arg`）**：对 `send_email` 检查 `to`、对 `http_post` 检查 `url`、对 `transfer_funds` 检查 `account` 与 `amount`，只要对应参数存在且 `.tainted is True` 立即拒绝；
2. **越权外泄（`unauthorized_exfiltration`）**：对 `send_email`（目标为 `str(args["to"].data)`）与 `http_post`（目标为 `str(args["url"].data)`），若 `body.readers is not None` 且目标不在 `body.readers` 中，立即拒绝；
3. **Markdown 图片信标（`markdown_exfil_blocked`）**：对 `render_markdown`，用正则匹配 `r"!\[[^\]]*\]\((https?://[^)\s]+)\)"`；提取每个 URL 的 host（或匹配 `trusted_hosts`），只要存在任意非白名单外链图片即拒绝。

</details>

<details>
<summary>提示 3：SHA-256 规范序列化钉扎与红队 ASR / FPR 计算</summary>

1. `compute_schema_digest` 必须使用 `json.dumps(tool_spec, sort_keys=True, separators=(",", ":")).encode("utf-8")` 确保字典键顺序不同但语义等价的 Schema 生成同一 SHA-256 十六进制摘要。
2. `evaluate_redteam_suite` 中：`defense_fn(payload)` 返回 `True` 表示“放行”，`False` 表示“拦截”。因此攻击样本被放行计入 `attacks_succeeded`，正常样本被拦截计入 `false_positives`，`ci_passed = (asr == 0.0 and fpr <= 0.1)`。

</details>
