"""Stage 0A · shell-git-uv 参考实现（纯 Python 标准库，零外部依赖）。"""

from __future__ import annotations

from collections import deque


def parse_dotenv(text: str) -> dict[str, str]:
    """解析标准 .env 配置文本为字典。"""
    result: dict[str, str] = {}
    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        if "=" not in line:
            raise ValueError(f"Line {lineno} is missing '=': {raw_line!r}")

        key, raw_val = line.split("=", 1)
        key = key.strip()
        if not key:
            raise ValueError(f"Line {lineno} has empty key: {raw_line!r}")

        val = raw_val.strip()
        if val and val[0] in ("'", '"'):
            quote = val[0]
            end_idx = val.find(quote, 1)
            if end_idx == -1:
                raise ValueError(f"Line {lineno} has unclosed quote {quote}: {raw_line!r}")
            trailing = val[end_idx + 1 :].strip()
            if trailing and not trailing.startswith("#"):
                raise ValueError(f"Line {lineno} has unexpected trailing characters: {trailing!r}")
            parsed_val = val[1:end_idx]
        else:
            if "#" in val:
                val = val.split("#", 1)[0].rstrip()
            parsed_val = val

        result[key] = parsed_val
    return result


def resolve_executable(
    cmd: str,
    path_env: str,
    existing_files: set[str],
    sep: str = ":",
) -> str | None:
    """模拟操作系统 Shell 按 PATH 环境变量查找可执行文件。"""
    if not cmd:
        return None
    normalized_files = {f.replace("\\", "/") for f in existing_files}
    norm_cmd = cmd.replace("\\", "/")
    if "/" in norm_cmd:
        return norm_cmd if norm_cmd in normalized_files else None

    for segment in path_env.split(sep):
        directory = segment.strip().replace("\\", "/").rstrip("/")
        if not directory:
            continue
        candidate = f"{directory}/{norm_cmd}"
        if candidate in normalized_files:
            return candidate
    return None


def _parse_version(ver: str) -> tuple[int, ...]:
    parts = [p.strip() for p in ver.strip().split(".")]
    if not parts or any(not p.isdigit() for p in parts):
        raise ValueError(f"Invalid semantic version: {ver!r}")
    return tuple(int(p) for p in parts)


def _pad_versions(a: tuple[int, ...], b: tuple[int, ...]) -> tuple[tuple[int, ...], tuple[int, ...]]:
    n = max(len(a), len(b))
    return a + (0,) * (n - len(a)), b + (0,) * (n - len(b))


def _satisfies_single(locked_ver: tuple[int, ...], clause: str) -> bool:
    clause = clause.strip()
    if not clause:
        return True
    for op in ("==", ">=", "<=", "~=", ">", "<"):
        if clause.startswith(op):
            target = _parse_version(clause[len(op) :])
            lv, tv = _pad_versions(locked_ver, target)
            if op == "==":
                return lv == tv
            if op == ">=":
                return lv >= tv
            if op == "<=":
                return lv <= tv
            if op == ">":
                return lv > tv
            if op == "<":
                return lv < tv
            if op == "~=":
                if len(target) < 2:
                    raise ValueError(f"Compatible release '~=' requires at least major.minor: {clause!r}")
                upper = target[:-2] + (target[-2] + 1,) + (0,)
                lv_u, uv = _pad_versions(locked_ver, upper)
                return lv >= tv and lv_u < uv
    raise ValueError(f"Unsupported version constraint: {clause!r}")


def check_lockfile_drift(
    declared: dict[str, str],
    locked: dict[str, str],
) -> dict[str, list[str]]:
    """对比 pyproject.toml 声明的依赖约束与 uv.lock 锁定的精确版本。"""
    missing: list[str] = []
    extra: list[str] = []
    incompatible: list[str] = []

    for pkg, spec in declared.items():
        if pkg not in locked:
            missing.append(pkg)
            continue
        locked_ver = _parse_version(locked[pkg])
        clauses = [c.strip() for c in spec.split(",") if c.strip()]
        if not all(_satisfies_single(locked_ver, c) for c in clauses):
            incompatible.append(pkg)

    for pkg in locked:
        if pkg not in declared:
            extra.append(pkg)

    return {
        "missing": sorted(missing),
        "extra": sorted(extra),
        "incompatible": sorted(incompatible),
    }


def build_commit_graph_ancestry(
    commits: dict[str, list[str]],
    head: str,
) -> list[str]:
    """从 HEAD 出发遍历 Git Commit DAG，返回所有可达提交的去重 BFS 序列。"""
    if head not in commits:
        raise KeyError(f"HEAD commit not found in graph: {head!r}")

    visited: set[str] = {head}
    queue: deque[str] = deque([head])
    order: list[str] = []

    while queue:
        curr = queue.popleft()
        order.append(curr)
        for parent in commits.get(curr, []):
            if parent not in visited:
                visited.add(parent)
                queue.append(parent)

    return order
