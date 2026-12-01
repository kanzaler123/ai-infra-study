import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');

const STAGE_DIRS = [
  '00-foundations',
  '01-agent-infra-basics',
  '02-agent-infra-advanced',
  '03-ai-infra-basics',
  '04-ai-infra-advanced',
  '05-capstone-and-internship',
];

const VALID_RAW_STATUSES = new Set(['todo', 'learning', 'mastered']);
const FORBIDDEN_MANUAL_STATUSES = new Set(['locked', 'unlocked']);
const ID_PATTERN = /^[a-z0-9][a-z0-9-_]*$/;

function parseFrontmatter(content) {
  const match = content.match(/^---\r?\n([\s\S]*?)\r?\n---/);
  if (!match) return null;
  const data = {};
  for (const rawLine of match[1].split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line || line.startsWith('#')) continue;
    const colonIdx = line.indexOf(':');
    if (colonIdx === -1) continue;
    const key = line.slice(0, colonIdx).trim();
    let val = line.slice(colonIdx + 1).trim();

    if (val.startsWith('[') && val.endsWith(']')) {
      const inner = val.slice(1, -1).trim();
      data[key] = inner
        ? inner.split(',').map((s) => s.trim().replace(/^['"]|['"]$/g, '')).filter(Boolean)
        : [];
    } else if (/^-?\d+$/.test(val)) {
      data[key] = Number.parseInt(val, 10);
    } else {
      data[key] = val.replace(/^['"]|['"]$/g, '');
    }
  }
  return data;
}

function visualZhWidth(str) {
  let width = 0;
  for (const ch of str) {
    width += ch.charCodeAt(0) > 127 ? 1 : 0.55;
  }
  return width;
}

function validateStage(stageDirName) {
  const stagePath = path.join(ROOT, stageDirName);
  const errors = [];
  const warnings = [];

  if (!fs.existsSync(stagePath)) {
    return { stageDirName, errors: [`缺少阶段目录: ${stageDirName}`], warnings, summary: null };
  }

  const nodeDirs = fs
    .readdirSync(stagePath, { withFileTypes: true })
    .filter((d) => d.isDirectory() && !d.name.startsWith('.') && !d.name.startsWith('_'))
    .sort((a, b) => a.name.localeCompare(b.name));

  const nodes = [];
  const byId = new Map();

  for (const entry of nodeDirs) {
    const nodeDir = path.join(stagePath, entry.name);
    const indexPath = path.join(nodeDir, 'index.md');
    if (!fs.existsSync(indexPath)) {
      errors.push(`[${stageDirName}] 节点目录 "${entry.name}" 缺少 index.md`);
      continue;
    }

    const fm = parseFrontmatter(fs.readFileSync(indexPath, 'utf8'));
    if (!fm) {
      errors.push(`[${stageDirName}/${entry.name}] 缺少 YAML Frontmatter`);
      continue;
    }

    const nodeErrs = [];
    if (!fm.id || !ID_PATTERN.test(String(fm.id))) nodeErrs.push(`非法 id: "${fm.id}"`);
    if (fm.id !== entry.name) nodeErrs.push(`id "${fm.id}" 与目录名 "${entry.name}" 不一致`);
    if (!fm.title) nodeErrs.push('缺少 title');
    if (!fm.titleEn) warnings.push(`[${stageDirName}/${entry.name}] 建议填写 titleEn`);
    if (!fm.stage) nodeErrs.push('缺少 stage');
    if (!Number.isInteger(fm.stageOrder) || fm.stageOrder < 1) nodeErrs.push('stageOrder 必须为正整数');
    if (!Number.isInteger(fm.order) || fm.order < 1) nodeErrs.push('order 必须为正整数');
    if (!Array.isArray(fm.prereqs)) nodeErrs.push('prereqs 必须为数组');
    if (FORBIDDEN_MANUAL_STATUSES.has(fm.status)) {
      nodeErrs.push(`禁止手动填写 status: "${fm.status}"`);
    } else if (!VALID_RAW_STATUSES.has(fm.status)) {
      nodeErrs.push(`非法 status: "${fm.status}"`);
    }
    if (!fm.deliverable) nodeErrs.push('缺少 deliverable');

    if (fm.title && visualZhWidth(fm.title) > 13.5) {
      warnings.push(`[${stageDirName}/${entry.name}] 中文标题偏长可能截断: "${fm.title}"`);
    }
    if (fm.titleEn && fm.titleEn.length > 28) {
      warnings.push(`[${stageDirName}/${entry.name}] 英文标题偏长可能截断 (${fm.titleEn.length}): "${fm.titleEn}"`);
    }

    if (nodeErrs.length > 0) {
      errors.push(`[${stageDirName}/${entry.name}] ${nodeErrs.join('; ')}`);
      continue;
    }

    if (byId.has(fm.id)) {
      errors.push(`[${stageDirName}] 重复节点 id: "${fm.id}"`);
      continue;
    }
    if (fm.prereqs.includes(fm.id)) {
      errors.push(`[${stageDirName}] 节点 "${fm.id}" 存在自环`);
      continue;
    }

    const rec = { ...fm, computedStatus: 'locked' };
    nodes.push(rec);
    byId.set(fm.id, rec);
  }

  // Row width check (<= 4 per stageOrder) & edge checks
  const rows = new Map();
  let edgeCount = 0;
  for (const n of nodes) {
    rows.set(n.stageOrder, (rows.get(n.stageOrder) ?? 0) + 1);
    for (const p of n.prereqs) {
      edgeCount += 1;
      const from = byId.get(p);
      if (!from) {
        errors.push(`[${stageDirName}] 节点 "${n.id}" 引用不存在的前置 "${p}"`);
      } else {
        if (from.stageOrder > n.stageOrder) {
          warnings.push(`[${stageDirName}] 逆向跨行边: ${p}(row ${from.stageOrder}) -> ${n.id}(row ${n.stageOrder})`);
        }
        if (Math.abs(n.stageOrder - from.stageOrder) > 1) {
          warnings.push(`[${stageDirName}] 跨多层跳边: ${p}(row ${from.stageOrder}) -> ${n.id}(row ${n.stageOrder})`);
        }
      }
    }
  }

  for (const [stageOrder, count] of rows.entries()) {
    if (count > 4) {
      errors.push(`[${stageDirName}] 第 ${stageOrder} 层有 ${count} 个节点，超过展示端单行 4 卡上限`);
    }
  }

  // Kahn topological sort & auto status derivation
  const inDegree = new Map();
  const children = new Map();
  for (const n of nodes) {
    inDegree.set(n.id, n.prereqs.length);
    children.set(n.id, []);
  }
  for (const n of nodes) {
    for (const p of n.prereqs) {
      if (children.has(p)) children.get(p).push(n.id);
    }
  }

  const queue = [];
  for (const n of nodes) {
    if (inDegree.get(n.id) === 0) queue.push(n.id);
  }
  const topo = [];
  while (queue.length > 0) {
    const curr = queue.shift();
    topo.push(curr);
    for (const nxt of children.get(curr) ?? []) {
      const rem = inDegree.get(nxt) - 1;
      inDegree.set(nxt, rem);
      if (rem === 0) queue.push(nxt);
    }
  }

  if (errors.length === 0 && topo.length !== nodes.length) {
    errors.push(`[${stageDirName}] 检测到依赖环路（拓扑排序仅处理 ${topo.length}/${nodes.length} 节点）`);
  }

  if (errors.length === 0) {
    for (const id of topo) {
      const n = byId.get(id);
      const ready = n.prereqs.every((p) => byId.get(p).computedStatus === 'mastered');
      if (!ready) n.computedStatus = 'locked';
      else if (n.status === 'todo') n.computedStatus = 'unlocked';
      else n.computedStatus = n.status;
    }
  }

  const rowShape = [...rows.entries()]
    .sort((a, b) => a[0] - b[0])
    .map(([, c]) => c)
    .join(' -> ');

  const counts = {
    mastered: nodes.filter((n) => n.computedStatus === 'mastered').length,
    learning: nodes.filter((n) => n.computedStatus === 'learning').length,
    unlocked: nodes.filter((n) => n.computedStatus === 'unlocked').length,
    locked: nodes.filter((n) => n.computedStatus === 'locked').length,
  };

  return {
    stageDirName,
    errors,
    warnings,
    summary: { nodeCount: nodes.length, edgeCount, rowShape, counts },
  };
}

let totalNodes = 0;
let totalEdges = 0;
let totalErrors = 0;
let totalWarnings = 0;

for (const dir of STAGE_DIRS) {
  const res = validateStage(dir);
  totalErrors += res.errors.length;
  totalWarnings += res.warnings.length;
  if (res.summary) {
    totalNodes += res.summary.nodeCount;
    totalEdges += res.summary.edgeCount;
    const { nodeCount, edgeCount, rowShape, counts } = res.summary;
    console.log(
      `[OK] ${dir}: ${nodeCount} 节点 / ${edgeCount} 边 / 层排布 [${rowShape}] (已掌握 ${counts.mastered}, 学习中 ${counts.learning}, 已解锁 ${counts.unlocked}, 未解锁 ${counts.locked})`
    );
  }
  for (const w of res.warnings) console.warn(`  [WARN] ${w}`);
  for (const e of res.errors) console.error(`  [ERR]  ${e}`);
}

console.log(`\n总计: ${STAGE_DIRS.length} 个阶段 / ${totalNodes} 个节点 / ${totalEdges} 条依赖边 / ${totalErrors} 错误 / ${totalWarnings} 警告`);
if (totalErrors > 0) process.exit(1);
