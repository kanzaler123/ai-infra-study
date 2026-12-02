# AI Infra × Agent Infra — 0→100 个人学习工作台 3.0

这是面向**从零基础起跑（0→100）到系统攻克 AI Infra × Agent Infra、落地简历级融合项目与实习冲刺**的本地与在线一体化学习工作台，与同级对外展示站 [`kanzaler123.github.io/`](./kanzaler123.github.io/) 刻意解耦，但**数据结构与 20 套交互模拟器完全对齐**。

---

## 一、Study Studio 3.0 十大核心能力（0→100 认知倍增闭环）

1. **8 阶段 · 66 节点 0→100 零盲区拓扑**：涵盖 **阶段 0A（零基础编程与系统启蒙，6 节点）**、**阶段 0B（数学直觉与手写 LLM，6 节点）**、**阶段 0C（双轨系统底层与 `torch.compile`，8 节点）**、**Agent Infra 双阶段（含 CodeAct / A2A / Browser Computer-Use / CaMeL 安全攻防，18 节点）**、**AI Infra 双阶段（含端侧 GGUF / 数据管线与稳定性 / Blackwell CuTe & MXFP4 / 万卡网络容错与 Gang 调度 / 集群 Prefix 路由与 EPD，20 节点）** 与 **阶段 5 融合交付与生产飞轮（8 节点）**；有基础同学可用 **「3 分钟起跑线诊断」** 精准跳级。
2. **真·四层认知分层（L0 / L1 / L2 / L3）**：全部 66 个节点均配备 **`L0` 5 分钟零基础直觉**（白话定义 + 生活类比 + 极简可跑玩具），向上平滑展开 **`L1` 概念与痛点** → **`L2` 工程代码与 Kata** → **`L3` 标杆源码拆解与顶会论文融通**。
3. **20 套零依赖交互式可视化模拟器（覆盖 30 个核心节点）**：包括 IEEE-754/FP8/MXFP4 位拆解器、Micrograd 计算图步进器、Self-Attention + RoPE 热力图、Event Loop Lag 波形仪、64B Cache Line 与伪共享模拟器、MMU/TLB 与 cgroups OOM 沙盘、TorchDynamo Graph Break 融合分析器、Online Softmax 分块器、ZeRO/4D 并行显存沙盘、DualPipe + MoE 甘特图、W4A16/投机解码曲线、PD/EPD 集群路由、MCP/A2A 报文检查器、Context 预算器、Agentic GRPO 掩码诊断器等，并全量同步至 Astro 展示站。
4. **FSRS-4.5 科学间隔复习引擎 + Anki 一键导出**：自动聚合全量节点的闭卷自检题、核心公式与高频术语，按三要素记忆模型（稳定性 S / 难度 D / 保持率 R）调度每日复习队列，支持快捷键刷卡与导出标准 Anki `.tsv` 卡包。
5. **12 类参数化定量速算闯关（Drills Arena）**：动态随机生成硬件/模型/并发参数（KV 显存上限、Roofline 拐点、Decode 带宽上限、Little's Law、Paged 碎片率、ZeRO 显存、Ring-AllReduce、投机解码加速比、MoE 单专家 Batch、W4A16 拐点、Agent 延迟与成本、Prefix Cache 节省），±5% 容差自动判分并附完整分步推导。
6. **闭卷费曼与 AI 苏格拉底考官（Feynman Examiner）**：每道 `§7` 自检题内置离线 Rubric 关键词/双语同义词覆盖度打分与针对性追问；支持可选配置任意 OpenAI 兼容接口（本地 Ollama / DeepSeek / OpenAI，Key 仅存浏览器不落盘）进行深度苏格拉底盘问。
7. **66 / 66 全节点 Red→Green TDD Kata + 浏览器 Pyodide WASM 免安装运行**：每个节点的 `labs/` 均包含 `exercise.py`（初始 TODO 红灯）、`test_correctness.py`、`solution.py`（100% 绿灯参考解）与 `bugs.py`（真实生产故障复现）；本地通过子进程隔离 Runner 跑测，在线静态站支持 **Pyodide WASM 直接在浏览器内编辑并运行纯 Python/NumPy 关卡**。
8. **36+ GitHub 顶级项目「源码四件套」结构化吸收**：通过 [`studio/data/repo-absorptions.json`](./studio/data/repo-absorptions.json) 为每个标杆仓库提供 ① 源码导读路径（Code Tour）、② 剥壳复刻 Kata 直达、③ 受控验证主张（Benchmark Claim）、④ 架构设计取舍卡（Trade-off Card）。
9. **107 条全栈术语悬浮词典（Glossary Popover）**：阅读任意讲义遇到生词随时悬停/点击弹出白话释义、生活类比与所属节点跳转链接。
10. **两大渐进式集成工程枢纽（`projects/`）**：将分散在 8 个阶段的 Kata 串联为两台真实端到端系统——[`projects/mini-llm-stack/`](./projects/mini-llm-stack/README.md)（36 模块 LLM 引擎栈）与 [`projects/mini-agent-os/`](./projects/mini-agent-os/README.md)（36 模块 Agent 运行时 OS）。

