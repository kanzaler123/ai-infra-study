# Contributing to `ai-infra-study`

欢迎参与共建 **`ai-infra-study`**！本项目的目标是打造开源社区最具工程深度、可运行验证且零门槛起跑的 **AI Infra × Agent Infra 全栈交互式专著与实战课程（0→100）**。

我们像对待一本经典系统专著（如 *DDIA* / *OSTEP*）与一套生产代码库一样对待每一篇章节、每一道 Kata、每一套模拟器与每一条术语。无论你是修正一个公式符号、补充一段真实线上排错战例、新增一道硬核 TDD Kata，还是贡献全新的交互式可视化模拟器，都非常欢迎！

---

## 一、贡献方式速览

| 贡献方向 | 目标路径 | 核心价值 |
| :--- | :--- | :--- |
| **专著章节深化与勘误** | `<stage>/<node-id>/index.md` | 补强第一性推导、数值推演、线上故障战例、源码逐行剖析与 Staff 级面试题 |
| **Red→Green TDD Kata 与故障演练** | `<stage>/<node-id>/labs/` | 完善边界单测、新增真实生产故障复现脚本（`bugs.py`）、提升 Tier 0 CPU / Pyodide 兼容性 |
| **零依赖交互式模拟器** | `studio/public/widgets.js` / `widgets-extra.js` | 为未覆盖节点打造直观、可调参、零第三方依赖的浏览器端仿真沙盘 |
| **定量速算题库（Drills Arena）** | `studio/public/drills.js` | 新增参数化容量/显存/通信/延迟/成本速算题型与分步解析 |
| **标杆源码四件套吸收卡** | `studio/data/repo-absorptions.json` | 提炼顶流开源仓库的源码导读路径、剥壳复刻 Kata、受控基准主张与架构取舍卡 |
| **全栈术语词典与论文精读** | `studio/data/glossary.json`、`papers/README.md` | 扩展悬浮术语白话释义与 2025–2026 顶会论文单卡复现切入点 |
| **Study Studio 4.0 引擎与文档** | `studio/`、`README.md`、`ROADMAP.md`、各阶段 `README.md` | 提升 FSRS / Feynman 考官 / Pyodide Runner / 无障碍与移动端体验 |

---

## 二、七大支柱专著章节规范（7-Pillar DDIA Monograph Standard）

所有 66 个知识节点（`<stage>/<node-id>/index.md`）均采用统一的 **DDIA 级七大支柱结构**，兼顾 **L0 零基础破冰** 与 **L3 工业界一线系统深度**。新增或重写章节时请严格对齐以下 7 个部分：

| 章节支柱 | 标准标题建议 | 必含核心要素（质量底线） |
| :--- | :--- | :--- |
| **`§0` 零基础直觉与常见误区** | `## 0. 5 分钟零基础直觉（生活类比 + 常见误区 + 极简可跑玩具）` | ① 一句话人话本质 + 贴切生活类比；② **3 个高频认知误区与纠偏**（点破直觉陷阱）；③ **15–25 行零外部依赖可跑 Python 玩具**；④ 进入本节前必记的 3 个核心术语（保证 `validate-workspace.mjs` 通过 `## 0.` 校验）。 |
| **`§1` 第一性原理与系统架构图** | `## 1. 为什么必须解决它？（第一性原理与真实痛点）` | 从硬件物理限制（显存墙、PCIe/NVLink 带宽、网络 RTT、OS 隔离边界）或分布式系统定律切入，给出定量痛点对比，并配 **Mermaid / ASCII 数据流或状态机架构图**。 |
| **`§2` 形式化数学、数值推演、决策树与 3 个生产战例** | `## 2. 核心原理深挖` | ① 严格数学公式与符号定义（KaTeX 规范）；② **手算级数值推演（Worked Numerical Walkthrough）**——代入真实模型/硬件参数（如 Llama-3-8B/70B、H100 80GB、并发 64）一步步算出结果；③ **架构选型决策树（Architecture Decision Tree）**——清晰给出何时选 A / 何时选 B 的量化拐点；④ **至少 3 个真实生产故障战例与排错手册（Production War Stories & Debugging Playbooks）**（症状 → 根因机制 → 定位命令/指标 → 根治方案）。 |
| **`§3` 渐进式生产级代码与受控基准** | `## 3. 工程实战与最小可运行代码` | 遵循“朴素基线 → 工业优化版”渐进演示，代码可直接复制运行（优先纯标准库/PyTorch CPU 友好），附**控制变量基准对比（Controlled Benchmarks）**与预期观测区间。 |
| **`§4` 多源融通、行级源码解剖与顶会论文** | `## 4. 融通精讲：开源书 × 公开课 × 标杆源码 × 论文合流` | ① 多流派横评表与统一心智模型；② **行级/模块级源码解剖（Line-Level Source Code Anatomy）**——精确定位 2–3 个标杆开源仓库的文件路径、关键类/函数与工程取舍；③ **核心经典与 2025–2026 顶会论文精要**及单卡/本地最小复现桥梁；④ 融通溯源速查表。 |
| **`§5` & `§6` 分层掌握清单与 TDD Kata 实验** | `## 5. 知识掌握清单` & `## 6. 动手 Lab` | `§5` 提供分级可勾选清单（可在 Study Studio 实时勾选）；`§6` 衔接 `./labs/` 四件套 Red→Green Kata，并提供 Tier 0（CPU）→ Tier 1/2（单卡/云 GPU）进阶压测步骤与防踩坑提示。 |
| **`§7` 6–8 道 Staff 级闭卷面试与自检题** | `## 7. 过关自检题（含折叠参考要点）` | 覆盖**定量估算、故障排错、源码机制、架构权衡与边界极端情况**共 **6–8 道**深水题，每题使用 `<details><summary>参考思路与定量要点</summary>...</details>` 包裹，便于 Study Studio 自动接入 **FSRS-4.5 间隔复习** 与 **闭卷费曼考官（Feynman Examiner）**。 |

