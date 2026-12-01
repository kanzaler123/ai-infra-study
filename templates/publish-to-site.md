# 从本地学习工作台向展示站单向蒸馏发布指南

> **核心原则**：本地学习工作台（`AI infra/`）是你的“深度实验室”，展示站（`kanzaler123.github.io/`）是你的“对外精选橱窗”。**平时只在本地零负担学，只有学透、验收过、且有个人实测沉淀的模块，才蒸馏同步到展示站。**

---

## 一、什么时候值得蒸馏发布？

满足以下 3 条即可考虑发布到 `kanzaler123.github.io/src/content/tracks/`：

1. 该节点在本地已完成核心 `deliverable`（有自己跑出的代码、数据或推导，不是抄书总结）；
2. 已在本地 `PROGRESS.md` 和节点 `index.md` 标记为 `mastered`（或正在重点攻坚 `learning`）；
3. 已经从杂乱的 `notes/` + `labs/` 中提炼出结构清晰、外部读者 5 分钟能看懂的精华内容。

---

## 二、展示站结构映射建议

因为本工作台 6 个阶段内部**已经严格遵守展示站 DAG 排布规则**（3 层、每层 ≤ 4 卡、零环、零跳层、标题长度防截断、Frontmatter 字段完全一致），同步时你可以灵活选两种方式：

- **方式 A（精简总览路线）**：在 `kanzaler123.github.io/src/content/tracks/` 维护 2~3 条对外精选 Track（例如 `agent-infra`、`ai-infra`、`systems-lab`），每条放 **8~14 个最硬核节点**；
- **方式 B（按阶段直接同构映射）**：直接将某个学完的阶段（如 `03-ai-infra-basics` 或 `01-agent-infra-basics`）作为一个 Track 复制进 `src/content/tracks/<track-id>/` 并补一个 `_track.json`。

### 多 Tab 子笔记蒸馏分工

展示站详情页自动把同一节点目录下的其他 `.md` 渲染为顶部 Tab，推荐按如下方式蒸馏本地内容：

| 展示站文件 | 顶部 Tab | 内容来源（从本地蒸馏） |
| :--- | :--- | :--- |
| `index.md` | **主笔记** | 精简后的心智模型、核心瓶颈、架构对比表、关键公式（**删掉本地导学和待办清单！**） |
| `math-*.md` | **定量推导** | 本地 `notes/` 中经校验无误的显存/带宽/通信公式与速算脚本 |
| `arch-*.md` | **源码拆解** | 提炼后的关键调用链路、核心源码逻辑与设计 Trade-off |
| `lab-*.md` | **实测复盘** | 从 `labs/` 提炼出的环境配置、压测对照表、Profiling 结论与反直觉发现 |

---

## 三、发布前硬性检查清单（对齐 `kanzaler123.github.io/GEMINI.md`）

1. **检查 Frontmatter 契约**：
   - 必填：`id`、`title`、`stage`、`stageOrder`、`order`、`prereqs`、`status`、`deliverable`；
   - `status` 只允许 `todo | learning | mastered`，**严禁手写 `locked` / `unlocked`**；
   - 中文 `title` ≤ 12 汉字等效宽，`titleEn` ≤ 26 字符，避免卡片单行截断；
   - 同一 `stageOrder` 行内节点数 **≤ 4**。
2. **绝不直接复制本地垃圾文件**：不要把 `notes/` 里的粗草稿、`labs/` 里的巨型数据集/模型权重/日志塞进展示站仓库。
3. **每次同步后必跑校验与构建命令**（在 `kanzaler123.github.io/` 目录下执行）：

```bash
npm run build:dag   # 校验无环、无悬空依赖，自动生成 src/data/dag-tracks.json
npm run check       # Astro + TypeScript 静态类型检查
npm run build       # 生产构建验证
npm run dev         # 本地浏览器检查 DAG 走线与单栏排版无截断
```
