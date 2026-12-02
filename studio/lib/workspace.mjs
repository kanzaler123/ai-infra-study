import fs from 'node:fs';
import path from 'node:path';
import matter from 'gray-matter';
import { marked } from 'marked';
import katex from 'katex';
import hljs from 'highlight.js';

export const STAGES = [
  {
    id: '00a-zero-foundations',
    shortLabel: '阶段 0A',
    title: '零基础编程与系统启蒙',
    subtitle: '从 0 起跑：Shell/Git/uv、Python 工程、二进制浮点、HTTP/API、CPU vs GPU 与测试排错',
    track: 'zero',
    trackLabel: '零基础起跑梯 (0→20)',
    order: 0,
  },
  {
    id: '00b-llm-from-scratch',
    shortLabel: '阶段 0B',
    title: '数学直觉与手写 LLM',
    subtitle: '20→40 跨越：矩阵与交叉熵、micrograd 自动微分、BPE 分词、RoPE 自注意力与 250 行现代 LLM',
    track: 'zero',
    trackLabel: '零基础起跑梯 (20→40)',
    order: 1,
  },
  {
    id: '00-foundations',
    shortLabel: '阶段 0C',
    title: '双轨系统底层底座',
    subtitle: 'Python 异步并发、Linux/容器隔离与 PyTorch/C++ 底层补课',
    track: 'foundation',
    trackLabel: '双轨共同底座 (40→55)',
    order: 2,
  },
  {
    id: '01-agent-infra-basics',
    shortLabel: '阶段 1',
    title: 'Agent Infra 入门',
    subtitle: '显式状态机、Tool Calling、MCP 协议、工具网关、上下文编译与混合记忆',
    track: 'agent',
    trackLabel: 'Agent Infra 轨',
    order: 3,
  },
  {
    id: '02-agent-infra-advanced',
    shortLabel: '阶段 2',
    title: 'Agent Infra 进阶',
    subtitle: 'Durable 断点续跑、多 Agent 编排、安全沙箱与暖池、OTel 追踪与 Eval 门禁',
    track: 'agent',
    trackLabel: 'Agent Infra 轨',
    order: 4,
  },
  {
    id: '03-ai-infra-basics',
    shortLabel: '阶段 3',
    title: 'AI Infra 入门',
    subtitle: 'GPU/CUDA 模型、Roofline 算术、Triton 算子融合与单卡推理引擎',
    track: 'ai',
    trackLabel: 'AI Infra 轨',
    order: 5,
  },
  {
    id: '04-ai-infra-advanced',
    shortLabel: '阶段 4',
    title: 'AI Infra 进阶',
    subtitle: 'CUDA/FlashAttention、Chunked Prefill/量化/投机解码、分布式训练与 nsys/ncu',
    track: 'ai',
    trackLabel: 'AI Infra 轨',
    order: 6,
  },
  {
    id: '05-capstone-and-internship',
    shortLabel: '阶段 5',
    title: '融合项目 / 实习准备',
    subtitle: 'Agentic Serving & 受限解码 & Agentic RL、简历级融合项目与实习面试冲刺',
    track: 'convergence',
    trackLabel: '跨方向融合层',
    order: 7,
  },
];

export const WIDGET_REGISTRY = {
  'computer-bits-mem': {
    id: 'float-bit-explorer',
    title: 'FP32 / BF16 / FP16 / FP8 / MXFP4 浮点位拆解器',
    subtitle: '点击翻转符号/指数/尾数位，直观观察精度截断、FP16 65504 上溢与微缩放块量化误差',
  },
  'micrograd-autograd': {
    id: 'autograd-dag-sim',
    title: 'Micrograd 计算图前反向自动微分步进器',
    subtitle: '逐步演练菱形图链式法则反向传播，对比正确 += 梯度累加与经典 = 覆写 Bug',
  },
  'self-attention-rope': {
    id: 'attention-heatmap-sim',
    title: 'Self-Attention 因果掩码、温度与 RoPE 旋转可视化器',
    subtitle: '实时拖动温度与因果掩码开关观察注意力热力图，直观验证 RoPE 相对距离不变性',
  },
  'modern-transformer': {
    id: 'attention-heatmap-sim',
    title: '现代 Transformer 注意力权重与 RoPE 几何交互实验室',
    subtitle: '验证因果掩码、缩放点积与旋转位置编码如何协同支撑自回归语言建模',
  },
  'python-asyncio': {
    id: 'event-loop-lag-sim',
    title: 'Event Loop 单线程调度与 Loop Lag 阻塞波形仪',
    subtitle: '实时注入 time.sleep 阻塞与 asyncio.to_thread 卸载，观察并发吞吐与抖动变化',
  },
  'cpp-memory-cache': {
    id: 'cpu-cache-line-sim',
    title: '64B Cache Line 命中热力图与伪共享 MESI 模拟器',
    subtitle: '对比行主序/列主序/分块 Tiling 缓存命中率，交互观察双核伪共享乒乓失效',
  },
  'linux-process-mem': {
    id: 'virtual-mem-mmu-sim',
    title: '虚拟内存页表 MMU / TLB 与 cgroups v2 限额模拟器',
    subtitle: '交互查表演练 VA→PA 地址翻译、TLB 命中与缺页中断，触发 OOM 137 退出码',
  },
  'container-primitives': {
    id: 'virtual-mem-mmu-sim',
    title: 'Linux 内存隔离与 cgroups v2 资源限额沙盘',
    subtitle: '演练 memory.max OOM(137) 与 pids.max(EAGAIN) 拦截 Fork Bomb 的内核机制',
  },
  'torch-compile-stack': {
    id: 'torch-compile-graph-sim',
    title: 'TorchDynamo FX 图捕获、Graph Break 与 Inductor 融合可视化',
    subtitle: '插拔 print() / .item() 触发 Graph Break，实时查看融合内核数与 HBM 流量节省',
  },
  'pytorch-profiler': {
    id: 'torch-compile-graph-sim',
    title: '算子融合与 Graph Break 对 HBM 访存的量化影响',
    subtitle: '模拟 Eager 碎核发射 vs torch.compile 融合内核的显存带宽与启动开销对比',
  },
  'agent-loop-fsm': {
    id: 'agent-runtime-sim',
    title: 'Agent Runtime 状态机与容错步进模拟器',
    subtitle: '逐步演练状态迁移、工具故障重试、上下文预算治理与 Checkpoint 恢复',
  },
  'durable-execution': {
    id: 'agent-runtime-sim',
    title: 'Durable Execution 崩溃恢复与零重复调用模拟器',
    subtitle: '注入进程强杀故障，实时观察 WAL Checkpoint 如何跳过已完成步骤实现幂等续跑',
  },
  'context-compiler': {
    id: 'context-budget-sim',
    title: 'Context Token 预算编译、前缀保活与 RRF 融合模拟器',
    subtitle: '拖动各段 Token 预算，观察前缀缓存命中、大输出外置句柄与 RRF 混合检索排序',
  },
  'hybrid-memory': {
    id: 'context-budget-sim',
    title: '混合检索 RRF 倒数排名融合与上下文注入预算器',
    subtitle: '调节 BM25 与向量检索排名，直观理解 RRF 平滑融合与记忆窗口配额管理',
  },
  'mcp-protocol': {
    id: 'mcp-a2a-inspector',
    title: 'MCP & A2A 双协议 JSON-RPC 2.0 报文帧步进检查器',
    subtitle: '逐帧拆解 MCP 握手/工具调用 isError 与 A2A Agent Card/异步 Task 协作协议',
  },
  'a2a-interop-protocol': {
    id: 'mcp-a2a-inspector',
    title: 'A2A 跨智能体互操作与 MCP 纵向总线双协议检查器',
    subtitle: '切换对比 A2A Agent Card + Task 状态机与 MCP JSON-RPC 2.0 真实报文载荷',
  },
  'gpu-architecture': {
    id: 'gpu-memory-hierarchy',
    title: 'GPU 存储层次与 Tiling 访存模拟器',
    subtitle: '探索 Register / Shared Memory / L2 / HBM 带宽延迟差异与分块复用收益',
  },
  'roofline-arithmetic': {
    id: 'roofline-calculator',
    title: 'Roofline 交互式性能边界计算器',
    subtitle: '实时调整算力、显存带宽与算术强度，观察理想屋顶、经验屋顶与拐点变化',
  },
  'paged-attention': {
    id: 'kv-paged-simulator',
    title: 'KV Cache 分页与 Prefix Cache 复用模拟器',
    subtitle: '动态演练 BlockTable 映射、物理块分配回收、Copy-on-Write 与碎片率对比',
  },
  'agentic-prefix-kv': {
    id: 'kv-paged-simulator',
    title: 'Prefix Cache 多轮前缀复用模拟器',
    subtitle: '动态演练多轮 Agent 共享系统提示词下的 KV 物理块引用计数与命中节省',
  },
  'continuous-batching': {
    id: 'continuous-batching-sim',
    title: 'Continuous Batching & Chunked Prefill 调度模拟器',
    subtitle: '对比 Static Batching 与迭代级调度下的气泡浪费、TTFT 与 TPOT 表现',
  },
  'triton-kernels': {
    id: 'online-softmax-tiler',
    title: '片上 SRAM 分块归约与 Online Softmax 步进可视化',
    subtitle: '逐块观察最大值动态重缩放与单遍 HBM 读写如何把带宽利用率推至物理上限',
  },
  'flash-attention': {
    id: 'online-softmax-tiler',
    title: 'FlashAttention Online Softmax 逐 Tile 重缩放模拟器',
    subtitle: '在 Tile 3 注入极大离群值，亲眼见证 Online Softmax 零误差重缩放且零 O(N²) 显存',
  },
  'train-memory-zero': {
    id: 'zero-4d-parallel-sim',
    title: 'ZeRO-1/2/3 与 4D 并行单卡显存/通信交互沙盘',
    subtitle: '自由组合 7B/70B/671B 模型与 ZeRO/TP/PP/CP，实时核对 80GB HBM 红线与通信开销',
  },
  'nccl-3d-parallel': {
    id: 'zero-4d-parallel-sim',
    title: '3D / 4D 分布式并行显存切分与集合通信计算沙盘',
    subtitle: '量化对比 DP/ZeRO、TP AllReduce 与 PP 气泡在多机多卡规模下的真实权衡',
  },
  'moe-cp-scaling': {
    id: 'dualpipe-moe-sim',
    title: 'DualPipe 零气泡甘特图与 MoE 优惠券陷阱/Aux-Free 模拟器',
    subtitle: '对比 1F1B 与 DualPipe 双向通信重叠，实时计算单专家有效 Batch 与动态偏置收敛',
  },
  'quant-spec-decode': {
    id: 'quant-spec-curve-sim',
    title: 'W4A16/FP8 量化收益拐点与投机解码加速比双实验室',
    subtitle: '绘制不同 Batch 下的量化 Roofline 交叉拐点，并动态调节 (α, γ, c) 测投机解码收益',
  },
  'chunked-pd-serving': {
    id: 'pd-disagg-router-sim',
    title: 'Chunked Prefill、PD 分离与集群 Prefix-Aware 路由沙盘',
    subtitle: '对比共卡、分块预填充与 PD 分离下的 P99 TTFT/TPOT，以及多实例 KV 命中路由',
  },
  'cluster-routing-epd': {
    id: 'pd-disagg-router-sim',
    title: 'Dynamo / llm-d 集群前缀感知路由与 PD/EPD 分离模拟器',
    subtitle: '模拟 4 副本集群下轮询 vs Prefix-Aware Radix 路由的 KV 命中率与尾延迟差距',
  },
  'agentic-rl-infra': {
    id: 'grpo-loss-mask-sim',
    title: 'Agentic GRPO 多轮轨迹与 Observation loss_mask 诊断器',
    subtitle: '一键注入 Off-by-1 移位错位与漏掩码 Bug，直观定位策略梯度污染 Token',
  },
};

