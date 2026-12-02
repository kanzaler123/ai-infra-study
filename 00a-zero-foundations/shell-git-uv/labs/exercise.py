"""Stage 0A · shell-git-uv 红灯驱动 Kata 练习模板。

运行测试（初始应全部红灯 [TODO]）：
    python scripts/run-labs.py --node shell-git-uv
"""

from __future__ import annotations


def parse_dotenv(text: str) -> dict[str, str]:
    """解析标准 .env 配置文本为字典。

    规则：
    1. 忽略空行与以 `#` 开头的注释行。
    2. 支持可选的 `export ` 前缀（例如 `export API_KEY=abc`）。
    3. 仅按第一个 `=` 拆分键值（值中可包含 `=`）；若非空非注释行缺少 `=` 或键为空，抛出 ValueError。
    4. 若值被成对单引号 `'...'` 或双引号 `"..."` 包裹，剥离外层引号，且保留引号内部的 `#`（引号后的 `# ...` 视为行尾注释忽略）。
    5. 若值未被引号包裹，剔除 `#` 及之后的行尾注释并去除首尾空白。
    """
    # TODO(Kata): 实现健壮的 .env 解析逻辑
    raise NotImplementedError("TODO(Kata): implement parse_dotenv")


def resolve_executable(
    cmd: str,
    path_env: str,
    existing_files: set[str],
    sep: str = ":",
) -> str | None:
    """模拟操作系统 Shell 按 PATH 环境变量查找可执行文件。

    规则：
    1. 所有路径统一以 `/` 规范化比较（去除目录末尾多余 `/`）。
    2. 如果 `cmd` 本身包含 `/`（已是显式路径），直接检查规范化后的 `cmd` 是否在 `existing_files` 中。
    3. 否则按 `sep` 拆分 `path_env`，跳过空段，依次检查 `<dir>/<cmd>`，返回第一个命中的路径。
    4. 全部未命中则返回 None。
    """
    # TODO(Kata): 按 PATH 从左到右查找首个存在的可执行文件路径
    raise NotImplementedError("TODO(Kata): implement resolve_executable")


def check_lockfile_drift(
    declared: dict[str, str],
    locked: dict[str, str],
) -> dict[str, list[str]]:
    """对比 pyproject.toml 声明的依赖约束与 uv.lock 锁定的精确版本。

    参数：
        declared: 形如 `{"httpx": ">=0.27.0", "pydantic": "~=2.6.0", "uvicorn": "==0.30.1"}`。
                  支持逗号组合约束（如 `">=1.2.0,<2.0.0"`），支持运算符 `==`, `>=`, `<=`, `>`, `<`, `~=`。
        locked:   形如 `{"httpx": "0.27.2", "pydantic": "2.7.0", "anyio": "4.3.0"}`。

    返回：
        包含三个已按字母排序的列表的字典：
        - `"missing"`: declared 中存在但 locked 中缺失的包名
        - `"extra"`: locked 中存在但 declared 中未声明的包名（如传递依赖或残留包）
        - `"incompatible"`: 两边都存在，但 locked 版本不满足 declared 约束的包名
    """
    # TODO(Kata): 实现语义化版本号解析与约束校验，注意 "1.10.0" > "1.2.0"
    raise NotImplementedError("TODO(Kata): implement check_lockfile_drift")


def build_commit_graph_ancestry(
    commits: dict[str, list[str]],
    head: str,
) -> list[str]:
    """从 HEAD 出发遍历 Git Commit DAG，返回所有可达提交的去重 BFS 序列。

    参数：
        commits: `{commit_sha: [parent_sha, ...]}`，合并提交有 2 个父节点，根提交为 `[]`。
        head:    起始 Commit SHA；若 `head` 不在 `commits` 中，抛出 KeyError。

    返回：
        以 `head` 为首元素、按广度优先（BFS）顺序发现且不重复的可达 Commit SHA 列表。
    """
    # TODO(Kata): 使用队列与 visited 集合实现 Git Commit DAG 祖先遍历
    raise NotImplementedError("TODO(Kata): implement build_commit_graph_ancestry")
