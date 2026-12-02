"""Stage 0A · testing-debugging 真实生产故障演练（Fault-Injection Drill）。

运行方式：
    python scripts/run-labs.py --node testing-debugging --mode bugs
"""

from __future__ import annotations

import io
import json
import logging
import traceback

from solution import JsonLogFormatter, fetch_and_parse_json, parse_traceback_summary


def demo_bug_1_silent_swallow_and_secret_leak() -> None:
    print("=" * 68)
    print("[Bug 1] 裸 except: pass 静默吞错 + 明文打印 sk-... 密钥进日志")
    print("=" * 68)

    secret_url = "https://api.example.com/v1/chat?api_key=sk-prod-9988776655"
    bad_payload = "<html>502 Bad Gateway</html>"

    # 错误写法：直接明文打印 URL，并且 except Exception: pass 静默吞掉根因！
    leaked_line = f"[PRINT] requesting {secret_url}"
    bad_result = None
    try:
        bad_result = json.loads(bad_payload)
    except Exception:
        pass  # 灾难：线上静默返回 None，无任何告警线索！

    print(f"  [错误前] 明文日志泄露密钥: {leaked_line}")
    print(f"          静默吞错返回值:   {bad_result!r} (调用方完全不知道哪里炸了!)")

    # 修复写法：脱敏 JSONL 结构化日志 + 显式抛出并解析根因堆栈
    buf = io.StringIO()
    handler = logging.StreamHandler(buf)
    handler.setFormatter(JsonLogFormatter())
    logger = logging.getLogger("demo.safe")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    logger.handlers = [handler]

    tb_summary = {}
    try:
        fetch_and_parse_json(lambda _: bad_payload, secret_url)
    except ValueError:
        logger.error(f"Upstream decode error for {secret_url}", exc_info=True, extra={"request_id": "req-502"})
        tb_summary = parse_traceback_summary(traceback.format_exc())

    print(f"  [修复后] 脱敏结构化 JSONL: {buf.getvalue().strip()}")
    print(
        f"          自动定位根因:     {tb_summary['exception_type']} @ "
        f"{tb_summary['root_frame']['function']}():L{tb_summary['root_frame']['line']}\n"
    )


def demo_bug_2_coupled_flaky_vs_dependency_injection() -> None:
    print("=" * 68)
    print("[Bug 2] 写死外部脆弱状态导致 Flaky Test vs 依赖注入 100% 确定性单测")
    print("=" * 68)

    # 模拟一个写死外部不稳定数据源的逻辑（偶发失败导致 CI 随机红灯）
    flaky_counter = {"n": 0}

    def unstable_external_source(_: str) -> str:
        flaky_counter["n"] += 1
        return '{"status":"ok"}' if flaky_counter["n"] % 2 == 1 else "503 Service Unavailable"

    flaky_outcomes = []
    for _ in range(4):
        try:
            fetch_and_parse_json(unstable_external_source, "https://flaky.upstream/status")
            flaky_outcomes.append("PASS")
        except ValueError:
            flaky_outcomes.append("FAIL")

    # 修复：测试时注入确定性 Fake，正常与异常分支各自 100% 稳定复现
    deterministic_ok = [
        fetch_and_parse_json(lambda _: '{"status":"ok"}', "https://mock/status")["status"]
        for _ in range(4)
    ]

    print(f"  [错误前] 强耦合不稳定上游 4 次运行结果: {flaky_outcomes} (随机红绿 Flaky!)")
    print(f"  [修复后] 依赖注入确定性 Fake 4 次结果:  {deterministic_ok} (毫秒级、零网络、100% 可复现!)")


if __name__ == "__main__":
    demo_bug_1_silent_swallow_and_secret_leak()
    demo_bug_2_coupled_flaky_vs_dependency_injection()