export const STUDIO_STATE_FILENAME = '.studio-state.json';

export function readStudioState(workspaceRoot) {
  const statePath = path.join(workspaceRoot, STUDIO_STATE_FILENAME);
  if (!fs.existsSync(statePath)) {
    return {
      quizPassed: {},
      labVerified: {},
      fsrs: { cards: {}, reviewedToday: 0, lastDay: '' },
      drillStats: { total: 0, correct: 0, streak: 0, bestStreak: 0 },
    };
  }
  try {
    const parsed = JSON.parse(fs.readFileSync(statePath, 'utf8'));
    return {
      quizPassed: parsed.quizPassed && typeof parsed.quizPassed === 'object' ? parsed.quizPassed : {},
      labVerified: parsed.labVerified && typeof parsed.labVerified === 'object' ? parsed.labVerified : {},
      fsrs: parsed.fsrs && typeof parsed.fsrs === 'object'
        ? {
            cards: parsed.fsrs.cards && typeof parsed.fsrs.cards === 'object' ? parsed.fsrs.cards : {},
            reviewedToday: Number(parsed.fsrs.reviewedToday || 0),
            lastDay: String(parsed.fsrs.lastDay || ''),
          }
        : { cards: {}, reviewedToday: 0, lastDay: '' },
      drillStats: parsed.drillStats && typeof parsed.drillStats === 'object'
        ? {
            total: Number(parsed.drillStats.total || 0),
            correct: Number(parsed.drillStats.correct || 0),
            streak: Number(parsed.drillStats.streak || 0),
            bestStreak: Number(parsed.drillStats.bestStreak || 0),
          }
        : { total: 0, correct: 0, streak: 0, bestStreak: 0 },
    };
  } catch {
    return {
      quizPassed: {},
      labVerified: {},
      fsrs: { cards: {}, reviewedToday: 0, lastDay: '' },
      drillStats: { total: 0, correct: 0, streak: 0, bestStreak: 0 },
    };
  }
}

export function writeStudioState(workspaceRoot, nextState) {
  const statePath = path.join(workspaceRoot, STUDIO_STATE_FILENAME);
  const payload = {
    updatedAt: new Date().toISOString(),
    quizPassed: nextState.quizPassed || {},
    labVerified: nextState.labVerified || {},
    fsrs: nextState.fsrs || { cards: {}, reviewedToday: 0, lastDay: '' },
    drillStats: nextState.drillStats || { total: 0, correct: 0, streak: 0, bestStreak: 0 },
  };
  fs.writeFileSync(statePath, JSON.stringify(payload, null, 2), 'utf8');
  return payload;
}

export const STAGE_IDS = new Set(STAGES.map((s) => s.id));
export const VALID_STATUSES = new Set(['todo', 'learning', 'mastered']);
export const READ_ALLOWED_TOP = new Set([
  ...STAGE_IDS,
  'papers',
  'inbox',
  'templates',
  'projects',
  'README.md',
  'ROADMAP.md',
  'PROGRESS.md',
  'GITHUB_RESOURCES.md',
]);
export const WRITE_ALLOWED_TOP = new Set([
  ...STAGE_IDS,
  'papers',
  'inbox',
  'projects',
  'PROGRESS.md',
  'ROADMAP.md',
  'GITHUB_RESOURCES.md',
]);

export function readGlossary(workspaceRoot) {
  const glossaryPath = path.join(workspaceRoot, 'studio', 'data', 'glossary.json');
  if (!fs.existsSync(glossaryPath)) return { version: 1, terms: [] };
  try {
    return JSON.parse(fs.readFileSync(glossaryPath, 'utf8'));
  } catch {
    return { version: 1, terms: [] };
  }
}

export function readRepoAbsorptions(workspaceRoot) {
  const repoPath = path.join(workspaceRoot, 'studio', 'data', 'repo-absorptions.json');
  if (!fs.existsSync(repoPath)) return { version: 1, repos: [] };
  try {
    return JSON.parse(fs.readFileSync(repoPath, 'utf8'));
  } catch {
    return { version: 1, repos: [] };
  }
}

