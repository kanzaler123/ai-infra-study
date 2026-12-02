import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const WORKSPACE_ROOT = path.resolve(__dirname, '..');
const SITE_ROOT = path.join(WORKSPACE_ROOT, 'kanzaler123.github.io');
const SITE_TRACKS_DIR = path.join(SITE_ROOT, 'src', 'content', 'tracks');

const STAGES = [
  {
    id: '00a-zero-foundations',
    order: 1,
    group: 'foundation',
    groupLabel: { en: 'Zero-to-Hero Ramp', zhCN: '零基础起跑梯' },
    shortTitle: { en: '00A · Zero Basics', zhCN: '00A · 零基础启蒙' },
    title: { en: 'Stage 0A · Zero-to-Dev & Systems Intuition', zhCN: '阶段 0A · 零基础编程与系统启蒙' },
    description: {
      en: 'Shell, Git, uv, Python engineering, binary/float representation, HTTP/JSON LLM APIs, CPU vs GPU intuition, and debugging.',
      zhCN: '终端、Git 与 Python 工程语法、二进制/浮点与存储延迟、HTTP/JSON 大模型调用、CPU vs GPU 直觉与单测排错。',
    },
  },
  {
    id: '00b-llm-from-scratch',
    order: 2,
    group: 'foundation',
    groupLabel: { en: 'Zero-to-Hero Ramp', zhCN: '零基础起跑梯' },
    shortTitle: { en: '00B · LLM Scratch', zhCN: '00B · 手写大模型' },
    title: { en: 'Stage 0B · Math Intuition & LLM from Scratch', zhCN: '阶段 0B · 数学直觉与从零手写 LLM' },
    description: {
      en: 'Matrix/probability intuition, micrograd autograd from scratch, BPE tokenization, self-attention with RoPE, modern Transformer, and mini-LLM training/sampling.',
      zhCN: '矩阵与交叉熵直觉、手写 micrograd 自动微分、BPE 分词、自注意力与 RoPE、现代 Transformer（GQA/SwiGLU）与最小 LLM 训推闭环。',
    },
  },
  {
    id: '00-foundations',
    order: 3,
    group: 'foundation',
    groupLabel: { en: 'Shared Foundations', zhCN: '双轨系统底座' },
    shortTitle: { en: '00C · Systems Base', zhCN: '00C · 系统底座' },
    title: { en: 'Stage 0C · Dual-Track Systems Foundations', zhCN: '阶段 0C · 双轨系统底层底座' },
    description: {
      en: 'Python asyncio concurrency, Linux process & container isolation, C++ memory hierarchy, and PyTorch/CUDA internals.',
      zhCN: 'Python 异步并发、Linux 进程与容器隔离、C++ 内存布局以及 PyTorch/CUDA 底层基础。',
    },
  },
  {
    id: '01-agent-infra-basics',
    order: 4,
    group: 'agent',
    groupLabel: { en: 'Agent Infra Track', zhCN: 'Agent Infra 轨' },
    shortTitle: { en: '01 · Agent Basics', zhCN: '01 · Agent 入门' },
    title: { en: 'Stage 1 · Agent Infra Basics', zhCN: '阶段 1 · Agent Infra 入门' },
    description: {
      en: 'Explicit FSM loops, structured tool calling, MCP protocol, tool gateways, context compilation, and hybrid memory.',
      zhCN: '显式状态机、工具调用与结构化输出、MCP 协议、工具网关、上下文编译与混合记忆。',
    },
  },
  {
    id: '02-agent-infra-advanced',
    order: 5,
    group: 'agent',
    groupLabel: { en: 'Agent Infra Track', zhCN: 'Agent Infra 轨' },
    shortTitle: { en: '02 · Agent Advanced', zhCN: '02 · Agent 进阶' },
    title: { en: 'Stage 2 · Agent Infra Advanced', zhCN: '阶段 2 · Agent Infra 进阶' },
    description: {
      en: 'Durable checkpointing, multi-agent orchestration, hardened sandboxes & warm pools, OTel tracing, replay, and eval CI gates.',
      zhCN: '持久化断点续跑、多 Agent 编排、加固沙箱与暖池、OTel 全链路追踪、轨迹回放与回归评测门禁。',
    },
  },
  {
    id: '03-ai-infra-basics',
    order: 6,
    group: 'ai',
    groupLabel: { en: 'AI Infra Track', zhCN: 'AI Infra 轨' },
    shortTitle: { en: '03 · AI Infra Basics', zhCN: '03 · AI Infra 入门' },
    title: { en: 'Stage 3 · AI Infra Basics', zhCN: '阶段 3 · AI Infra 入门' },
    description: {
      en: 'GPU memory hierarchy, Roofline arithmetic, Prefill/Decode KV cache, PagedAttention, Triton kernel fusion, and continuous batching.',
      zhCN: 'GPU 架构与存储层次、Roofline 算术、推理两阶段与 KV 账本、PagedAttention、Triton 算子融合与连续批处理。',
    },
  },
  {
    id: '04-ai-infra-advanced',
    order: 7,
    group: 'ai',
    groupLabel: { en: 'AI Infra Track', zhCN: 'AI Infra 轨' },
    shortTitle: { en: '04 · AI Infra Advanced', zhCN: '04 · AI Infra 进阶' },
    title: { en: 'Stage 4 · AI Infra Advanced', zhCN: '阶段 4 · AI Infra 进阶' },
    description: {
      en: 'CUDA GEMM optimization, FlashAttention, Chunked Prefill & PD disaggregation, quantization, ZeRO/3D parallelism, MoE, and Nsight profiling.',
      zhCN: 'CUDA 归约与 GEMM、FlashAttention、分块预填充与 PD 分离、量化与投机解码、ZeRO/3D 并行、MoE 与 nsys/ncu 剖析。',
    },
  },
  {
    id: '05-capstone-and-internship',
    order: 8,
    group: 'convergence',
    groupLabel: { en: 'Convergence & Prep', zhCN: '跨方向融合' },
    shortTitle: { en: '05 · Convergence', zhCN: '05 · 融合与实战' },
    title: { en: 'Stage 5 · Convergence & Capstone', zhCN: '阶段 5 · 融合项目与实战' },
    description: {
      en: 'Agentic prefix & KV cache co-design, constrained decoding FSMs, Agentic RL infra, end-to-end capstone benchmarking, and system design.',
      zhCN: 'Agent 前缀与 KV 协同、语法受限解码引擎、Agentic RL 基础设施、端到端融合项目压测与系统设计。',
    },
  },
];