### YAML Frontmatter 与 DAG 拓扑铁律

每个节点的 `index.md` 顶部必须包含严格合规的 YAML Frontmatter：

```yaml
---
id: paged-attention               # 必须与目录名完全一致，仅允许 [a-z0-9-_]
title: PagedAttention 显存分页     # 建议视觉中文宽度 <= 13.5 字，防止 DAG 卡片截断
titleEn: PagedAttention Memory    # 建议 <= 28 字符
stage: 算子缓存层                  # 阶段内层名（中文）
stageEn: Kernels & KV Cache       # 阶段内层名（英文）
stageOrder: 2                     # 阶段内层级（1..3），每层严格 <= 4 个节点
order: 2                          # 层内从左到右排序（正整数）
prereqs: [kv-cache-phases]        # 仅放【同阶段】硬前置！严禁环路、逆向边或跨多层跳边
crossPrereqs: [linux-process-mem] # 跨阶段前置放这里，组成全局 8 阶段 66 节点 DAG
status: todo                      # 仅允许 todo | learning | mastered（禁止手写 locked/unlocked）
deliverable: 手写带 BlockTable 与空闲块池的迷你分页 KV 管理器，验证碎片消除与 Copy-on-Write
---
```

> **重要**：如果你新增节点或调整依赖，请同步更新 [`ROADMAP.md`](./ROADMAP.md)、对应阶段的 `README.md` 与 [`PROGRESS.md`](./PROGRESS.md)，并确保 `npm run validate` 输出 **0 错误 / 0 警告**。

---

## 三、Red→Green TDD Kata 编写规范（`labs/`）

每个节点的 `labs/` 目录严格遵循 **五文件契约**：

```text
<stage>/<node-id>/labs/
├── README.md            # 实验目标、运行命令与 Red→Green 步骤说明
├── exercise.py          # 学习者作业骨架：保留完整签名、类型标注、docstring，实现体抛出 NotImplementedError("TODO")
├── solution.py          # 官方 100% 绿灯参考实现（供 CI 校验与卡壳后 Diff 复盘）
├── test_correctness.py  # 基于 unittest 的契约单测，通过 LAB_TARGET 环境变量切换被测模块
└── bugs.py              # 独立可运行的生产故障注入脚本，演示 2–3 类真实线上反模式及根因
```

### Kata 设计四条硬标准

1. **Tier 0 纯 CPU 默认可跑 & 浏览器 Pyodide 友好**：核心逻辑单测必须在纯 CPU 环境下数秒内完成，禁止下载外部模型权重或访问公网；纯 Python / NumPy 实现可直接在在线版 Pyodide WASM 中免安装运行。
2. **动态模块加载契约**：`test_correctness.py` 必须通过环境变量 `os.environ.get("LAB_TARGET", "exercise")` 加载被测实现，确保：
   - `--mode exercise` 初始状态呈明确 `[TODO]` 红灯；
   - `--mode solution` 100% 全绿通过（零 flaky、固定随机种子）。
3. **测试要有“咬合力”**：不仅测 happy path，必须覆盖边界输入、数值稳定性（如 `exp` 防溢出）、状态机非法迁移、并发竞态或资源泄漏检测。
4. **`bugs.py` 必须可独立复现真实事故**：脚本应打印清晰对比输出（触发故障 vs 正确行为），让学习者直观看到线上隐蔽 Bug（如时间戳破坏 Prefix Cache、Observation Mask 偏移、引用计数泄漏、GIL 阻塞事件循环）。