export function buildFsrsCardSeed(workspaceRoot, snapshot) {
  const cards = [];
  for (const stage of snapshot.stages) {
    for (const node of stage.nodes) {
      const abs = path.join(workspaceRoot, node.indexPath);
      if (!fs.existsSync(abs)) continue;
      const raw = fs.readFileSync(abs, 'utf8');
      const sec7Idx = raw.search(/^##\s+7\./m);
      if (sec7Idx === -1) continue;
      const sec7 = raw.slice(sec7Idx);
      const qRe = /(?:^|\n)\d+\.\s+\*\*([\s\S]*?)\*\*\s*\r?\n+[\s\S]*?<details[^>]*>\s*<summary>[\s\S]*?<\/summary>([\s\S]*?)<\/details>/gi;
      let m;
      let idx = 0;
      while ((m = qRe.exec(sec7)) !== null) {
        const front = m[1].replace(/\s+/g, ' ').trim();
        const back = m[2].replace(/\r\n/g, '\n').trim();
        if (front && back) {
          cards.push({
            id: `quiz:${node.id}:${idx}`,
            kind: 'quiz',
            stageId: stage.id,
            stageLabel: `${stage.shortLabel} · ${stage.title}`,
            nodeId: node.id,
            nodeTitle: node.title,
            front,
            back,
            tags: [stage.id, node.id, 'self-check'],
          });
        }
        idx += 1;
      }
    }
  }

  const glossary = readGlossary(workspaceRoot);
  for (const t of glossary.terms || []) {
    cards.push({
      id: `term:${t.term.toLowerCase().replace(/[^a-z0-9]+/g, '-')}`,
      kind: 'glossary',
      stageId: t.stageId || '00a-zero-foundations',
      stageLabel: '术语白话速记',
      nodeId: t.nodeId || '',
      nodeTitle: `${t.term} (${t.zh})`,
      front: `请用第一性原理和生活类比解释：${t.term}（${t.zh}）是什么？解决什么核心问题？`,
      back: `${t.oneLiner}\n\n白话类比：${t.analogy}`,
      tags: ['glossary', t.nodeId || 'core'],
    });
  }
  return cards;
}

const EXT_TO_LANG = {
  '.py': 'python',
  '.cpp': 'cpp',
  '.cc': 'cpp',
  '.cxx': 'cpp',
  '.cu': 'cpp',
  '.cuh': 'cpp',
  '.c': 'c',
  '.h': 'cpp',
  '.hpp': 'cpp',
  '.js': 'javascript',
  '.mjs': 'javascript',
  '.ts': 'typescript',
  '.json': 'json',
  '.yaml': 'yaml',
  '.yml': 'yaml',
  '.sh': 'bash',
  '.ps1': 'powershell',
  '.sql': 'sql',
  '.toml': 'ini',
  '.dockerfile': 'dockerfile',
};

export function escapeHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

export function normalizeRelPath(inputPath) {
  const cleaned = String(inputPath || '')
    .replace(/\\/g, '/')
    .replace(/^\/+/, '');
  if (!cleaned || cleaned.includes('..') || cleaned.includes('\0')) {
    return null;
  }
  return cleaned;
}

export function resolveWorkspacePath(workspaceRoot, relPath, mode = 'read') {
  const normalized = normalizeRelPath(relPath);
  if (!normalized) return null;
  const top = normalized.split('/')[0];
  const allowedSet = mode === 'write' ? WRITE_ALLOWED_TOP : READ_ALLOWED_TOP;
  if (!allowedSet.has(top)) return null;

  const abs = path.resolve(workspaceRoot, normalized);
  if (!abs.startsWith(workspaceRoot + path.sep) && abs !== workspaceRoot) {
    return null;
  }
  return { normalized, abs };
}

export function canDeletePath(relPath) {
  const normalized = normalizeRelPath(relPath);
  if (!normalized) return false;
  const parts = normalized.split('/');
  if (parts[0] === 'inbox' && parts.length === 2 && parts[1] !== 'README.md') return true;
  if (parts[0] === 'papers' && parts.length === 2 && parts[1] !== 'README.md') return true;
  if (
    STAGE_IDS.has(parts[0]) &&
    parts.length === 4 &&
    parts[2] === 'notes' &&
    parts[3] !== '.gitkeep'
  ) {
    return true;
  }
  return false;
}

function resolveRelativeMdHref(workspaceRoot, href, baseFilePath) {
  if (!href || /^(https?:|mailto:|#)/i.test(href)) return null;
  const cleanHref = href.split('#')[0].split('?')[0];
  if (!cleanHref.toLowerCase().endsWith('.md')) return null;
  const baseDir = baseFilePath ? path.posix.dirname(baseFilePath) : '';
  const joined = path.posix.normalize(path.posix.join(baseDir, cleanHref));
  const check = resolveWorkspacePath(workspaceRoot, joined, 'read');
  return check ? check.normalized : null;
}

export function renderMarkdown(workspaceRoot, markdown, { filePath = '', isPaperTable = false } = {}) {
  const codeBlocks = [];
  const inlineCodes = [];
  const mathBlocks = [];

  let text = String(markdown || '').replace(/(^|\n)(```[\s\S]*?\n```(?=\n|$))/g, (m, lead, block) => {
    const token = `@@STUDIO_FENCE_${codeBlocks.length}@@`;
    codeBlocks.push(block);
    return `${lead}${token}`;
  });

  text = text.replace(/`[^`\n]+`/g, (span) => {
    const token = `@@STUDIO_ICODE_${inlineCodes.length}@@`;
    inlineCodes.push(span);
    return token;
  });

  text = text.replace(/\$\$([\s\S]+?)\$\$/g, (_, expr) => {
    const token = `@@STUDIO_MATH_${mathBlocks.length}@@`;
    const html = `<div class="math-block">${katex.renderToString(expr.trim(), {
      displayMode: true,
      throwOnError: false,
      strict: false,
    })}</div>`;
    mathBlocks.push(html);
    return `\n\n${token}\n\n`;
  });

  text = text.replace(/(?<!\\)\$(?!\s)([^\n$`]+?)(?<!\s)(?<!\\)\$/g, (_, expr) => {
    const token = `@@STUDIO_MATH_${mathBlocks.length}@@`;
    const html = katex.renderToString(expr.trim(), {
      displayMode: false,
      throwOnError: false,
      strict: false,
    });
    mathBlocks.push(html);
    return token;
  });

  text = text.replace(/@@STUDIO_ICODE_(\d+)@@/g, (_, idx) => inlineCodes[Number(idx)]);
  text = text.replace(/@@STUDIO_FENCE_(\d+)@@/g, (_, idx) => codeBlocks[Number(idx)]);

  const renderer = new marked.Renderer();
  renderer.code = ({ text: codeText, lang }) => {
    const language = (lang || '').trim().toLowerCase();
    if (language === 'mermaid') {
      return `<div class="mermaid-card"><div class="mermaid">${escapeHtml(codeText)}</div></div>`;
    }
    let highlighted;
    const displayLang = language || 'text';
    if (language && hljs.getLanguage(language)) {
      highlighted = hljs.highlight(codeText, { language }).value;
    } else if (!language) {
      highlighted = escapeHtml(codeText);
    } else {
      highlighted = hljs.highlightAuto(codeText).value;
    }
    return `<div class="code-card"><div class="code-card__head"><span class="code-card__lang">${escapeHtml(
      displayLang
    )}</span><button type="button" class="code-copy-btn" data-copy-code>复制</button></div><pre><code class="hljs language-${escapeHtml(
      displayLang
    )}">${highlighted}</code></pre></div>`;
  };

  const origLink = renderer.link.bind(renderer);
  renderer.link = (token) => {
    const internalTarget = resolveRelativeMdHref(workspaceRoot, token.href, filePath);
    if (internalTarget) {
      const label = marked.parseInline(token.text || token.href);
      return `<a href="#file=${encodeURIComponent(internalTarget)}" class="md-internal-link" data-workspace-href="${escapeHtml(
        internalTarget
      )}">${label}</a>`;
    }
    const html = origLink(token);
    if (/^https?:\/\//i.test(token.href || '')) {
      return html.replace('<a ', '<a target="_blank" rel="noopener noreferrer" ');
    }
    return html;
  };

  const origHeading = renderer.heading.bind(renderer);
  renderer.heading = (token) => {
    const html = origHeading(token);
    if (token.depth === 2) {
      const m = String(token.text || '').match(/^(\d+)\./);
      if (m) {
        return html.replace('<h2', `<h2 id="sec-${m[1]}"`);
      }
    }
    return html;
  };

  let html = marked.parse(text, { gfm: true, breaks: false, renderer });
  html = html.replace(/<table>([\s\S]*?)<\/table>/gi, '<div class="table-wrap"><table>$1</table></div>');
  html = html.replace(/<p>\s*@@STUDIO_MATH_(\d+)@@\s*<\/p>/g, (_, idx) => mathBlocks[Number(idx)]);
  html = html.replace(/@@STUDIO_MATH_(\d+)@@/g, (_, idx) => mathBlocks[Number(idx)]);

  let taskIdx = 0;
  html = html.replace(/<input([^>]*type="checkbox"[^>]*)>/gi, (tag, attrs) => {
    const cleanedAttrs = attrs.replace(/\sdisabled(?:="")?/gi, '');
    const out = `<input class="studio-task-checkbox" data-checkbox-index="${taskIdx}"${cleanedAttrs}>`;
    taskIdx += 1;
    return out;
  });

  if (isPaperTable) {
    let paperIdx = 0;
    html = html.replace(/<td([^>]*)>\s*<code>\[([ xX])\]<\/code>\s*<\/td>/gi, (_, tdAttrs, mark) => {
      const checked = mark.toLowerCase() === 'x' ? ' checked' : '';
      const out = `<td${tdAttrs}><label class="paper-check-label"><input type="checkbox" class="studio-paper-checkbox" data-paper-checkbox-index="${paperIdx}"${checked}></label></td>`;
      paperIdx += 1;
      return out;
    });
  }

  // Wrap numbered H2 sections (## 0. .. ## 7.) into true cognitive-depth blocks (L0/L1/L2/L3)
  const secMatches = [...html.matchAll(/<h2 id="sec-(\d+)"[^>]*>/gi)];
  if (secMatches.length >= 4) {
    const tierForSec = (num) => {
      if (num === 0) return 'L0';
      if (num === 1 || num === 2) return 'L1';
      if (num === 4) return 'L3';
      return 'L2';
    };
    const tierBadgeForSec = (num) => {
      if (num === 0) return 'L0 · 5 分钟零基础直觉';
      if (num === 1) return 'L1 · 为什么必须解决';
      if (num === 2) return 'L1 · 核心原理深挖';
      if (num === 3) return 'L2 · 工程实战代码';
      if (num === 4) return 'L3 · 开源书 × 源码 × 论文';
      if (num === 5) return 'L2 · 知识掌握清单';
      if (num === 6) return 'L2 · 红灯动手 Kata Lab';
      if (num === 7) return 'L2 · 闭卷过关自检';
      return 'L2 · 扩展';
    };

    const intro = html.slice(0, secMatches[0].index);
    const parts = [intro ? `<div class="lecture-intro">${intro}</div>` : ''];
    for (let i = 0; i < secMatches.length; i += 1) {
      const cur = secMatches[i];
      const next = secMatches[i + 1];
      const secNum = Number(cur[1]);
      let chunk = html.slice(cur.index, next ? next.index : html.length);

      const h2TextMatch = chunk.match(/<h2[^>]*>([\s\S]*?)<\/h2>/i);
      const secTitle = h2TextMatch ? h2TextMatch[1].replace(/<[^>]+>/g, '').trim() : `§${secNum}`;
      const tier = tierForSec(secNum);
      const badge = tierBadgeForSec(secNum);

      if (secNum === 7) {
        let qIdx = 0;
        chunk = chunk.replace(/<details(\s|>)/gi, (m, after) => {
          const out = `<details data-quiz-index="${qIdx}"${after}`;
          qIdx += 1;
          return out;
        });
      }

      parts.push(
        `<section class="lecture-sec" data-sec="${secNum}" data-tier="${tier}" data-sec-title="${escapeHtml(secTitle)}" data-tier-badge="${escapeHtml(badge)}">${chunk}</section>`
      );
    }
    html = parts.join('\n');
  }

  return html;
}

