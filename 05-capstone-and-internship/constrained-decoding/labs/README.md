# Lab · 极简 JSON Grammar FSM 语法受限解码 + Jump-Forward (`constrained-decoding`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，零外部依赖）
- **Red→Green 练法**：
  1. 先运行 `python scripts/run-labs.py --node constrained-decoding` 确认红灯（`TODO`）；
  2. 打开 `exercise.py`，补全离线状态掩码预编译、`apply_logits_mask`、`step`、`jump_forward` 以及两种受限解码驱动函数；
  3. 反复运行 `python scripts/run-labs.py --node constrained-decoding` 直到全部测试转绿；
  4. 运行故障注入演练 `python scripts/run-labs.py --node constrained-decoding --mode bugs`，观察无掩码幻觉、用 `0.0` 误掩码负值 Logits 以及缺失 `<EOS>` 停机态的真实失效模式；
  5. 参考实现位于 `solution.py`。

## 实验目标
1. 离线预编译每个 FSM 状态对应的合法词表位图掩码（对应 XGrammar 词表预处理思路）。
2. 在对抗性测试（非法 Token `JUNK` 拥有全场最高 Logit = `99.0`）下，验证掩码精确置 `-inf` 并 100% 输出合法 JSON。
3. 实现 SGLang 风格的 `jump_forward()` 确定性快进，将 10 步逐 Token 解码压缩至仅需 **2 次**模型前向决策（`BOOL` 与 `DIGIT`）。
