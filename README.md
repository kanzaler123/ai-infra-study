# AI Infra × Agent Infra — 个人学习工作台

这是面向**自己系统学习、写笔记、跑实验、做融合项目与备战实习**的本地工作台，与同级对外展示站 [`kanzaler123.github.io/`](./kanzaler123.github.io/) 刻意解耦，但**数据结构完全对齐**。

---

## 一、双层解耦 + 同构契约设计

- **对内学习工作台（当前目录）**：按 **阶段 0 → 阶段 5** 组织，共 **43 个细粒度知识节点**。全部精选开源系统书（`ai-infra-book`、`scaling-book`、HF *Ultra-Scale Playbook*）、顶级名校公开课（`Stanford CS336`、`MIT 6.5940`、`CMU 10-414`、`GPU MODE`）、50+ 标杆 GitHub 源码仓库与 35 篇顶会核心论文，**均已去重拆解并深度融通进对应节点的 `§4 融通精讲`**，同时在 Study Studio 节点学习台内直接联动展示来源与可勾选论文，无需来回翻找二十个外链仓库；每个节点还配有独立的 `notes/`（随便记草稿/推导/报错）和 `labs/`（实验代码/Benchmark/Trace）。
- **对外展示站（`kanzaler123.github.io/`）**：只放已经学透、验收过的精选成品。
- **遵循完全一致的 DAG 排布规则**：6 个阶段内部均严格遵守 [`kanzaler123.github.io/GEMINI.md`](./kanzaler123.github.io/GEMINI.md) 与展示端的物理布局约束：
  1. **纵向分层、横向克制**：每个阶段内按 `stageOrder` 分 3 层，**每层严格 1~3 个节点（≤ 4 卡，绝不折行）**；
  2. **无环且零跳层**：`prereqs` 仅连本阶段内硬前置，尽量只走相邻层或同行左→右，不做冗余传递边；
  3. **标题防截断**：中文标题精炼控制在 ≤ 12 汉字等效宽度，英文 `titleEn` ≤ 26 字符；
  4. **验收门禁**：每个节点 `index.md` 均含标准 YAML Frontmatter（`id / title / titleEn / stage / stageEn / stageOrder / order / prereqs / status / deliverable`），`status` 仅写 `todo | learning | mastered`，绝不手写 `locked | unlocked`。

> 这意味着：**平时你在本地零负担学习；将来想把任意一个阶段或节点蒸馏发布到展示站，目录与 Frontmatter 几乎可直接无缝对齐！**

---

## 二、工作台目录总览

```text
AI infra/
├── kanzaler123.github.io/         # 【对外】Astro 个人主页与 DAG 展示站
├── README.md                      # 本文件：总指南与使用节奏
├── ROADMAP.md                     # 【核心】6 阶段全局路线图与 43 节点拓扑总表
├── PROGRESS.md                    # 个人进度台账、学习日志与发布记录
├── GITHUB_RESOURCES.md            # 【溯源总表】开源书/课程/仓库→节点精确映射（已全部融通进 00~05）
│
├── 00-foundations/                # 阶段 0：共同基础（7 节点 · 3 层 DAG）
├── 01-agent-infra-basics/         # 阶段 1：Agent Infra 入门（7 节点 · 3 层 DAG）
├── 02-agent-infra-advanced/       # 阶段 2：Agent Infra 进阶（7 节点 · 3 层 DAG）
├── 03-ai-infra-basics/            # 阶段 3：AI Infra 入门（7 节点 · 3 层 DAG）
├── 04-ai-infra-advanced/          # 阶段 4：AI Infra 进阶（8 节点 · 3 层 DAG）
├── 05-capstone-and-internship/    # 阶段 5：融合项目 / 实习准备（7 节点 · 3 层 DAG）
│
├── papers/                        # 【溯源总表】35 篇核心与前沿论文总目（已全部融通进对应节点，支持节点内原地勾选）与精读笔记区
├── inbox/                         # 低摩擦草稿箱（碎片疑问、报错日志、临时想法）
├── templates/                     # 概念笔记 / 论文精读 / 实验日志 / 蒸馏发布模板
└── scripts/                       # 本地 DAG 拓扑与排布规则校验脚本
```

每个知识节点目录统一长这样：

```text
<stage>/<node-id>/
├── index.md     # 节点主契约：YAML Frontmatter + 知识拆解 + GitHub/课程/论文资料 + Lab + 自检题
├── notes/       # 你的学习笔记（概念总结、源码拆解、公式推导、踩坑记录）
└── labs/        # 你的动手代码、压测脚本、Profiler Trace 与实测日志
```

---

## 三、两种打开方式：本地读写 Studio / 独立 GitHub Pages 在线 Web

### 1. 本地读写 Studio（日常做笔记、改进度）
平时在自己电脑上学习，运行一条命令（或直接双击 [`start-studio.cmd`](./start-studio.cmd)）即可启动本地读写版：

```bash
npm run studio
# 打开 http://127.0.0.1:4322
```

### 2. 独立部署为专属 GitHub Pages 学习站点（随时跨设备在线看）
本仓库自带纯静态打包脚本与 GitHub Actions 工作流 [`.github/workflows/deploy-studio.yml`](./.github/workflows/deploy-studio.yml)（且 `.gitignore` 已自动排除同级 `kanzaler123.github.io/`，绝不混入主页仓库）：

```bash
# 本地验证打包纯静态站点到 dist/
npm run build:web

# 首次推送到你新建的独立 GitHub 仓库（例如 ai-infra-study）：
git init -b main
git add .
git commit -m "init: AI Infra x Agent Infra Study Studio"
git remote add origin https://github.com/<你的用户名>/<新仓库名>.git
git push -u origin main
```

推送后到 GitHub 仓库的 **Settings → Pages → Build and deployment → Source** 选择 **`GitHub Actions`**，每次 `git push` 都会自动构建发布到 `https://<你的用户名>.github.io/<新仓库名>/`（支持完整 6 阶段 DAG、43 篇深度讲义、Mermaid/KaTeX/代码高亮、论文与 GitHub 资源库、`Ctrl+K` 前端全文检索，以及基于浏览器 `localStorage` 的临时勾选；主页 `kanzaler123.github.io` 则保持纯粹按 [`templates/publish-to-site.md`](./templates/publish-to-site.md) 蒸馏发布）。

---

## 四、日常学习节奏与命令

1. **看地图挑节点**：打开 [`ROADMAP.md`](./ROADMAP.md) 或目标阶段的 `README.md`，挑一个当前前置已满足的节点。
2. **启动节点**：把该节点 `index.md` 的 `status` 和 [`PROGRESS.md`](./PROGRESS.md) 同步改为 `learning`。
3. **学资料 + 写笔记 + 跑 Lab**：
   - 先看 `index.md` 里精选的一手 GitHub 仓库 / 课程 / 论文；
   - 零碎卡点随手丢 [`inbox/`](./inbox/README.md)；
   - 动手代码放进 `labs/`，复制 [`templates/lab-log.md`](./templates/lab-log.md) 记录实测数据；
   - 消化后用 [`templates/concept-note.md`](./templates/concept-note.md) 在 `notes/` 沉淀精炼笔记。
4. **验收解锁**：跑通 `deliverable` 且不看笔记能讲清自检题 → 将 `status` 改为 `mastered`，并在本地跑一次规则校验：
   ```bash
   node scripts/validate-workspace.mjs
   ```
5. **按需蒸馏到展示站**：参考 [`templates/publish-to-site.md`](./templates/publish-to-site.md)，把学透的精华整理同步到 `kanzaler123.github.io/src/content/tracks/` 并运行 `npm run build:dag`。