export function countQuizDetails(markdown) {
  const sec7Idx = markdown.search(/^##\s+7\./m);
  if (sec7Idx === -1) return 0;
  const sec7 = markdown.slice(sec7Idx);
  const matches = sec7.match(/<details\b/gi);
  return matches ? matches.length : 0;
}

export function estimateReadingTime(markdown) {
  const secSplit = markdown.split(/^##\s+(?=\d+\.)/m);
  let l0Chars = 0;
  let l1Chars = 0;
  let l2Chars = 0;
  let l3Chars = 0;
  for (const part of secSplit) {
    const m = part.match(/^(\d+)\./);
    if (!m) {
      l0Chars += part.length;
      continue;
    }
    const n = Number(m[1]);
    if (n === 0) l0Chars += part.length;
    else if (n === 1 || n === 2) l1Chars += part.length;
    else if (n === 4) l3Chars += part.length;
    else l2Chars += part.length;
  }
  const l0Min = Math.max(5, Math.min(10, Math.round(l0Chars / 220) || 5));
  const l1Min = Math.max(15, Math.min(40, Math.round(l1Chars / 240 / 5) * 5 || 20));
  const l2Min = Math.max(30, Math.min(150, Math.round((l2Chars / 180 + 25) / 15) * 15));
  const l3Min = Math.max(20, Math.min(90, Math.round(l3Chars / 220 / 10) * 10 || 35));
  return { l0Min, l1Min, l2Min, l3Min };
}

function readNodeLabStatus(nodeDir) {
  const statusPath = path.join(nodeDir, 'labs', '.lab-status.json');
  if (!fs.existsSync(statusPath)) return null;
  try {
    const parsed = JSON.parse(fs.readFileSync(statusPath, 'utf8'));
    if (typeof parsed.passed === 'number' && typeof parsed.total === 'number') {
      return {
        passed: parsed.passed,
        total: parsed.total,
        failed: Math.max(0, parsed.total - parsed.passed),
        mode: String(parsed.mode || 'exercise'),
        todoStub: Boolean(parsed.todoStub),
        hardware: String(parsed.hardware || 'cpu'),
        elapsedMs: parsed.elapsedMs ?? null,
        updatedAt: parsed.updatedAt || null,
      };
    }
  } catch {
    // ignore malformed status file
  }
  return null;
}

export function computeNodeMastery(node, { quizPassedIndices = [], labManualVerified = false } = {}) {
  const checklistRatio = node.checklist.total > 0 ? node.checklist.checked / node.checklist.total : 1;
  const quizTotal = node.quizCount || 0;
  const quizDone = Math.min(quizTotal, quizPassedIndices.length);
  const quizRatio = quizTotal > 0 ? quizDone / quizTotal : 1;

  const hasAutoLab = Boolean(node.hasAutoLab);
  let labRatio = 0;
  let labSummary = '尚未配置或运行 Lab';
  let labMachineVerified = false;
  if (node.labStatus && node.labStatus.total > 0) {
    labRatio = node.labStatus.passed / node.labStatus.total;
    labMachineVerified = node.labStatus.passed === node.labStatus.total && !node.labStatus.todoStub;
    labSummary = labMachineVerified
      ? `✓ exercise.py 自动单测 ${node.labStatus.passed}/${node.labStatus.total} 通过 (${node.labStatus.hardware})`
      : node.labStatus.todoStub
        ? `红灯待写：exercise.py 仍有未完成 TODO (${node.labStatus.passed}/${node.labStatus.total})`
        : `exercise.py 测试 ${node.labStatus.passed}/${node.labStatus.total} 通过（待修复）`;
  } else if (!hasAutoLab && labManualVerified) {
    labRatio = 1;
    labSummary = '已手动确认完成实验验收';
  } else if (hasAutoLab) {
    labRatio = 0;
    labSummary = '待完成 exercise.py 并运行自动化单测';
  } else if (node.labs.length > 0) {
    labRatio = 0.25;
    labSummary = `已有 ${node.labs.length} 个实验文件，待运行测试`;
  }

  const paperCount = node.fusion?.paperCount || 0;
  const papersDone = node.fusion?.papersDone || 0;
  const hasNote = node.notes.length > 0;
  let outputRatio = 0;
  let outputSummary = '待沉淀个人笔记';
  if (hasNote && (paperCount === 0 || papersDone > 0)) {
    outputRatio = 1;
    outputSummary = `笔记 ${node.notes.length} 篇${paperCount ? ` · 论文 ${papersDone}/${paperCount}` : ''}`;
  } else if (hasNote) {
    outputRatio = 0.7;
    outputSummary = `笔记 ${node.notes.length} 篇（论文 ${papersDone}/${paperCount}）`;
  } else if (paperCount > 0 && papersDone > 0) {
    outputRatio = Math.min(0.8, papersDone / paperCount);
    outputSummary = `论文已读 ${papersDone}/${paperCount}（待写笔记）`;
  }

  const checklistScore = Math.round(checklistRatio * 30);
  const quizScore = Math.round(quizRatio * 20);
  const labScore = Math.round(labRatio * 35);
  const outputScore = Math.round(outputRatio * 15);
  const score = Math.min(100, checklistScore + quizScore + labScore + outputScore);

  const missing = [];
  if (checklistRatio < 0.8 && node.checklist.total > 0) {
    missing.push(`知识清单完成 ${node.checklist.checked}/${node.checklist.total}`);
  }
  if (quizRatio < 0.6 && quizTotal > 0) {
    missing.push(`闭卷自检题通过 ${quizDone}/${quizTotal}`);
  }
  if (labRatio < 1) {
    missing.push(labSummary);
  }
  if (outputRatio < 0.5) {
    missing.push('建议在 notes/ 沉淀 1 篇个人总结或勾选相关论文');
  }

  const labGateMet = !hasAutoLab || labMachineVerified;

  return {
    score,
    threshold: 75,
    ready: score >= 75 && labGateMet,
    labGateMet,
    missing,
    breakdown: {
      checklist: { weight: 30, score: checklistScore, done: node.checklist.checked, total: node.checklist.total },
      quiz: { weight: 20, score: quizScore, done: quizDone, total: quizTotal },
      lab: { weight: 35, score: labScore, summary: labSummary, verified: labRatio >= 1, machineVerified: labMachineVerified, hasAutoLab },
      output: { weight: 15, score: outputScore, summary: outputSummary },
    },
  };
}

export function renderCodeFile(content, filePath) {
  const ext = path.extname(filePath).toLowerCase();
  const lang = EXT_TO_LANG[ext] || 'plaintext';
  const highlighted = hljs.getLanguage(lang)
    ? hljs.highlight(content, { language: lang }).value
    : escapeHtml(content);
  return `<div class="code-card code-card--full"><div class="code-card__head"><span class="code-card__lang">${escapeHtml(
    path.basename(filePath)
  )} · ${escapeHtml(lang)}</span><button type="button" class="code-copy-btn" data-copy-code>复制全部</button></div><pre><code class="hljs language-${escapeHtml(
    lang
  )}">${highlighted}</code></pre></div>`;
}

export function countCheckboxes(markdown) {
  let total = 0;
  let checked = 0;
  let inFence = false;
  for (const line of markdown.split(/\r?\n/)) {
    if (/^\s*```/.test(line)) {
      inFence = !inFence;
      continue;
    }
    if (inFence) continue;
    const m = line.match(/^\s*[-*]\s+\[([ xX])\]\s+/);
    if (m) {
      total += 1;
      if (m[1].toLowerCase() === 'x') checked += 1;
    }
  }
  return { total, checked };
}

export function countPaperCheckboxes(markdown) {
  let total = 0;
  let checked = 0;
  for (const line of markdown.split(/\r?\n/)) {
    if (!line.trim().startsWith('|')) continue;
    const m = line.match(/\|\s*`\[([ xX])\]`\s*\|\s*$/);
    if (m) {
      total += 1;
      if (m[1].toLowerCase() === 'x') checked += 1;
    }
  }
  return { total, checked };
}

function extractTitle(content, fallback) {
  const m = content.match(/^#\s+(.+?)\s*$/m);
  return m ? m[1].replace(/[*_`]/g, '').trim() : fallback;
}

function listDirFiles(workspaceRoot, dirPath, { onlyMarkdown = false, excludeNames = [] } = {}) {
  if (!fs.existsSync(dirPath)) return [];
  const excluded = new Set(['.gitkeep', '.DS_Store', ...excludeNames]);
  return fs
    .readdirSync(dirPath, { withFileTypes: true })
    .filter((entry) => {
      if (!entry.isFile()) return false;
      if (excluded.has(entry.name) || entry.name.startsWith('.')) return false;
      if (onlyMarkdown && !entry.name.toLowerCase().endsWith('.md')) return false;
      return true;
    })
    .sort((a, b) => a.name.localeCompare(b.name, 'zh-CN'))
    .map((entry) => {
      const fullPath = path.join(dirPath, entry.name);
      const stat = fs.statSync(fullPath);
      const rel = path.relative(workspaceRoot, fullPath).replace(/\\/g, '/');
      let title = entry.name.replace(/\.md$/i, '');
      if (entry.name.toLowerCase().endsWith('.md')) {
        const raw = fs.readFileSync(fullPath, 'utf8');
        const parsed = matter(raw);
        title = parsed.data?.title || extractTitle(parsed.content, title);
      }
      return {
        name: entry.name,
        title,
        path: rel,
        size: stat.size,
        mtime: stat.mtime.toISOString(),
        ext: path.extname(entry.name).toLowerCase(),
      };
    });
}

function buildStageData(workspaceRoot, stageMeta) {
  const stageDir = path.join(workspaceRoot, stageMeta.id);
  if (!fs.existsSync(stageDir)) {
    return {
      ...stageMeta,
      readmePath: `${stageMeta.id}/README.md`,
      rows: [],
      nodes: [],
      edges: [],
      summary: {
        totalNodes: 0,
        totalNotes: 0,
        totalLabs: 0,
        checklistTotal: 0,
        checklistDone: 0,
        counts: { mastered: 0, learning: 0, unlocked: 0, locked: 0 },
      },
    };
  }

  const nodeDirs = fs
    .readdirSync(stageDir, { withFileTypes: true })
    .filter((d) => d.isDirectory() && !d.name.startsWith('.') && !d.name.startsWith('_'))
    .sort((a, b) => a.name.localeCompare(b.name));

  const rawNodes = [];
  const byId = new Map();

  for (const dirEntry of nodeDirs) {
    const nodeDir = path.join(stageDir, dirEntry.name);
    const indexPath = path.join(nodeDir, 'index.md');
    if (!fs.existsSync(indexPath)) continue;

    const raw = fs.readFileSync(indexPath, 'utf8');
    const parsed = matter(raw);
    const fm = parsed.data || {};
    const id = String(fm.id || dirEntry.name).trim();
    const rawStatus = VALID_STATUSES.has(fm.status) ? fm.status : 'todo';
    const prereqs = Array.isArray(fm.prereqs)
      ? [...new Set(fm.prereqs.map((p) => String(p).trim()).filter(Boolean))]
      : [];
    const crossPrereqs = Array.isArray(fm.crossPrereqs)
      ? [...new Set(fm.crossPrereqs.map((p) => String(p).trim()).filter(Boolean))]
      : [];

    const notes = listDirFiles(workspaceRoot, path.join(nodeDir, 'notes'), { onlyMarkdown: true });
    const labsDir = path.join(nodeDir, 'labs');
    const labs = listDirFiles(workspaceRoot, labsDir, { onlyMarkdown: false });
    const labNames = new Set(labs.map((f) => f.name));
    const hasAutoLab = labNames.has('test_correctness.py');
    const hasExercise = labNames.has('exercise.py');
    const hasSolution = labNames.has('solution.py');
    const hasBugs = labNames.has('bugs.py');
    const hasL0 = /^##\s+0\./m.test(parsed.content);
    const checklist = countCheckboxes(parsed.content);
    const quizCount = countQuizDetails(parsed.content);
    const estTime = estimateReadingTime(parsed.content);
    const labStatus = readNodeLabStatus(nodeDir);
    const widget = WIDGET_REGISTRY[id] || null;

    const record = {
      id,
      stageId: stageMeta.id,
      track: stageMeta.track,
      dirName: dirEntry.name,
      indexLabel: '00',
      title: String(fm.title || id).trim(),
      titleEn: String(fm.titleEn || fm.title || id).trim(),
      stage: String(fm.stage || '核心层').trim(),
      stageEn: String(fm.stageEn || fm.stage || 'Core').trim(),
      stageOrder: Number(fm.stageOrder || 1),
      order: Number(fm.order || 1),
      prereqs,
      crossPrereqs,
      dependents: [],
      crossDependents: [],
      allPrereqs: [...prereqs, ...crossPrereqs],
      allDependents: [],
      unmetCrossPrereqs: [],
      rawStatus,
      computedStatus: 'locked',
      stageComputedStatus: 'locked',
      deliverable: String(fm.deliverable || '').trim(),
      indexPath: `${stageMeta.id}/${dirEntry.name}/index.md`,
      notes,
      labs,
      hasAutoLab,
      hasExercise,
      hasSolution,
      hasBugs,
      hasL0,
      labStatus,
      checklist,
      quizCount,
      quizPassed: [],
      labManualVerified: false,
      estTime,
      widget,
      mastery: null,
    };

    rawNodes.push(record);
    byId.set(id, record);
  }

  const inDegree = new Map();
  const children = new Map();
  for (const n of rawNodes) {
    inDegree.set(n.id, n.prereqs.filter((p) => byId.has(p)).length);
    children.set(n.id, []);
  }
  for (const n of rawNodes) {
    for (const p of n.prereqs) {
      if (byId.has(p)) children.get(p).push(n.id);
    }
  }
  const queue = [];
  for (const n of rawNodes) {
    if (inDegree.get(n.id) === 0) queue.push(n.id);
  }
  const topo = [];
  while (queue.length > 0) {
    const curr = queue.shift();
    topo.push(curr);
    for (const child of children.get(curr) ?? []) {
      const rem = inDegree.get(child) - 1;
      inDegree.set(child, rem);
      if (rem === 0) queue.push(child);
    }
  }

  for (const id of topo) {
    const node = byId.get(id);
    const allMastered = node.prereqs.every((p) => !byId.has(p) || byId.get(p).stageComputedStatus === 'mastered');
    if (!allMastered) {
      node.stageComputedStatus = 'locked';
    } else if (node.rawStatus === 'todo') {
      node.stageComputedStatus = 'unlocked';
    } else {
      node.stageComputedStatus = node.rawStatus;
    }
    node.computedStatus = node.stageComputedStatus;
  }

  const sortedNodes = [...rawNodes].sort((a, b) => {
    if (a.stageOrder !== b.stageOrder) return a.stageOrder - b.stageOrder;
    if (a.order !== b.order) return a.order - b.order;
    return a.id.localeCompare(b.id);
  });

  const idxMap = new Map();
  sortedNodes.forEach((n, i) => {
    n.indexLabel = String(i + 1).padStart(2, '0');
    idxMap.set(n.id, i);
  });

  for (const n of sortedNodes) {
    n.prereqs.sort((a, b) => (idxMap.get(a) ?? 0) - (idxMap.get(b) ?? 0));
    const deps = (children.get(n.id) ?? []).sort((a, b) => (idxMap.get(a) ?? 0) - (idxMap.get(b) ?? 0));
    n.dependents = deps;
  }

  const edges = [];
  for (const n of sortedNodes) {
    for (const p of n.prereqs) {
      if (!byId.has(p)) continue;
      const from = byId.get(p);
      edges.push({
        id: `${p}->${n.id}`,
        from: p,
        to: n.id,
        kind: from.stageOrder === n.stageOrder ? 'same-row' : 'cross-row',
      });
    }
  }

  const rowMap = new Map();
  for (const n of sortedNodes) {
    if (!rowMap.has(n.stageOrder)) {
      rowMap.set(n.stageOrder, {
        stageOrder: n.stageOrder,
        stage: n.stage,
        stageEn: n.stageEn,
        nodeIds: [],
      });
    }
    rowMap.get(n.stageOrder).nodeIds.push(n.id);
  }
  const rows = [...rowMap.values()].sort((a, b) => a.stageOrder - b.stageOrder);

  return {
    ...stageMeta,
    readmePath: `${stageMeta.id}/README.md`,
    rows,
    nodes: sortedNodes,
    edges,
    summary: {
      totalNodes: sortedNodes.length,
      totalNotes: sortedNodes.reduce((sum, n) => sum + n.notes.length, 0),
      totalLabs: sortedNodes.reduce((sum, n) => sum + n.labs.length, 0),
      checklistTotal: sortedNodes.reduce((sum, n) => sum + n.checklist.total, 0),
      checklistDone: sortedNodes.reduce((sum, n) => sum + n.checklist.checked, 0),
      counts: {
        mastered: sortedNodes.filter((n) => n.computedStatus === 'mastered').length,
        learning: sortedNodes.filter((n) => n.computedStatus === 'learning').length,
        unlocked: sortedNodes.filter((n) => n.computedStatus === 'unlocked').length,
        locked: sortedNodes.filter((n) => n.computedStatus === 'locked').length,
      },
    },
  };
}

function splitMdTableRow(line) {
  const trimmed = line.trim().replace(/^\|/, '').replace(/\|$/, '');
  const cells = [];
  let curr = '';
  let inCode = false;
  for (let i = 0; i < trimmed.length; i += 1) {
    const ch = trimmed[i];
    if (ch === '`') {
      inCode = !inCode;
      curr += ch;
    } else if (ch === '|' && !inCode) {
      cells.push(curr.trim());
      curr = '';
    } else {
      curr += ch;
    }
  }
  cells.push(curr.trim());
  return cells;
}

function stripMdSyntax(str) {
  return String(str || '')
    .replace(/\[([^\]]+)\]\(([^)]+)\)/g, '$1')
    .replace(/\*\*([^*]+)\*\*/g, '$1')
    .replace(/\*([^*]+)\*/g, '$1')
    .replace(/`([^`]+)`/g, '$1')
    .replace(/\s+/g, ' ')
    .trim();
}

function extractExternalLinks(cell) {
  const links = [];
  const regex = /\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g;
  let m;
  while ((m = regex.exec(cell)) !== null) {
    links.push({
      label: stripMdSyntax(m[1]),
      url: m[2],
    });
  }
  return links;
}

function extractNodeIdsFromCell(cell, validNodeIds) {
  const found = [];
  const seen = new Set();
  const pushId = (raw) => {
    const id = String(raw || '').trim();
    if (id && validNodeIds.has(id) && !seen.has(id)) {
      seen.add(id);
      found.push(id);
    }
  };
  let m;
  const linkRe = /\/([a-z0-9][a-z0-9-_]*)\/index\.md/g;
  while ((m = linkRe.exec(cell)) !== null) pushId(m[1]);
  const codeRe = /`([a-z0-9][a-z0-9-_]*)`/g;
  while ((m = codeRe.exec(cell)) !== null) pushId(m[1]);
  return found;
}

function classifyResourceSection(sectionTitle) {
  if (/^一、/.test(sectionTitle)) return { kind: 'book', kindLabel: '开源书与索引' };
  if (/^二、/.test(sectionTitle)) return { kind: 'course', kindLabel: '名校公开课' };
  if (/^三、/.test(sectionTitle)) return { kind: 'kernel', kindLabel: 'GPU / 算子' };
  if (/^四、/.test(sectionTitle)) return { kind: 'engine', kindLabel: '推理引擎' };
  if (/^五、/.test(sectionTitle)) return { kind: 'serving', kindLabel: 'KV & Agentic Serving' };
  if (/^六、/.test(sectionTitle)) return { kind: 'train', kindLabel: '分布式训练 / RL' };
  if (/^七、/.test(sectionTitle)) return { kind: 'agent', kindLabel: 'Agent Infra 栈' };
  if (/^八、/.test(sectionTitle)) return { kind: 'interview', kindLabel: '面试与复盘' };
  return { kind: 'repo', kindLabel: '开源参考' };
}

export function parseGithubResources(markdown, validNodeIds) {
  const items = [];
  let sectionTitle = '';
  let headers = null;
  let inFence = false;

  for (const rawLine of String(markdown || '').split(/\r?\n/)) {
    const line = rawLine.trim();
    if (line.startsWith('```')) {
      inFence = !inFence;
      continue;
    }
    if (inFence) continue;
    if (line.startsWith('## ')) {
      sectionTitle = line.slice(3).trim();
      headers = null;
      continue;
    }
    if (!line.startsWith('|')) {
      if (!line) headers = null;
      continue;
    }
    const cells = splitMdTableRow(line);
    if (cells.every((c) => /^:?-{2,}:?$/.test(c))) continue;
    if (!headers) {
      headers = cells;
      continue;
    }
    if (cells.length < 3) continue;

    const { kind, kindLabel } = classifyResourceSection(sectionTitle);
    const hasSubCat = headers[0] === '分类';
    const subCategory = hasSubCat ? stripMdSyntax(cells[0]) : '';
    const nameCell = hasSubCat ? cells[1] : cells[0];
    const badgeCell = hasSubCat ? cells[2] : cells[1];
    const descCell = hasSubCat ? cells[3] : cells[2];
    const nodeCell = cells[cells.length - 1];
    const nodeIds = extractNodeIdsFromCell(nodeCell, validNodeIds);
    const links = extractExternalLinks(nameCell);
    const title = stripMdSyntax(nameCell);
    if (!title) continue;

    items.push({
      id: `res-${items.length}`,
      kind,
      kindLabel,
      sectionTitle,
      subCategory,
      title,
      badge: stripMdSyntax(badgeCell),
      summary: stripMdSyntax(descCell),
      links,
      nodeIds,
    });
  }
  return items;
}