---

## 四、交互式模拟器、速算题与词典贡献指南

### 1. 新增或增强交互式可视化模拟器（`studio/public/`）
- **零重型前端框架依赖**：直接使用原生 ES Module + HTML/CSS/SVG/Canvas，保证离线单文件构建与 GitHub Pages 毫秒级首屏加载。
- **聚焦“可操控的因果直觉”**：至少提供 2–4 个有工程意义的滑块/开关（如 `batch_size`、`block_size`、`seq_len`、故障注入开关），实时反馈定量曲线或状态可视化，并在下方给出 1–2 句结论解读。
- **同步注册映射**：在节点映射表中绑定目标 `node-id`，并在桌面端与窄屏移动端验证排版无溢出。

### 2. 扩充定量速算题库（`studio/public/drills.js`）
- 每道题必须是**参数化动态生成**（避免死记硬背静态数字），明确标注单位（GiB / TB/s / TFLOP/s / ms / tok/s / $），支持 ±5% 容差判分，并提供**完整分步推导过程**与关联学习节点 ID。

### 3. 扩充术语词典（`studio/data/glossary.json`）与源码四件套（`studio/data/repo-absorptions.json`）
- **Glossary 条目**：包含标准中英文术语、别名列表、`plain`（一句话白话释义）、`analogy`（生活类比）与 `nodeId`（所属节点直达链接），避免重复词条。
- **Repo Absorption 卡片**：必须包含 ① 精确到文件/类的**源码导读路径（Code Tour）**、② 对应的**剥壳复刻 Kata 节点**、③ 可验证的**基准主张（Benchmark Claim）**、④ 客观的**架构设计取舍卡（Trade-off Card）**。

---

## 五、本地开发与 PR 提交前必跑校验

在提交 Pull Request 前，请务必在仓库根目录运行全套自动化校验，确保全部绿灯：

```bash
# 1. 安装 Study Studio 依赖（仅首次需要）
npm --prefix studio ci

# 2. 校验 8 阶段 66 节点 DAG 拓扑、Frontmatter、L0 卡片、Lab 契约与 PROGRESS 一致性
#    要求：0 错误 / 0 警告
npm run validate

# 3. 校验全部或目标阶段的官方参考实现（solution.py）100% 绿灯，且不污染个人进度
python scripts/run-labs.py --mode solution --no-record
# 或仅跑修改的节点/阶段：
python scripts/run-labs.py --node <node-id> --mode solution --no-record
python scripts/run-labs.py --node <node-id> --mode bugs --no-record

# 4. 如涉及集成枢纽组件，回归校验两大端到端工程枢纽
python projects/mini-llm-stack/verify_stack.py --mode solution
python projects/mini-agent-os/verify_os.py --mode solution

# 5. 构建纯静态 Study Studio 4.0 Web 产物并检查零报错
npm run build:web

# 6. （可选）启动本地 Study Studio 4.0 预览你修改的章节、模拟器与渲染效果
npm run studio
# 浏览器访问 http://127.0.0.1:4322
```

### Pull Request 规范

1. **分支与 Commit 风格**：推荐使用 Conventional Commits（如 `docs(03): add 3 war stories to paged-attention`、`feat(lab): strengthen CoW concurrency tests`、`feat(studio): add KV cache offloading simulator`、`fix(roadmap): sync Study Studio 4.0 metrics`）。
2. **小而清晰的 PR**：尽量一个 PR 聚焦一个主题（例如单个节点章节深化、单个模拟器或一组同类勘误），并在 PR 描述中说明：
   - 改动动机与影响范围；
   - 本地运行的校验命令结果（粘贴 `npm run validate` 与相关 `run-labs.py` 输出）；
   - 如涉及 UI / 模拟器改动，请附前后对比截图。
3. **禁止提交无关产物**：不要提交 `dist/`、`studio/node_modules/`、`__pycache__/`、个人 `.lab-status.json` 改动或大模型权重文件。

---

## 六、社区准则与许可协议

- **友善、务实、以事论事**：我们鼓励基于实验数据、源码证据与数学推导的技术讨论，欢迎指出任何公式误差、过时结论或更优雅的实现方案。
- **原创与溯源清晰**：引用论文、开源项目或工程博客时，请务必在 `§4` 明确标注原作者、会议/年份与原始仓库链接，尊重上游开源协议。
- **许可协议**：本仓库采用 **[MIT License](./LICENSE)** 开源。你向本仓库提交的所有贡献均默认以 MIT 协议向社区开放共享。
