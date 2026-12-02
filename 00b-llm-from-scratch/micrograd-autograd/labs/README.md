# Lab · 手写微梯度自动微分 (`micrograd-autograd`)

- **硬件适配**：Tier 0（纯 CPU，核心代码仅依赖 Python 标准库 `math`；单测会额外对照 PyTorch 梯度校验，零外部下载）。
- **红灯驱动流程**：
  1. 先运行 `python scripts/run-labs.py --node micrograd-autograd --no-record`，确认 5 项单测处于 `[TODO]` 红灯状态。
  2. 编辑 `./exercise.py`，完成 `Value` 类、`numerical_grad` 与 `train_tiny_mlp_step`。
  3. 运行 `python scripts/run-labs.py --node micrograd-autograd` 验收 5/5 绿灯。
  4. 运行故障演练 `python scripts/run-labs.py --node micrograd-autograd --mode bugs --no-record`。

## Kata 任务清单

在 `exercise.py` 中实现：

1. `Value` 类：
   - 属性：`data` (`float`)、`grad` (`float = 0.0`)、`_prev` (`set[Value]`)、`_op` (`str`)、`_backward` (`Callable`)。
   - 算子：`__add__`、`__radd__`、`__neg__`、`__sub__`、`__rsub__`、`__mul__`、`__rmul__`、`__pow__`（支持 `int`/`float` 常数指数）、`__truediv__`、`__rtruediv__`、`relu()`、`tanh()`、`exp()`。
   - `backward()`：后序 DFS 拓扑排序，令 `self.grad = 1.0`，倒序调用 `node._backward()`。
2. `numerical_grad(fn, xs, eps=1e-5)`：用中心有限差分计算多元标量函数 `fn(xs)` 在 `xs` 处的梯度列表。
3. `train_tiny_mlp_step(weights, bias, x, target, lr)`：计算单个神经元 `y_hat = tanh(sum(w_i * x_i) + b)` 与平方误差 `(y_hat - target) ** 2`，清零参数梯度，反向传播并执行一步 SGD 参数更新，返回该步 loss（`float`）。

## 渐进提示（卡壳时逐层展开）

<details>
<summary>提示 1：组合算子无需重复写 _backward</summary>

只要写好 `__add__`、`__mul__`、`__pow__` 三个基础原语，其余运算符都可以一行复用：
- `__neg__(self)`: `return self * -1`
- `__sub__(self, other)`: `return self + (-other)`
- `__rsub__(self, other)`: `return Value(other) + (-self)`
- `__truediv__(self, other)`: `return self * (other ** -1)`
- `__rtruediv__(self, other)`: `return Value(other) * (self ** -1)`

</details>

<details>
<summary>提示 2：幂函数与 tanh 的反向闭包公式</summary>

- `out = Value(self.data ** other, (self,), f"**{other}")`，反向：`self.grad += (other * (self.data ** (other - 1))) * out.grad`
- `t = math.tanh(self.data); out = Value(t, (self,), "tanh")`，反向：`self.grad += (1.0 - t * t) * out.grad`
- 切记：全部使用 `+=` 而不是 `=`！

</details>

<details>
<summary>提示 3：train_tiny_mlp_step 的正确顺序</summary>

1. 先前向算出 `loss`（注意不要在 `loss.backward()` 之前覆盖参数）。
2. 将所有参数 `p.grad = 0.0`（或先 `zero_grad` 再 `backward()`）。
3. 调用 `loss.backward()`。
4. 对每个参数执行 `p.data -= lr * p.grad`。
5. 返回 `loss.data`。

</details>

## 故障演练 (`bugs.py`)

`bugs.py` 演示两个新手在手写 Autograd 和 PyTorch 训练中最常踩的坑：
- **Bug 1（梯度覆盖 `=` 代替 `+=`）**：在菱形共享表达式 `y = x * x + x` 中，覆盖写会丢失其中一条路径的梯度，导致算出的 `dy/dx` 严重偏离真实值。
- **Bug 2（训练循环忘记清零 `.grad`）**：对比“每步清零梯度”与“漏写清零梯度”在 25 步 SGD 中的损失轨迹，直观看到历史梯度残留造成的剧烈震荡。