const OLD_DEMO_TRACKS = ['ai-agent', 'systems-lab'];

const WORD_CHAR_RE = /[\u4e00-\u9fffA-Za-z0-9]/;
const PUNCT_CHAR_RE = /[（()）“”"'《》【】「」『』\[\]{}%`·—–\-！？。，；：!?]/;

function fixCjkCommonMarkBold(line) {
  if (!line.includes('**')) return line;
  let out = '';
  let i = 0;
  const n = line.length;

  while (i < n) {
    if (line[i] === '`') {
      let tickLen = 0;
      while (i + tickLen < n && line[i + tickLen] === '`') tickLen += 1;
      const closeIdx = line.indexOf('`'.repeat(tickLen), i + tickLen);
      if (closeIdx !== -1) {
        out += line.slice(i, closeIdx + tickLen);
        i = closeIdx + tickLen;
        continue;
      }
    }

    if (line[i] === '*' && line[i + 1] === '*' && line[i + 2] !== '*') {
      let j = i + 2;
      let foundClose = -1;
      while (j < n) {
        if (line[j] === '`') {
          let tickLen = 0;
          while (j + tickLen < n && line[j + tickLen] === '`') tickLen += 1;
          const closeTick = line.indexOf('`'.repeat(tickLen), j + tickLen);
          if (closeTick !== -1) {
            j = closeTick + tickLen;
            continue;
          }
        }
        if (line[j] === '*' && line[j + 1] === '*' && line[j + 2] !== '*') {
          foundClose = j;
          break;
        }
        j += 1;
      }

      if (foundClose > i + 2) {
        const inner = line.slice(i + 2, foundClose);
        const prevChar = i > 0 ? line[i - 1] : '';
        const nextChar = foundClose + 2 < n ? line[foundClose + 2] : '';
        const firstInner = inner[0] ?? '';
        const lastInner = inner[inner.length - 1] ?? '';

        const openFlankIssue = WORD_CHAR_RE.test(prevChar) && PUNCT_CHAR_RE.test(firstInner);
        const closeFlankIssue = PUNCT_CHAR_RE.test(lastInner) && WORD_CHAR_RE.test(nextChar);

        if (openFlankIssue || closeFlankIssue) {
          out += `<strong>${inner}</strong>`;
        } else {
          out += `**${inner}**`;
        }
        i = foundClose + 2;
        continue;
      }
    }

    out += line[i];
    i += 1;
  }

  return out;
}

function normalizeMathAndTypography(markdown) {
  const lines = markdown.split('\n');
  const result = [];
  let inFence = false;
  let inDisplayMath = false;

  const ensureBlankBefore = () => {
    if (result.length > 0 && result[result.length - 1].trim() !== '') {
      result.push('');
    }
  };

  for (let i = 0; i < lines.length; i += 1) {
    const line = lines[i];
    const trimmed = line.trim();
    if (/^```/.test(trimmed)) {
      inFence = !inFence;
      result.push(line);
      continue;
    }
    if (inFence) {
      result.push(line);
      continue;
    }

    if (trimmed === '$$') {
      if (!inDisplayMath) {
        ensureBlankBefore();
        inDisplayMath = true;
        result.push(line);
      } else {
        inDisplayMath = false;
        result.push(line);
        const nextLine = lines[i + 1];
        if (nextLine !== undefined && nextLine.trim() !== '') {
          result.push('');
        }
      }
      continue;
    }

    if (inDisplayMath) {
      const closeTail = line.match(/^(\s*)(.+?)\$\$\s*$/);
      if (closeTail) {
        const indent = closeTail[1];
        result.push(`${indent}${closeTail[2].trimEnd()}`, `${indent}$$`);
        inDisplayMath = false;
        const nextLine = lines[i + 1];
        if (nextLine !== undefined && nextLine.trim() !== '') {
          result.push('');
        }
      } else {
        result.push(line);
      }
      continue;
    }

    const singleMath = line.match(/^(\s*)\$\$(.+?)\$\$\s*$/);
    if (singleMath && !singleMath[2].includes('$$')) {
      const indent = singleMath[1];
      const expr = singleMath[2].trim();
      ensureBlankBefore();
      result.push(`${indent}$$`, `${indent}${expr}`, `${indent}$$`);
      const nextLine = lines[i + 1];
      if (nextLine !== undefined && nextLine.trim() !== '') {
        result.push('');
      }
      continue;
    }

    const openHead = line.match(/^(\s*)\$\$(\S.*)$/);
    if (openHead && !openHead[2].includes('$$')) {
      const indent = openHead[1];
      ensureBlankBefore();
      inDisplayMath = true;
      result.push(`${indent}$$`, `${indent}${openHead[2]}`);
      continue;
    }

    result.push(fixCjkCommonMarkBold(line));
  }

  return result.join('\n');
}

function rewriteMarkdownForSite(markdown, stageId) {
  let out = markdown.replace(/\r\n/g, '\n');

  // Fix: tidy local-studio-specific headings with or without backticks around ./labs/
  out = out.replace(/^(##\s+5\.\s+知识掌握清单)（可在\s*Studio\s*中勾选）\s*$/gm, '$1');
  out = out.replace(/^(##\s+6\.\s+[^\n]*?)（写进\s*`?\.\/labs\/`?）\s*$/gm, '$1');

  // Rewrite cross-stage relative markdown links (supports 00a, 00b, 00..05)
  out = out.replace(
    /\]\(\.\.\/\.\.\/(0[0-5][a-z]?-[a-z-]+)\/([a-z0-9-]+)\/index\.md(#[^)]*)?\)/g,
    (_, targetStage, targetNode, hash = '') => `](/notes/${targetStage}/${targetNode}/${hash})`
  );

  // Rewrite same-stage relative markdown links: ../<node>/index.md -> /notes/<stageId>/<node>/
  out = out.replace(
    /\]\(\.\.\/([a-z0-9-]+)\/index\.md(#[^)]*)?\)/g,
    (_, targetNode, hash = '') => `](/notes/${stageId}/${targetNode}/${hash})`
  );

  out = out.replace(
    /\[`?templates\/publish-to-site\.md`?\]\(\.\.\/\.\.\/templates\/publish-to-site\.md\)/g,
    '`templates/publish-to-site.md`'
  );
  out = out.replace(
    /\[`?kanzaler123\.github\.io\/GEMINI\.md`?\]\(\.\.\/\.\.\/kanzaler123\.github\.io\/GEMINI\.md\)/g,
    '`kanzaler123.github.io/GEMINI.md`'
  );

  out = normalizeMathAndTypography(out);

  return out;
}

function buildLabCompanionMarkdown(labsDir, nodeTitle) {
  if (!fs.existsSync(labsDir)) return null;
  const entries = fs
    .readdirSync(labsDir, { withFileTypes: true })
    .filter((e) => e.isFile() && !e.name.startsWith('.'))
    .map((e) => e.name);

  if (entries.length === 0) return null;

  const preferredOrder = ['README.md', 'exercise.py', 'test_correctness.py', 'bugs.py', 'benchmark.py', 'solution.py', 'starter.py'];
  entries.sort((a, b) => {
    const ia = preferredOrder.indexOf(a);
    const ib = preferredOrder.indexOf(b);
    if (ia !== -1 || ib !== -1) {
      return (ia === -1 ? 999 : ia) - (ib === -1 ? 999 : ib);
    }
    return a.localeCompare(b);
  });

  const sections = [
    '---',
    'noteTitle: 动手实验代码',
    'order: 1',
    '---',
    '',
    `# ${nodeTitle} · 动手实验代码`,
    '',
  ];

  for (const fileName of entries) {
    const raw = fs.readFileSync(path.join(labsDir, fileName), 'utf8').replace(/\r\n/g, '\n').trim();
    if (!raw) continue;
    if (fileName.toLowerCase() === 'readme.md') {
      const cleaned = raw.replace(/^#\s+/gm, '## ');
      sections.push(cleaned, '');
    } else if (fileName === 'solution.py') {
      sections.push(
        `## \`solution.py\`（参考实现，建议先独立完成 \`exercise.py\`）`,
        '',
        '<details><summary>点击展开完整参考实现</summary>',
        '',
        '```python',
        raw,
        '```',
        '',
        '</details>',
        ''
      );
    } else {
      const ext = path.extname(fileName).slice(1).toLowerCase();
      const lang = ext === 'py' ? 'python' : ext === 'sh' ? 'bash' : ext || 'text';
      sections.push(`## \`${fileName}\``, '', `\`\`\`${lang}`, raw, '```', '');
    }
  }

  return `${sections.join('\n').trim()}\n`;
}

function syncSharedWidgets() {
  const pairs = [
    ['studio/public/widgets.js', 'src/scripts/note-widgets.js'],
    ['studio/public/widgets-extra.js', 'src/scripts/widgets-extra.js'],
    ['studio/public/widgets-extra.css', 'src/styles/widgets-extra.css'],
  ];
  for (const [srcRel, dstRel] of pairs) {
    const src = path.join(WORKSPACE_ROOT, srcRel);
    const dst = path.join(SITE_ROOT, dstRel);
    if (fs.existsSync(src) && fs.existsSync(path.dirname(dst))) {
      const content = fs.readFileSync(src, 'utf8').replace(/\r\n/g, '\n');
      fs.writeFileSync(dst, content, 'utf8');
      console.log(`+ Synced ${srcRel} -> kanzaler123.github.io/${dstRel}`);
    }
  }
}

function main() {
  if (!fs.existsSync(SITE_TRACKS_DIR)) {
    throw new Error(`Site tracks directory not found: ${SITE_TRACKS_DIR}`);
  }

  for (const oldId of OLD_DEMO_TRACKS) {
    const oldDir = path.join(SITE_TRACKS_DIR, oldId);
    if (fs.existsSync(oldDir)) {
      fs.rmSync(oldDir, { recursive: true, force: true });
      console.log(`- Removed placeholder track: ${oldId}`);
    }
  }

  let totalNodes = 0;
  let totalLabs = 0;

  for (const stage of STAGES) {
    const srcStageDir = path.join(WORKSPACE_ROOT, stage.id);
    if (!fs.existsSync(srcStageDir)) {
      continue;
    }

    const dstStageDir = path.join(SITE_TRACKS_DIR, stage.id);
    fs.rmSync(dstStageDir, { recursive: true, force: true });
    fs.mkdirSync(dstStageDir, { recursive: true });

    const trackMeta = {
      title: stage.title,
      shortTitle: stage.shortTitle,
      description: stage.description,
      group: stage.group,
      groupLabel: stage.groupLabel,
      order: stage.order,
    };
    fs.writeFileSync(
      path.join(dstStageDir, '_track.json'),
      `${JSON.stringify(trackMeta, null, 2)}\n`,
      'utf8'
    );

    const nodeDirs = fs
      .readdirSync(srcStageDir, { withFileTypes: true })
      .filter((e) => e.isDirectory() && !e.name.startsWith('.') && !e.name.startsWith('_'))
      .sort((a, b) => a.name.localeCompare(b.name));

    for (const dirEntry of nodeDirs) {
      const nodeId = dirEntry.name;
      const srcNodeDir = path.join(srcStageDir, nodeId);
      const srcIndex = path.join(srcNodeDir, 'index.md');
      if (!fs.existsSync(srcIndex)) continue;

      const dstNodeDir = path.join(dstStageDir, nodeId);
      fs.mkdirSync(dstNodeDir, { recursive: true });

      const rawMd = fs.readFileSync(srcIndex, 'utf8');
      const transformed = rewriteMarkdownForSite(rawMd, stage.id);
      fs.writeFileSync(path.join(dstNodeDir, 'index.md'), transformed, 'utf8');
      totalNodes += 1;

      const titleMatch = transformed.match(/^title:\s*(.+)$/m);
      const nodeTitle = titleMatch ? titleMatch[1].trim() : nodeId;

      const labMd = buildLabCompanionMarkdown(path.join(srcNodeDir, 'labs'), nodeTitle);
      if (labMd) {
        fs.writeFileSync(path.join(dstNodeDir, 'lab.md'), labMd, 'utf8');
        totalLabs += 1;
      }
    }

    console.log(`+ Synced ${stage.id}: ${nodeDirs.length} nodes`);
  }

  syncSharedWidgets();
  console.log(`\nDone! Synced ${STAGES.length} stages, ${totalNodes} nodes, ${totalLabs} runnable lab tabs.`);
}

main();