> **双层解耦 + 同构契约不变**：8 个阶段内部均严格遵守 [`kanzaler123.github.io/GEMINI.md`](./kanzaler123.github.io/GEMINI.md) 布局规则（每层 ≤ 4 卡、零环、零跨多层跳边、标题防截断、Frontmatter 仅写 `todo | learning | mastered`），学透任意节点均可无缝单向蒸馏至展示站。

---

## 二、工作台目录总览

```text
AI infra/
├── kanzaler123.github.io/         # 【对外】Astro 个人主页与 DAG 展示站（已同步 20 套交互模拟器）
├── README.md                      # 本文件：Study Studio 3.0 总指南与日常节奏
├── ROADMAP.md                     # 【核心】8 阶段 66 节点（0→100）全局路线图与跳级诊断表
├── PROGRESS.md                    # 全量 66 节点个人进度台账与学习日志
├── GITHUB_RESOURCES.md            # 【溯源总表】零基础到 2026 前沿开源书/课程/仓库→节点精确映射
│
├── 00a-zero-foundations/          # 阶段 0A：零基础编程与系统启蒙（6 节点 · 0→20）
├── 00b-llm-from-scratch/          # 阶段 0B：数学直觉与手写 LLM（6 节点 · 20→40）
├── 00-foundations/                # 阶段 0C：双轨系统底层底座（8 节点 · 40→55）
├── 01-agent-infra-basics/         # 阶段 1：Agent Infra 入门（8 节点）
├── 02-agent-infra-advanced/       # 阶段 2：Agent Infra 进阶（10 节点）
├── 03-ai-infra-basics/            # 阶段 3：AI Infra 入门（8 节点）
├── 04-ai-infra-advanced/          # 阶段 4：AI Infra 进阶（12 节点）
├── 05-capstone-and-internship/    # 阶段 5：融合项目 / 实习准备（8 节点）
│
├── projects/                      # 两大渐进式集成工程枢纽
│   ├── mini-llm-stack/            # 0B/0C/3/4/5 → 36 模块端到端 LLM 引擎栈 + verify_stack.py
│   └── mini-agent-os/             # 0A/0C/1/2/5 → 36 模块端到端 Agent OS + verify_os.py
│
├── papers/                        # 核心与前沿论文总目（支持节点内原地勾选）
├── inbox/                         # 低摩擦草稿箱（碎片疑问、报错日志、临时想法）
├── templates/                     # 概念笔记 / 论文精读 / 硬件适配指南 / 蒸馏发布模板
├── studio/                        # Study Studio 3.0（20 套模拟器/FSRS/速算/考官/Pyodide/源码四件套）
└── scripts/                       # DAG 拓扑校验（validate-workspace.mjs）、隔离评测（run-labs.py）与站点同步
```

每个知识节点目录统一长这样：

