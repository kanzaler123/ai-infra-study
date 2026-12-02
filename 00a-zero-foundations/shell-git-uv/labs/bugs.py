"""Stage 0A · shell-git-uv 真实生产故障演练（Fault-Injection Drill）。

运行方式：
    python scripts/run-labs.py --node shell-git-uv --mode bugs
"""

from __future__ import annotations

from solution import parse_dotenv, resolve_executable


def demo_bug_1_path_shadowing() -> None:
    print("=" * 68)
    print("[Bug 1] PATH 顺序遮蔽：装了包却始终 ModuleNotFoundError")
    print("=" * 68)
    fs = {"/usr/bin/python", "/work/agent/.venv/bin/python"}
    installed_packages = {
        "/usr/bin/python": {"pip"},
        "/work/agent/.venv/bin/python": {"pip", "httpx", "pydantic"},
    }

    bad_path = "/usr/bin:/work/agent/.venv/bin"
    good_path = "/work/agent/.venv/bin:/usr/bin"

    bad_py = resolve_executable("python", bad_path, fs)
    good_py = resolve_executable("python", good_path, fs)

    print(f"  [错误前] 未激活 .venv，PATH={bad_path}")
    print(f"          命中解释器: {bad_py} -> 已安装包={sorted(installed_packages[bad_py])}")
    print("          结果: import httpx -> ModuleNotFoundError!")
    print(f"  [修复后] 激活 .venv 或用 uv run，PATH={good_path}")
    print(f"          命中解释器: {good_py} -> 已安装包={sorted(installed_packages[good_py])}")
    print("          结果: import httpx -> OK!\n")


def demo_bug_2_naive_dotenv_parsing() -> None:
    print("=" * 68)
    print("[Bug 2] 朴素 .env 解析把引号与行尾注释吞进 API Key -> 401 鉴权失败")
    print("=" * 68)
    dotenv_text = 'export OPENAI_API_KEY="sk-live-987654321" # production key\n'
    expected_key = "sk-live-987654321"

    # 错误写法：直接 split("=") 既没剥 export 也没剥引号和注释
    naive_env: dict[str, str] = {}
    for line in dotenv_text.splitlines():
        k, v = line.split("=", 1)
        naive_env[k.strip()] = v.strip()

    fixed_env = parse_dotenv(dotenv_text)

    print(f"  [错误前] 朴素 split('=') 解析结果: {naive_env}")
    print(f"          拿 OPENAI_API_KEY 校验: {naive_env.get('OPENAI_API_KEY') == expected_key} -> 鉴权 401!")
    print(f"  [修复后] 规范 parse_dotenv 结果:   {fixed_env}")
    print(f"          拿 OPENAI_API_KEY 校验: {fixed_env.get('OPENAI_API_KEY') == expected_key} -> 鉴权 200 OK!")


if __name__ == "__main__":
    demo_bug_1_path_shadowing()
    demo_bug_2_naive_dotenv_parsing()
