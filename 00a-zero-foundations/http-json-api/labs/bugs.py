"""Stage 0A · http-json-api 真实生产故障演练（Fault-Injection Drill）。

运行方式：
    python scripts/run-labs.py --node http-json-api --mode bugs
"""

from __future__ import annotations

import json

from solution import classify_http_retry, parse_sse_stream


def demo_bug_1_blind_retry_and_ignore_retry_after() -> None:
    print("=" * 68)
    print("[Bug 1] 无脑重试 401 密钥错误 + 无视 429 Retry-After 引发限流风暴")
    print("=" * 68)

    scenarios = [
        ("401 密钥错误", 401, {}),
        ("429 触发限流", 429, {"Retry-After": "4"}),
        ("503 网关过载", 503, {}),
    ]
    for label, code, hdrs in scenarios:
        # 错误写法：不管什么错误一律立刻重试 3 次，每次硬等 0.1s
        naive_decision = (True, 0.1)
        fixed_decision = classify_http_retry(code, hdrs, attempt=2, base_delay_s=0.5)
        print(f"  场景 [{label}] HTTP {code} headers={hdrs}")
        print(f"    [错误前] 盲目重试 -> should_retry={naive_decision[0]}, wait={naive_decision[1]}s")
        print(f"    [修复后] 协议分治 -> should_retry={fixed_decision[0]}, wait={fixed_decision[1]}s")
    print()


def demo_bug_2_sse_tcp_half_packet_crash() -> None:
    print("=" * 68)
    print("[Bug 2] 直接对 TCP 网络分片 json.loads -> 半包 JSONDecodeError 崩溃")
    print("=" * 68)

    # 真实网络中一条 SSE 事件经常被拆成两段到达
    network_chunks = [
        'data: {"choices":[{"delta":{"con',
        'tent":"流式输出不能按块硬解"}}]}\n\n',
        "data: [DONE]\n\n",
    ]

    # 错误写法：假定每个 chunk 恰好是一条完整 data 行
    naive_error = None
    try:
        for ch in network_chunks:
            if ch.startswith("data: ") and "[DONE]" not in ch:
                json.loads(ch[6:])
    except json.JSONDecodeError as exc:
        naive_error = f"{type(exc).__name__}: {exc}"

    fixed_events = parse_sse_stream(network_chunks)
    print(f"  [错误前] 逐 chunk 直接 json.loads -> 崩溃: {naive_error}")
    print(f"  [修复后] 带事件缓冲 parse_sse_stream -> 无损解析: {fixed_events}")


if __name__ == "__main__":
    demo_bug_1_blind_retry_and_ignore_retry_after()
    demo_bug_2_sse_tcp_half_packet_crash()