```text
<stage>/<node-id>/
├── index.md          # Frontmatter + §0 零基础直觉 + §1–§4 原理/代码/融通精讲 + §5–§7 清单/Lab/自检题
├── notes/            # 个人学习笔记、推导草稿与排错复盘
└── labs/
    ├── README.md            # 实验目标与 Red→Green 操作指南
    ├── exercise.py          # 待你亲手补全的 Kata 骨架（初始 TODO 红灯）
    ├── solution.py          # 100% 绿灯参考实现
    ├── test_correctness.py  # 自动化单测（支持 LAB_TARGET=exercise|solution）
    └── bugs.py              # 生产故障注入演练脚本
```

---

## 三、两种打开方式：本地读写 Studio 3.0 / 独立 GitHub Pages 在线 Web

### 1. 本地读写 Studio 3.0（日常学讲义、跑 Kata、刷 FSRS 与速算、写笔记）
运行一条命令（或直接双击 [`start-studio.cmd`](./start-studio.cmd)）启动本地读写版：

```bash
npm run studio
# 打开 http://127.0.0.1:4322
```

### 2. 独立部署为专属 GitHub Pages 学习站点（随时跨设备在线看 & Pyodide 免装跑 Kata）
本仓库自带纯静态打包脚本与 GitHub Actions 工作流 [`.github/workflows/deploy-studio.yml`](./.github/workflows/deploy-studio.yml)（`.gitignore` 已自动排除同级 `kanzaler123.github.io/`）：

```bash
# 本地验证打包纯静态站点到 dist/
npm run build:web
```

推送后到 GitHub 仓库 **Settings → Pages → Source** 选择 **`GitHub Actions`**，即可自动构建发布完整 8 阶段 DAG、66 篇四层讲义（L0/L1/L2/L3）、20 套交互模拟器、FSRS-4.5 间隔复习、12 类定量速算闯关、闭卷费曼考官、浏览器 Pyodide WASM 练习区与 107 词悬浮术语词典。

---

## 四、日常学习节奏与常用命令

1. **测起跑线挑节点**：首次进入先用 Studio 顶栏 **「🧭 3 分钟测我的起跑线」**，或查 [`ROADMAP.md`](./ROADMAP.md) 挑选当前已解锁节点。
2. **L0 → 交互模拟器 → Red→Green Kata → 费曼考官 & FSRS 闭环**：
   - 先读 `§0` 5 分钟直觉卡片并拖动交互模拟器建立直觉，再按需切到 `L1 / L2 / L3` 精读与查看 GitHub 源码四件套；
   - 运行 Kata 看红灯 → 补全 `labs/exercise.py` 转绿 → 运行 `--mode bugs` 亲眼见识经典生产故障；
   - 在 `§7` 使用**闭卷费曼考官**口述作答，并用侧边栏 **🧠 今日 FSRS 复习** 与 **⚡ 定量速算闯关** 固化长期肌肉记忆：
   ```bash
   python scripts/run-labs.py --node agentic-prefix-kv                  # 跑自己的 exercise.py（记录进度）
   python scripts/run-labs.py --node agentic-prefix-kv --mode bugs      # 跑生产故障注入演练
   python scripts/run-labs.py --node agentic-prefix-kv --mode solution  # 对照参考实现（不计入个人通关）
   ```
3. **全局健康检查与集成枢纽校验**：
   ```bash
   node scripts/validate-workspace.mjs                  # 校验 8 阶段 66 节点 DAG、L0、Lab 与 PROGRESS 一致性
   python projects/mini-llm-stack/verify_stack.py       # 盘点 LLM 引擎栈 36 模块通关进度
   python projects/mini-agent-os/verify_os.py           # 盘点 Agent OS 36 模块通关进度
   ```
4. **验收解锁与按需蒸馏**：硬件适配策略见 [`templates/lab-hardware-guide.md`](./templates/lab-hardware-guide.md)；学透后运行 `node scripts/sync-to-site.mjs` 单向蒸馏同步至 `kanzaler123.github.io/src/content/tracks/`（规范见 [`templates/publish-to-site.md`](./templates/publish-to-site.md)）。
