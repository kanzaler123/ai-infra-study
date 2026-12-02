# Lab · 矩阵、数值稳定 Softmax 与交叉熵 (`linalg-prob-intuition`)

- **硬件适配**：Tier 0（纯 CPU，仅依赖 Python 标准库 `math`，零外部下载）。
- **红灯驱动流程**：
  1. 先运行 `python scripts/run-labs.py --node linalg-prob-intuition --no-record`，观察 5 项单测初始为 `[TODO]` 红灯。
  2. 编辑 `./exercise.py`，完成全部 `# TODO(Kata)` 函数实现。
  3. 运行 `python scripts/run-labs.py --node linalg-prob-intuition` 验收 5/5 绿灯。
  4. 运行故障注入演练 `python scripts/run-labs.py --node linalg-prob-intuition --mode bugs --no-record`（或 `python bugs.py`）。

## Kata 任务清单

在 `exercise.py` 中实现以下 5 个函数：

1. `matmul(a, b)`：实现 `(M, K) @ (K, N) -> (M, N)` 矩阵乘；空矩阵或内维不匹配时抛出 `ValueError`。
2. `stable_softmax(logits)`：使用 `max(logits)` 平移防上溢，返回总和为 1.0 的概率列表；空列表抛 `ValueError`。
3. `log_softmax(logits)`：使用 Log-Sum-Exp 恒等式直接计算对数概率，避免先算 `softmax` 再取 `math.log` 导致的 `log(0)` 下溢。
4. `cross_entropy_loss(logits_batch, targets)`：基于 `log_softmax` 计算批次平均负对数似然；校验批次长度与目标索引越界。
5. `perplexity(loss)`：返回 `math.exp(loss)`。

## 渐进提示（卡壳时逐层展开）

<details>
<summary>提示 1：matmul 的维度检查</summary>

检查 `not a or not b or not a[0] or not b[0]`，以及 `len(a[0]) != len(b)`，同时确认每行长度一致；不合法时直接 `raise ValueError(...)`。

</details>

<details>
<summary>提示 2：Log-Sum-Exp 如何一行写对</summary>

```python
m = max(logits)
log_denom = math.log(sum(math.exp(z - m) for z in logits))
return [(z - m) - log_denom for z in logits]
```
这样即便某个 `z - m == -1000`，对应项依然是精确的 `-1000 - log_denom`，绝不会出现 `math.log(0.0)` 报错。

</details>

<details>
<summary>提示 3：验证交叉熵梯度直觉</summary>

如果你想知道自己实现的 `cross_entropy_loss` 是否数学无误，单测中会用有限差分验证 $\frac{\partial \mathcal{L}}{\partial z_j} = p_j - \mathbf{1}[j = y]$。只要 `log_softmax` 正确，这条恒等式会在 $10^{-5}$ 精度内自动成立。

</details>

## 故障演练 (`bugs.py`)

`bugs.py` 注入了两个真实训练中高频出现的数值故障：
- **Bug 1（朴素 Softmax 上溢）**：对 `[1000.0, 1001.0, 999.0]` 直接做 `math.exp(z)` 触发 `OverflowError`，对比 `stable_softmax` 的稳健输出。
- **Bug 2（先 Softmax 再取 `log` 下溢）**：当正确词 Logit 为 `-800.0`、干扰词为 `0.0` 时，`math.log(softmax(z)[target])` 因概率下溢成 `0.0` 而抛出 `ValueError`，对比 `log_softmax` 精确得出 `loss = 800.0`。