export function parsePaperLibrary(markdown, validNodeIds) {
  const papers = [];
  let sectionTitle = '';
  let sectionKey = 'frontier';
  let paperIdx = 0;
  let inFence = false;

  for (const rawLine of String(markdown || '').split(/\r?\n/)) {
    const line = rawLine.trim();
    if (line.startsWith('```')) {
      inFence = !inFence;
      continue;
    }
    if (inFence) continue;
    if (line.startsWith('## ')) {
      sectionTitle = line.slice(3).trim();
      if (/前沿/.test(sectionTitle)) sectionKey = 'frontier';
      else if (/Agent/.test(sectionTitle)) sectionKey = 'agent';
      else sectionKey = 'ai-classic';
      continue;
    }
    if (!line.startsWith('|')) continue;
    const checkMatch = line.match(/\|\s*`\[([ xX])\]`\s*\|\s*$/);
    if (!checkMatch) continue;

    const cells = splitMdTableRow(line);
    if (cells.length < 6) continue;
    const checked = checkMatch[1].toLowerCase() === 'x';
    const priority = stripMdSyntax(cells[0]);
    const venue = stripMdSyntax(cells[1]);
    const titleCell = cells[2];
    const nodeCell = cells[3];
    const reproCell = cells[4];

    const boldMatch = titleCell.match(/\*\*([^*]+)\*\*/);
    const shortTitle = boldMatch ? boldMatch[1].trim() : stripMdSyntax(titleCell).slice(0, 48);
    const links = extractExternalLinks(titleCell);
    const nodeIds = extractNodeIdsFromCell(nodeCell, validNodeIds);

    papers.push({
      paperIndex: paperIdx,
      priority,
      venue,
      sectionTitle,
      sectionKey,
      shortTitle,
      fullTitle: stripMdSyntax(titleCell),
      links,
      nodeIds,
      repro: stripMdSyntax(reproCell),
      checked,
    });
    paperIdx += 1;
  }
  return papers;
}

