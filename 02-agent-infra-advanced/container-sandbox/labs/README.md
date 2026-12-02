# Lab · 跨平台红队策略与子进程代码沙箱引擎 (`container-sandbox`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，无需 Docker / Linux 特权，Windows / macOS / Linux 均可直接运行）
- **TDD Kata 工作流**：
  1. **红灯确认（Exercise）**：`python scripts/run-labs.py --node container-sandbox`（初始状态应为 `TODO`）
  2. **实现任务**：补全 `./exercise.py` 中标记 `# TODO(Kata)` 的 `validate_jail_path`、`inspect_command_policy` 与 `PolicySandbox.run_python`
  3. **对照参考实现（Solution）**：`python scripts/run-labs.py --node container-sandbox --mode solution --no-record`
  4. **生产故障演练（Bugs）**：`python scripts/run-labs.py --node container-sandbox --mode bugs`

## 实验目标
1. 实现基于 `realpath` 的工作区路径牢笼，封堵 `..` 穿越、兄弟目录前缀碰撞（`/ws_secret`）、敏感文件（`.env` / `.git/config`）与符号链接逃逸。
2. 实现红队静态命令策略守卫，拦截 Fork Bomb、Shell 元字符注入、破坏性命令与云元数据（`169.254.169.254`）外泄。
3. 实现环境变量密钥剥离、子进程硬超时强杀与 stdout/stderr 字节硬截断。
