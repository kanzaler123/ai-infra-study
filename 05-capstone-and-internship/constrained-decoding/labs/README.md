# Lab · 极简 JSON Grammar FSM 语法受限解码 (`constrained-decoding`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库）
- **运行验证**：`python scripts/run-labs.py --node constrained-decoding`

## 实验目标
1. 离线预编译每个 FSM 状态对应的合法词表位图掩码（对应 XGrammar 词表预处理思路）。
2. 在对抗性测试（非法 Token `JUNK` 拥有全场最高 Logit = `99.0`）下，验证掩码精确置 `-inf` 并 100% 输出合法 JSON。