export function buildWorkspaceSnapshot(workspaceRoot) {
  const stages = STAGES.map((s) => buildStageData(workspaceRoot, s));
  const studioState = readStudioState(workspaceRoot);
  const papersDir = path.join(workspaceRoot, 'papers');
  const inboxDir = path.join(workspaceRoot, 'inbox');
  const papersReadmePath = path.join(papersDir, 'README.md');
  const githubResourcesPath = path.join(workspaceRoot, 'GITHUB_RESOURCES.md');

  const papersRaw = fs.existsSync(papersReadmePath) ? fs.readFileSync(papersReadmePath, 'utf8') : '';
  const githubRaw = fs.existsSync(githubResourcesPath) ? fs.readFileSync(githubResourcesPath, 'utf8') : '';

  const papersChecklist = papersRaw ? countPaperCheckboxes(papersRaw) : { total: 0, checked: 0 };
  const paperNotes = listDirFiles(workspaceRoot, papersDir, { onlyMarkdown: true, excludeNames: ['README.md'] });
  const inboxNotes = listDirFiles(workspaceRoot, inboxDir, { onlyMarkdown: true, excludeNames: ['README.md'] });

  const nodeLookup = new Map();
  const globalById = new Map();
  const allNodes = [];
  for (const st of stages) {
    for (const n of st.nodes) {
      nodeLookup.set(n.id, {
        stageId: st.id,
        stageShortLabel: st.shortLabel,
        stageTitle: st.title,
        track: st.track,
        title: n.title,
        indexLabel: n.indexLabel,
      });
      globalById.set(n.id, n);
      allNodes.push(n);
    }
  }
  const validNodeIds = new Set(nodeLookup.keys());

  // Global cross-stage DAG resolution (Kahn topological sort across all 43 nodes)
  const gInDeg = new Map();
  const gChildren = new Map();
  const gCrossChildren = new Map();
  for (const n of allNodes) {
    gInDeg.set(n.id, 0);
    gChildren.set(n.id, []);
    gCrossChildren.set(n.id, []);
  }

  const globalEdges = [];
  for (const n of allNodes) {
    const validCross = n.crossPrereqs.filter((cp) => globalById.has(cp) && globalById.get(cp).stageId !== n.stageId);
    n.crossPrereqs = validCross;
    n.allPrereqs = [...new Set([...n.prereqs, ...n.crossPrereqs])].filter((p) => globalById.has(p));

    for (const p of n.allPrereqs) {
      gChildren.get(p).push(n.id);
      gInDeg.set(n.id, gInDeg.get(n.id) + 1);
      const isCross = globalById.get(p).stageId !== n.stageId;
      if (isCross) gCrossChildren.get(p).push(n.id);
      globalEdges.push({
        id: `${p}->${n.id}`,
        from: p,
        to: n.id,
        fromStage: globalById.get(p).stageId,
        toStage: n.stageId,
        crossStage: isCross,
      });
    }
  }

  const gQueue = allNodes.filter((n) => gInDeg.get(n.id) === 0).map((n) => n.id);
  const gTopo = [];
  while (gQueue.length > 0) {
    const curr = gQueue.shift();
    gTopo.push(curr);
    for (const nxt of gChildren.get(curr) ?? []) {
      const rem = gInDeg.get(nxt) - 1;
      gInDeg.set(nxt, rem);
      if (rem === 0) gQueue.push(nxt);
    }
  }

  for (const id of gTopo) {
    const n = globalById.get(id);
    const ready = n.allPrereqs.every((p) => globalById.get(p).computedStatus === 'mastered');
    if (!ready) n.computedStatus = 'locked';
    else if (n.rawStatus === 'todo') n.computedStatus = 'unlocked';
    else n.computedStatus = n.rawStatus;
  }

  for (const n of allNodes) {
    n.crossDependents = gCrossChildren.get(n.id) || [];
    n.allDependents = [...new Set([...n.dependents, ...n.crossDependents])];
    n.unmetCrossPrereqs = n.crossPrereqs
      .map((cp) => globalById.get(cp))
      .filter((p) => p && p.computedStatus !== 'mastered')
      .map((p) => ({
        id: p.id,
        stageId: p.stageId,
        stageShortLabel: nodeLookup.get(p.id)?.stageShortLabel || p.stageId,
        title: p.title,
        computedStatus: p.computedStatus,
      }));
  }

  const resources = parseGithubResources(githubRaw, validNodeIds);
  const papers = parsePaperLibrary(papersRaw, validNodeIds);

  const resByNode = new Map();
  for (const res of resources) {
    for (const nid of res.nodeIds) {
      if (!resByNode.has(nid)) resByNode.set(nid, []);
      resByNode.get(nid).push(res);
    }
  }

  const papersByNode = new Map();
  for (const p of papers) {
    for (const nid of p.nodeIds) {
      if (!papersByNode.has(nid)) papersByNode.set(nid, []);
      papersByNode.get(nid).push(p);
    }
  }

  for (const st of stages) {
    const stageResMap = new Map();
    const stagePaperMap = new Map();
    for (const n of st.nodes) {
      const nRes = resByNode.get(n.id) || [];
      const nPapers = papersByNode.get(n.id) || [];
      n.fusion = {
        resourceIds: nRes.map((r) => r.id),
        paperIndices: nPapers.map((p) => p.paperIndex),
        resourceCount: nRes.length,
        paperCount: nPapers.length,
        papersDone: nPapers.filter((p) => p.checked).length,
      };
      const nodeKey = `${st.id}/${n.id}`;
      const qPassed = Array.isArray(studioState.quizPassed[nodeKey])
        ? [...new Set(studioState.quizPassed[nodeKey].map(Number).filter((x) => Number.isInteger(x) && x >= 0))]
        : [];
      n.quizPassed = qPassed;
      n.labManualVerified = Boolean(studioState.labVerified[nodeKey]);
      n.mastery = computeNodeMastery(n, {
        quizPassedIndices: qPassed,
        labManualVerified: n.labManualVerified,
      });

      for (const r of nRes) stageResMap.set(r.id, r);
      for (const p of nPapers) stagePaperMap.set(p.paperIndex, p);
    }
    const stagePapers = [...stagePaperMap.values()].sort((a, b) => a.paperIndex - b.paperIndex);
    st.fusion = {
      resourceIds: [...stageResMap.keys()],
      paperIndices: stagePapers.map((p) => p.paperIndex),
      resourceCount: stageResMap.size,
      paperCount: stagePapers.length,
      papersDone: stagePapers.filter((p) => p.checked).length,
    };
    st.summary.counts = {
      mastered: st.nodes.filter((n) => n.computedStatus === 'mastered').length,
      learning: st.nodes.filter((n) => n.computedStatus === 'learning').length,
      unlocked: st.nodes.filter((n) => n.computedStatus === 'unlocked').length,
      locked: st.nodes.filter((n) => n.computedStatus === 'locked').length,
    };
    st.summary.labsVerified = st.nodes.filter((n) => n.mastery?.breakdown?.lab?.verified).length;
    st.summary.avgMastery = st.nodes.length
      ? Math.round(st.nodes.reduce((s, n) => s + (n.mastery?.score || 0), 0) / st.nodes.length)
      : 0;
  }

  const totals = {
    nodes: stages.reduce((s, st) => s + st.summary.totalNodes, 0),
    mastered: stages.reduce((s, st) => s + st.summary.counts.mastered, 0),
    learning: stages.reduce((s, st) => s + st.summary.counts.learning, 0),
    unlocked: stages.reduce((s, st) => s + st.summary.counts.unlocked, 0),
    locked: stages.reduce((s, st) => s + st.summary.counts.locked, 0),
    notes: stages.reduce((s, st) => s + st.summary.totalNotes, 0),
    labs: stages.reduce((s, st) => s + st.summary.totalLabs, 0),
    labsVerified: stages.reduce((s, st) => s + (st.summary.labsVerified || 0), 0),
    widgets: allNodes.filter((n) => Boolean(n.widget)).length,
    checklistTotal: stages.reduce((s, st) => s + st.summary.checklistTotal, 0),
    checklistDone: stages.reduce((s, st) => s + st.summary.checklistDone, 0),
    fusedResources: resources.length,
    fusedPapers: papers.length,
    totalEdges: globalEdges.length,
    crossStageEdges: globalEdges.filter((e) => e.crossStage).length,
    avgMastery: allNodes.length
      ? Math.round(allNodes.reduce((s, n) => s + (n.mastery?.score || 0), 0) / allNodes.length)
      : 0,
  };

  return {
    generatedAt: new Date().toISOString(),
    totals,
    stages,
    globalDag: {
      topoOrder: gTopo,
      edges: globalEdges,
    },
    fusion: {
      resources,
      papers,
      nodeLookup: Object.fromEntries(nodeLookup),
    },
    papers: {
      readmePath: 'papers/README.md',
      checklist: papersChecklist,
      notes: paperNotes,
    },
    inbox: {
      readmePath: 'inbox/README.md',
      notes: inboxNotes,
    },
    fsrs: studioState.fsrs,
    drillStats: studioState.drillStats,
  };
}

