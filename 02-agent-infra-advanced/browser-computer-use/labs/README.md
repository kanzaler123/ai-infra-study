# Lab Kata · AXTree 语义压缩、坐标防漂移校验与浏览器会话池 (`browser-computer-use`)

- **硬件适配**：
  - Tier 0 (纯 Python stdlib，零外部浏览器依赖)：完整实现 Accessibility Tree 递归剪枝与 Set-of-Mark 索引压缩、归一化 `[0, 1000]` ↔ CSS/物理 DPI 坐标换算、TOCTOU 点击漂移校验器以及支持 Lease TTL 回收与状态清洗的 `BrowserSessionPool`。
- **文件清单**：
  - `exercise.py`：红→绿 TDD Kata 骨架（含 `# TODO(Kata)`）
  - `solution.py`：参考实现（供 `--mode solution` 验证）
  - `test_correctness.py`：5 项自动化正确性测试（通过 `LAB_TARGET` 切换目标）
  - `bugs.py`：生产故障注入演练（动态弹窗下移导致 TOCTOU 误点付款 + 会话池未清空 Cookie 引发跨租户登录态泄漏）

## Red → Green → Refactor 通关流程

```bash
# 1. 确认初始 RED [TODO]
python scripts/run-labs.py --node browser-computer-use

# 2. 编辑 ./labs/exercise.py，补全全部 TODO
# 3. 再次运行直到 5/5 PASS（GREEN）
python scripts/run-labs.py --node browser-computer-use

# 4. 演练点击漂移误点与跨租户 Cookie 串号事故
python scripts/run-labs.py --node browser-computer-use --mode bugs
```

## 三阶渐进提示（卡壳再点开）

<details>
<summary>提示 1：AXTree 递归剪枝时“统计总节点”与“向下传递可见性”</summary>

- `total_raw_nodes` 必须统计输入整棵树里所有被遍历到的原始节点数（包含不可见子树里的节点，这样才能反映真实压缩率）。
- 一旦父节点 `visible=False`，递归进入子节点时传入 `parent_visible=False`，整棵隐藏子树内的元素一律不得保留；视口交集条件为 `w > 0 and h > 0 and x + w > 0 and y + h > 0 and x < vw and y < vh`。

</details>

<details>
<summary>提示 2：TOCTOU 点击漂移校验的四个判定分支</summary>

在 `verify_click_grounding(target_elem, click_xy, latest_elements, max_drift_px)` 中：
1. 在 `latest_elements` 里筛选同 `(role, name)` 的候选；若无候选，返回 `{"ok": False, "reason": "stale_element_missing", "drift_px": float("inf")}`。
2. 取与原中心点欧氏距离最近的候选，计算 `drift_px = math.hypot(nx - ox, ny - oy)`；若 `drift_px > max_drift_px`，返回 `{"ok": False, "reason": "element_drifted", "drift_px": drift_px}`。
3. 检查 `click_xy` 是否落在最新元素的 `bbox = [x, y, w, h]` 内（`x <= cx <= x + w and y <= cy <= y + h`）；若不在，返回 `{"ok": False, "reason": "click_outside_target", "drift_px": drift_px}`；否则返回 `{"ok": True, "reason": "verified", "drift_px": drift_px}`。

</details>

<details>
<summary>提示 3：`BrowserSessionPool` 的租约过期自动回收与脏实例销毁</summary>

- 每次 `acquire(tenant_id, now)` 前先扫描活跃会话：凡 `in_use=True` 且 `now - sess["leased_at"] >= self.lease_ttl_s` 的超时僵尸会话，立刻清空其 `cookies`/`storage`/`tenant_id` 并设 `in_use=False` 回到空闲池。
- 优先复用空闲池中的干净实例（`reuse_count += 1`）；否则未达 `max_sessions` 时新建；已满则抛 `RuntimeError("browser session pool exhausted")`。
- `release(session_id, tainted=False)`：若 `tainted=True`，从池中彻底移除并递增 `destroyed_count`；否则强制清空 `cookies`/`storage` 并解绑 `tenant_id` 放回空闲池。

</details>
