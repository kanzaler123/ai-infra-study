"""Stage 0A · python-core-eng 真实生产故障演练（Fault-Injection Drill）。

运行方式：
    python scripts/run-labs.py --node python-core-eng --mode bugs
"""

from __future__ import annotations

import copy


def demo_bug_1_mutable_default_argument() -> None:
    print("=" * 68)
    print("[Bug 1] 可变默认参数 history=[] 引发跨用户对话历史隐私串台")
    print("=" * 68)

    def bad_add_message(msg: str, history: list[str] = []) -> list[str]:  # noqa: B006
        history.append(msg)
        return history

    def good_add_message(msg: str, history: list[str] | None = None) -> list[str]:
        out = [] if history is None else list(history)
        out.append(msg)
        return out

    alice_bad = bad_add_message("Alice 的银行卡号: 6222-XXXX")
    bob_bad = bad_add_message("Bob: 今天天气怎样？")
    print(f"  [错误前] Bob 竟然看到了 Alice 的记录: {bob_bad}")
    print(f"          alice_bad is bob_bad ? {alice_bad is bob_bad}")

    alice_good = good_add_message("Alice 的银行卡号: 6222-XXXX")
    bob_good = good_add_message("Bob: 今天天气怎样？")
    print(f"  [修复后] Alice 独立会话: {alice_good}")
    print(f"          Bob   独立会话: {bob_good}\n")


def demo_bug_2_shallow_copy_nested_mutation() -> None:
    print("=" * 68)
    print("[Bug 2] 浅拷贝 .copy() 导致嵌套请求头被暗中篡改")
    print("=" * 68)

    base_cfg = {"model": "gpt-4o", "headers": {"X-Tenant": "tenant-A"}}

    # 错误：只做浅拷贝，内层 headers 字典仍指向同一块内存！
    shallow_clone = base_cfg.copy()
    shallow_clone["headers"]["X-Tenant"] = "tenant-B"
    print(f"  [错误前] 改完浅拷贝后，原始 base_cfg 也被污染: {base_cfg}")

    # 修复：深拷贝或使用不可变结构
    base_clean = {"model": "gpt-4o", "headers": {"X-Tenant": "tenant-A"}}
    deep_clone = copy.deepcopy(base_clean)
    deep_clone["headers"]["X-Tenant"] = "tenant-B"
    print(f"  [修复后] 深拷贝后原始 base_clean 保持纯净:     {base_clean}")
    print(f"          新副本 deep_clone 独立生效:           {deep_clone}")


if __name__ == "__main__":
    demo_bug_1_mutable_default_argument()
    demo_bug_2_shallow_copy_nested_mutation()