export function extractCheckboxesMap(markdown, kind = 'task') {
  const result = {};
  let idx = 0;
  let inFence = false;
  for (const line of String(markdown || '').split(/\r?\n/)) {
    if (/^\s*```/.test(line)) {
      inFence = !inFence;
      continue;
    }
    if (inFence) continue;
    if (kind === 'paper') {
      if (!line.trim().startsWith('|')) continue;
      const m = line.match(/\|\s*`\[([ xX])\]`\s*\|\s*$/);
      if (m) {
        result[String(idx)] = m[1].toLowerCase() === 'x';
        idx += 1;
      }
    } else {
      const m = line.match(/^\s*[-*]\s+\[([ xX])\]\s+/);
      if (m) {
        result[String(idx)] = m[1].toLowerCase() === 'x';
        idx += 1;
      }
    }
  }
  return result;
}

export function exportProgressSnapshot(workspaceRoot) {
  const snapshot = buildWorkspaceSnapshot(workspaceRoot);
  const studioState = readStudioState(workspaceRoot);
  const statuses = {};
  const checkboxes = {};

  for (const st of snapshot.stages) {
    for (const n of st.nodes) {
      const key = `${st.id}/${n.id}`;
      statuses[key] = n.rawStatus;
      const absIdx = path.join(workspaceRoot, n.indexPath);
      if (fs.existsSync(absIdx)) {
        checkboxes[n.indexPath] = extractCheckboxesMap(fs.readFileSync(absIdx, 'utf8'), 'task');
      }
    }
  }

  const papersPath = path.join(workspaceRoot, 'papers', 'README.md');
  if (fs.existsSync(papersPath)) {
    checkboxes['papers/README.md'] = extractCheckboxesMap(fs.readFileSync(papersPath, 'utf8'), 'paper');
  }

  return {
    schema: 'ai-infra-studio-progress-v3',
    exportedAt: new Date().toISOString(),
    source: 'local-workspace',
    statuses,
    checkboxes,
    quizPassed: studioState.quizPassed || {},
    labVerified: studioState.labVerified || {},
    fsrs: studioState.fsrs || { cards: {}, reviewedToday: 0, lastDay: '' },
    drillStats: studioState.drillStats || { total: 0, correct: 0, streak: 0, bestStreak: 0 },
  };
}

export function buildFilePayload(workspaceRoot, normalizedPath, absPath, { staticMode = false } = {}) {
  const content = fs.readFileSync(absPath, 'utf8');
  const isMd = normalizedPath.toLowerCase().endsWith('.md');
  const keepRawInStatic = normalizedPath.includes('/labs/') && normalizedPath.toLowerCase().endsWith('.py');
  let frontmatter = null;
  let body = content;
  if (isMd && content.startsWith('---')) {
    try {
      const parsed = matter(content);
      frontmatter = parsed.data;
      body = parsed.content;
    } catch {
      // keep raw
    }
  }
  const html = isMd
    ? renderMarkdown(workspaceRoot, body, {
        filePath: normalizedPath,
        isPaperTable: normalizedPath === 'papers/README.md',
      })
    : renderCodeFile(content, normalizedPath);

  return {
    path: normalizedPath,
    isMarkdown: isMd,
    content: staticMode && !keepRawInStatic ? '' : content,
    frontmatter,
    html,
    editable: staticMode ? false : Boolean(resolveWorkspacePath(workspaceRoot, normalizedPath, 'write')),
    deletable: staticMode ? false : canDeletePath(normalizedPath),
    mtime: fs.statSync(absPath).mtime.toISOString(),
  };
}

export function buildSearchCorpus(workspaceRoot, snapshot) {
  const entries = [];
  for (const stage of snapshot.stages) {
    for (const node of stage.nodes) {
      const idxPath = path.join(workspaceRoot, node.indexPath);
      const raw = fs.existsSync(idxPath) ? fs.readFileSync(idxPath, 'utf8') : '';
      let bodyText = raw;
      try {
        bodyText = matter(raw).content;
      } catch {
        bodyText = raw;
      }
      const plain = bodyText
        .replace(/```[\s\S]*?```/g, ' ')
        .replace(/[#>*`|]/g, ' ')
        .replace(/\s+/g, ' ')
        .trim();
      entries.push({
        type: 'node',
        stageId: stage.id,
        stageLabel: `${stage.shortLabel} · ${stage.title}`,
        nodeId: node.id,
        title: node.title,
        titleEn: node.titleEn,
        subtitle: `${node.indexLabel} · ${node.stage} · ${node.computedStatus}`,
        path: node.indexPath,
        deliverable: node.deliverable,
        text: plain,
      });

      for (const note of node.notes) {
        const full = path.join(workspaceRoot, note.path);
        const content = fs.existsSync(full) ? fs.readFileSync(full, 'utf8') : '';
        entries.push({
          type: 'note',
          stageId: stage.id,
          stageLabel: `${stage.shortLabel} · ${node.title}`,
          nodeId: node.id,
          title: note.title,
          subtitle: `笔记 · ${note.name}`,
          path: note.path,
          text: content.replace(/[#>*`|]/g, ' ').replace(/\s+/g, ' ').trim(),
        });
      }
    }
  }

  for (const [bucket, items, label] of [
    ['paper', snapshot.papers.notes, '论文精读'],
    ['inbox', snapshot.inbox.notes, '草稿箱'],
  ]) {
    for (const item of items) {
      const full = path.join(workspaceRoot, item.path);
      const content = fs.existsSync(full) ? fs.readFileSync(full, 'utf8') : '';
      entries.push({
        type: bucket,
        title: item.title,
        subtitle: `${label} · ${item.name}`,
        path: item.path,
        text: content.replace(/[#>*`|]/g, ' ').replace(/\s+/g, ' ').trim(),
      });
    }
  }

  // Also index papers/README.md and GITHUB_RESOURCES.md for quick paper/repo lookup
  for (const [rel, title, subtitle] of [
    ['papers/README.md', '必读与前沿论文总目', '论文精读与复现'],
    ['GITHUB_RESOURCES.md', 'GitHub 开源学习与复现资源总库', 'GitHub 资源库'],
  ]) {
    const abs = path.join(workspaceRoot, rel);
    if (fs.existsSync(abs)) {
      const content = fs.readFileSync(abs, 'utf8');
      entries.push({
        type: 'doc',
        title,
        subtitle,
        path: rel,
        text: content.replace(/[#>*`|]/g, ' ').replace(/\s+/g, ' ').trim(),
      });
    }
  }

  return entries;
}
