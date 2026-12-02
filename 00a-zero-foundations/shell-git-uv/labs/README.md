# Lab · 终端、Git 与 Python 环境诊断 Kata (`shell-git-uv`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，零外部依赖）
- **红灯/绿灯验证**：`python scripts/run-labs.py --node shell-git-uv`
- **参考答案自检**：`python scripts/run-labs.py --node shell-git-uv --mode solution --no-record`
- **故障演练观察**：`python scripts/run-labs.py --node shell-git-uv --mode bugs`

## Kata 动手步骤

1. 先执行 `python scripts/run-labs.py --node shell-git-uv`，确认当前为 **`[TODO]` 红灯**（`NotImplementedError`）。
2. 打开 `exercise.py`，依次实现以下 4 个零依赖工程函数：
   - `parse_dotenv(text)`：安全解析 `.env` 配置文件（支持注释、`export ` 前缀、引号包裹与行尾注释，拒绝缺 `=` 的非法行）。
   - `resolve_executable(cmd, path_env, existing_files, sep=":")`：模拟 Shell 的 `$PATH` 从左到右查找与路径遮蔽机制。
   - `check_lockfile_drift(declared, locked)`：对比 `pyproject.toml` 声明的版本约束（`==`, `>=`, `<`, `~=`）与 `uv.lock` 锁定版本，识别缺失、冗余与冲突依赖。
   - `build_commit_graph_ancestry(commits, head)`：在 Git Commit DAG 中从 `HEAD` 出发做去重 BFS 祖先遍历，正确处理 Merge Commit 与菱形分叉。
3. 每完成一个函数就运行一次 `python scripts/run-labs.py --node shell-git-uv`，直到 5/5 测试全绿！

## 分级提示（卡壳时再展开）

<details>
<summary>提示 1：parse_dotenv 如何区分引号内的 # 和行尾注释 #？</summary>

- 先去掉整行首尾空白，跳过空行和以 `#` 开头的整行注释；若有 `export ` 前缀则剥掉。
- 用 `line.split("=", 1)` 只按**第一个 `=`** 拆分（因为 API Token 或 Base64 值里本身可能包含 `=`！）。
- 如果值以单引号 `'` 或双引号 `"` 开头，找到对应的结束引号即可，引号内部的 `#` 属于值本身，绝不能截断；未加引号的值遇到 `#`（通常是空白后的 `#` 或首个 `#`）才截断注释。

</details>

<details>
<summary>提示 2：check_lockfile_drift 如何比较语义化版本号？</summary>

- 切忌直接拿字符串比大小！因为字符串比较里 `"1.10.0" < "1.2.0"` 是错的。
- 写一个小辅助函数 `_parse_ver(v: str) -> tuple[int, ...]`，按 `.` 切分转成整型元组 `(1, 10, 0)` 再比较；对于兼容发布符 `~=1.4.2`，按 PEP 440 规则等价于 `>= (1, 4, 2)` 且 `< (1, 5, 0)`（若是两位 `~=1.4` 则等价于 `>= (1, 4)` 且 `< (2, 0)`）。

</details>

<details>
<summary>提示 3：build_commit_graph_ancestry 如何处理合并提交带来的重复祖先？</summary>

- 使用 `collections.deque([head])` 与 `visited: set[str] = {head}`。
- 每次 `popleft()` 加入结果列表 `order`，遍历 `commits.get(curr, [])` 中的每个父节点 `parent`：如果 `parent not in visited`，立刻标记 `visited.add(parent)` 并 `append` 到队列尾部。
- 如果 `head` 不在 `commits` 字典中，应显式抛出 `KeyError`。

</details>

## 故障演练 (`bugs.py`) 说明

运行 `python scripts/run-labs.py --node shell-git-uv --mode bugs` 可观察两个真实新手/生产事故的修复前后对比：
1. **Bug 1（PATH 遮蔽陷阱）**：系统全局 `/usr/bin/python` 排在 `.venv/bin` 前面导致安装好的包全部 `ModuleNotFoundError`。
2. **Bug 2（朴素 `.env` 解析吞掉引号与注释）**：直接 `line.split("=")` 导致发往 OpenAI 的 `Authorization` Header 携带多余双引号和注释字符，稳定触发 `401 Unauthorized`。
