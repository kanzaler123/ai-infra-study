# Lab Kata · PyTorch Stride、精度单位与异步 CUDA 计时 (`pytorch-internals`)

- **硬件适配**：
  - Tier 0 (CPU)：运行 `run-labs.py` 完整验证 Stride 零拷贝、BF16/INT4 GiB 单位、Transformer FLOPs 拐点、张量字节地址公式与显式拷贝检测。
  - Tier 1 (单卡 NVIDIA GPU)：运行 `python benchmark.py` 与 `--mode bugs` 亲眼对比无同步 `perf_counter` 与真实 `CUDA Event` 计时偏差。
- **文件清单**：
  - `exercise.py`：你的红→绿 TDD Kata 骨架（含 `# TODO(Kata)`）
  - `solution.py`：参考实现（供 `--mode solution` 对照）
  - `test_correctness.py`：5 项自动化正确性测试（通过 `LAB_TARGET` 切换目标）
  - `benchmark.py`：同步/异步计时微基准（同样支持 `LAB_TARGET` 环境变量）
  - `bugs.py`：真实故障注入演练（无同步异步假计时 + 非连续 `view()` 崩坏与 `expand()` 零步长写污染）

## Red → Green → Refactor 通关流程

```bash
# 1. 确认初始 RED [TODO]
python scripts/run-labs.py --node pytorch-internals

# 2. 编辑 ./labs/exercise.py，补全 5 个函数
# 3. 再次运行直到 5/5 PASS（GREEN）
python scripts/run-labs.py --node pytorch-internals

# 4. 演练异步假计时与非连续/零步长陷阱
python scripts/run-labs.py --node pytorch-internals --mode bugs

# 5. 运行性能微基准（可选指定 LAB_TARGET=exercise）
python 00-foundations/pytorch-internals/labs/benchmark.py
```

## 三阶渐进提示（卡壳再点开）

<details>
<summary>提示 1：为什么 `transpose` 共享 Storage，而 `contiguous` 会换地址？</summary>

`base.transpose(0, 1)` 只交换了 `TensorImpl` 中的 `shape` 与 `stride`（从 `(16, 1)` 变为 `(1, 16)`），因此 `base.data_ptr() == transposed.data_ptr()` 且 `is_contiguous()` 变为 `False`；调用 `.contiguous()` 后会分配一块全新的行主序 `UntypedStorage`，`data_ptr()` 随之变化。

</details>

<details>
<summary>提示 2：精确还原任意视图元素的真实物理字节地址</summary>

PyTorch 视图的物理字节地址严格遵循：
```python
linear_elem_offset = storage_offset + sum(i * s for i, s in zip(indices, strides))
return base_ptr + linear_elem_offset * element_size
```
注意：`base_ptr` 是底层 `untyped_storage().data_ptr()`，而非视图自带偏移后的 `tensor.data_ptr()`。

</details>

<details>
<summary>提示 3：用 `view(-1)` 显式捕获隐式拷贝</summary>

在 `safe_flatten_view_or_copy(x)` 中，优先尝试 `return x.view(-1), False`；当 `x` 非连续导致 `view(-1)` 抛出 `RuntimeError` 时，在 `except RuntimeError:` 中返回 `x.contiguous().view(-1), True`。

</details>
