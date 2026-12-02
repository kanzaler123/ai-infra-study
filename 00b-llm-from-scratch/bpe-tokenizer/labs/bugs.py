"""Fault-Injection Drill for bpe-tokenizer.

Demonstrates two real tokenizer engineering bugs:
  1. Left-to-right greedy encoding instead of lowest-merge-rank-first encoding.
  2. Decoding UTF-8 per token instead of concatenating bytes across token boundaries.
"""

from __future__ import annotations

from solution import ByteLevelBPE, merge_pair


def buggy_left_to_right_encode(tok: ByteLevelBPE, text: str) -> list[int]:
    """BUG: merges the first eligible pair scanning left-to-right, ignoring merge ranks."""
    ids = list(text.encode("utf-8"))
    changed = True
    while changed and len(ids) >= 2:
        changed = False
        for i in range(len(ids) - 1):
            pair = (ids[i], ids[i + 1])
            if pair in tok.merges:
                ids = merge_pair(ids, pair, tok.merges[pair])
                changed = True
                break
    return ids


def buggy_per_token_decode(tok: ByteLevelBPE, ids: list[int]) -> str:
    """BUG: decodes each token's bytes independently -> crashes on split multi-byte UTF-8."""
    return "".join(tok.vocab[i].decode("utf-8") for i in ids)


def main() -> int:
    print("=== Bug 1: Wrong Encode Priority (Left-to-Right Greedy vs Lowest Merge Rank) ===")
    tok = ByteLevelBPE()
    a, b, c = ord("a"), ord("b"), ord("c")
    tok.merges = {(b, c): 256, (a, b): 257, (a, 256): 258}
    tok.vocab[256], tok.vocab[257], tok.vocab[258] = b"bc", b"ab", b"abc"

    bug_ids = buggy_left_to_right_encode(tok, "abc")
    ok_ids = tok.encode("abc")
    print(f"  [BUGGY] left-to-right encode('abc') -> {bug_ids} (stuck at 2 fragmented tokens!)")
    print(f"  [FIXED] rank-ordered  encode('abc') -> {ok_ids} (clean single merged token [258]!)")

    print("\n=== Bug 2: Per-Token UTF-8 Decoding Crash on Multi-Byte CJK / Emoji ===")
    byte_tok = ByteLevelBPE()
    sample = "中文🚀"
    raw_ids = byte_tok.encode(sample)  # multi-byte chars split across base byte tokens
    try:
        _ = buggy_per_token_decode(byte_tok, raw_ids)
    except UnicodeDecodeError as exc:
        print(f"  [BUGGY] per-token decode({raw_ids[:4]}...) -> UnicodeDecodeError: {exc}")
    ok_text = byte_tok.decode(raw_ids)
    print(f"  [FIXED] joined-bytes decode -> {ok_text!r} (lossless match: {ok_text == sample})")

    print("\n[DRILL OK] Observed merge-order corruption and UTF-8 boundary decoding crashes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
