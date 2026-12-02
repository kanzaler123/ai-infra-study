import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');

const STAGE_DIRS = [
  '00a-zero-foundations',
  '00b-llm-from-scratch',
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
    const val = line.slice(colonIdx + 1).trim();

    if (val.startsWith('[') && val.endsWith(']')) {
      const inner = val.slice(1, -1).trim();
      data[key] = inner
        ? inner
            .split(',')
            .map((s) => s.trim().replace(/^['"]|['"]$/g, ''))
            .filter(Boolean)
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

function loadAndValidateStage(stageDirName) {
  const stagePath = path.join(ROOT, stageDirName);
  const errors = [];
  const warnings = [];

  if (!fs.existsSync(stagePath)) {
    return {
      stageDirName,
      errors: [`缺少阶段目录: ${stageDirName}`],
      warnings,
      nodes: [],
      edgeCount: 0,
      rowShape: '',
      labCount: 0,
      l0Count: 0,
    };
  }

  const nodeDirs = fs
    .readdirSync(stagePath, { withFileTypes: true })
    .filter((d) => d.isDirectory() && !d.name.startsWith('.') && !d.name.startsWith('_'))
    .sort((a, b) => a.name.localeCompare(b.name));

  const nodes = [];
  const byId = new Map();
  let labCount = 0;
  let l0Count = 0;

  for (const entry of nodeDirs) {
    const nodeDir = path.join(stagePath, entry.name);
    const indexPath = path.join(nodeDir, 'index.md');
    if (!fs.existsSync(indexPath)) {
      errors.push(`[${stageDirName}] 节点目录 "${entry.name}" 缺少 index.md`);
      continue;
    }

    const rawMd = fs.readFileSync(indexPath, 'utf8');
    const fm = parseFrontmatter(rawMd);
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
    if (fm.crossPrereqs !== undefined && !Array.isArray(fm.crossPrereqs)) {
      nodeErrs.push('crossPrereqs 必须为数组');
    }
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

    // Check L0 beginner intuition section presence
    const hasL0 = /^##\s+0\./m.test(rawMd);
    if (hasL0) l0Count += 1;
    else warnings.push(`[${stageDirName}/${entry.name}] 缺少 ## 0. 零基础直觉卡片`);

    // Check Lab TDD contract
    const labsDir = path.join(nodeDir, 'labs');
    const hasTest = fs.existsSync(path.join(labsDir, 'test_correctness.py'));
    const hasExercise = fs.existsSync(path.join(labsDir, 'exercise.py'));
    const hasSolution = fs.existsSync(path.join(labsDir, 'solution.py'));
    if (hasTest) {
      labCount += 1;
      if (hasExercise && !hasSolution) {
        warnings.push(`[${stageDirName}/${entry.name}] labs/ 有 exercise.py 但缺少 solution.py`);
      }
      if (hasSolution && !hasExercise) {
        warnings.push(`[${stageDirName}/${entry.name}] labs/ 有 solution.py 但缺少 exercise.py`);
      }
    } else {
      warnings.push(`[${stageDirName}/${entry.name}] 尚未配置可运行 Lab (labs/test_correctness.py)`);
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

    const rec = {
      ...fm,
      stageId: stageDirName,
      crossPrereqs: Array.isArray(fm.crossPrereqs) ? [...new Set(fm.crossPrereqs)] : [],
      computedStatus: 'locked',
      stageComputedStatus: 'locked',
      hasL0,
      hasLab: hasTest,
    };
    nodes.push(rec);
    byId.set(fm.id, rec);
  }

  // Intra-stage row width check (<= 4 per stageOrder) & intra-stage edge checks
  const rows = new Map();
  let edgeCount = 0;
  for (const n of nodes) {
    rows.set(n.stageOrder, (rows.get(n.stageOrder) ?? 0) + 1);
    for (const p of n.prereqs) {
      edgeCount += 1;
      const from = byId.get(p);
      if (!from) {
        errors.push(`[${stageDirName}] 节点 "${n.id}" 的阶段内 prereqs 引用了本阶段不存在的 "${p}"（跨阶段前置请写进 crossPrereqs）`);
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

  // Intra-stage Kahn check
  const inDegree = new Map();
  const children = new Map();
  for (const n of nodes) {
    inDegree.set(n.id, n.prereqs.filter((p) => byId.has(p)).length);
    children.set(n.id, []);
  }
  for (const n of nodes) {
    for (const p of n.prereqs) {
      if (children.has(p)) children.get(p).push(n.id);
    }
  }
  const queue = nodes.filter((n) => inDegree.get(n.id) === 0).map((n) => n.id);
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
    errors.push(`[${stageDirName}] 检测到阶段内依赖环路（拓扑排序仅处理 ${topo.length}/${nodes.length} 节点）`);
  }

  const rowShape = [...rows.entries()]
    .sort((a, b) => a[0] - b[0])
    .map(([, c]) => c)
    .join(' -> ');

  return { stageDirName, errors, warnings, nodes, edgeCount, rowShape, labCount, l0Count };
}

const stageResults = STAGE_DIRS.map(loadAndValidateStage);
const globalErrors = [];
const globalWarnings = [];
const globalById = new Map();
const allNodes = [];

for (const res of stageResults) {
  for (const n of res.nodes) {
    if (globalById.has(n.id)) {
      globalErrors.push(`[全局] 跨阶段重复节点 id: "${n.id}" (${globalById.get(n.id).stageId} vs ${n.stageId})`);
    } else {
      globalById.set(n.id, n);
      allNodes.push(n);
    }
  }
}

// Validate crossPrereqs & build full global DAG
let totalCrossEdges = 0;
const gInDegree = new Map();
const gChildren = new Map();
for (const n of allNodes) {
  gInDegree.set(n.id, 0);
  gChildren.set(n.id, []);
}

for (const n of allNodes) {
  const seenPrereqs = new Set();
  for (const p of n.prereqs) {
    if (globalById.has(p) && !seenPrereqs.has(p)) {
      seenPrereqs.add(p);
      gChildren.get(p).push(n.id);
      gInDegree.set(n.id, gInDegree.get(n.id) + 1);
    }
  }
  for (const cp of n.crossPrereqs) {
    totalCrossEdges += 1;
    const target = globalById.get(cp);
    if (!target) {
      globalErrors.push(`[${n.stageId}/${n.id}] crossPrereqs 引用了不存在的全局节点 "${cp}"`);
    } else if (target.stageId === n.stageId) {
      globalErrors.push(`[${n.stageId}/${n.id}] crossPrereqs 不应包含同阶段节点 "${cp}"（请改放 prereqs）`);
    } else if (cp === n.id) {
      globalErrors.push(`[${n.stageId}/${n.id}] crossPrereqs 存在自环`);
    } else if (!seenPrereqs.has(cp)) {
      seenPrereqs.add(cp);
      gChildren.get(cp).push(n.id);
      gInDegree.set(n.id, gInDegree.get(n.id) + 1);
    }
  }
}

// Global Kahn topological sort & global status derivation
const gQueue = allNodes.filter((n) => gInDegree.get(n.id) === 0).map((n) => n.id);
const gTopo = [];
while (gQueue.length > 0) {
  const curr = gQueue.shift();
  gTopo.push(curr);
  for (const nxt of gChildren.get(curr) ?? []) {
    const rem = gInDegree.get(nxt) - 1;
    gInDegree.set(nxt, rem);
    if (rem === 0) gQueue.push(nxt);
  }
}

if (globalErrors.length === 0 && gTopo.length !== allNodes.length) {
  globalErrors.push(`[全局 DAG] 检测到跨阶段依赖环路（全局拓扑仅处理 ${gTopo.length}/${allNodes.length} 节点）`);
} else {
  for (const id of gTopo) {
    const n = globalById.get(id);
    const allDeps = [...n.prereqs, ...n.crossPrereqs].filter((p) => globalById.has(p));
    const ready = allDeps.every((p) => globalById.get(p).computedStatus === 'mastered');
    if (!ready) n.computedStatus = 'locked';
    else if (n.status === 'todo') n.computedStatus = 'unlocked';
    else n.computedStatus = n.status;
  }
}

// Validate PROGRESS.md consistency against node frontmatters
const progressPath = path.join(ROOT, 'PROGRESS.md');
if (fs.existsSync(progressPath)) {
  const progressRaw = fs.readFileSync(progressPath, 'utf8');
  for (const n of allNodes) {
    const escaped = n.id.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const rowRe = new RegExp(`\\|\\s*\`${escaped}\`\\s*\\|[^|]+\\|\\s*\`(todo|learning|mastered)\`\\s*\\|`, 'm');
    const m = progressRaw.match(rowRe);
    if (!m) {
      globalWarnings.push(`[PROGRESS.md] 缺少节点 "${n.id}" (${n.stageId}) 的进度行`);
    } else if (m[1] !== n.status) {
      globalWarnings.push(
        `[PROGRESS.md] 节点 "${n.id}" 状态不一致: PROGRESS.md="${m[1]}" vs index.md="${n.status}"`
      );
    }
  }
}

let totalNodes = 0;
let totalIntraEdges = 0;
let totalLabs = 0;
let totalL0 = 0;
let totalErrors = globalErrors.length;
let totalWarnings = globalWarnings.length;

for (const res of stageResults) {
  totalErrors += res.errors.length;
  totalWarnings += res.warnings.length;
  totalNodes += res.nodes.length;
  totalIntraEdges += res.edgeCount;
  totalLabs += res.labCount;
  totalL0 += res.l0Count;
  const crossInStage = res.nodes.reduce((s, n) => s + n.crossPrereqs.length, 0);
  const counts = {
    mastered: res.nodes.filter((n) => n.computedStatus === 'mastered').length,
    learning: res.nodes.filter((n) => n.computedStatus === 'learning').length,
    unlocked: res.nodes.filter((n) => n.computedStatus === 'unlocked').length,
    locked: res.nodes.filter((n) => n.computedStatus === 'locked').length,
  };
  console.log(
    `[OK] ${res.stageDirName}: ${res.nodes.length} 节点 / ${res.edgeCount} 内边 + ${crossInStage} 跨边 / 层排布 [${res.rowShape}] / L0 ${res.l0Count}/${res.nodes.length} / Lab ${res.labCount}/${res.nodes.length} (已掌握 ${counts.mastered}, 学习中 ${counts.learning}, 已解锁 ${counts.unlocked}, 未解锁 ${counts.locked})`
  );
  for (const w of res.warnings) console.warn(`  [WARN] ${w}`);
  for (const e of res.errors) console.error(`  [ERR]  ${e}`);
}

for (const w of globalWarnings) console.warn(`  [WARN] ${w}`);
for (const e of globalErrors) console.error(`  [ERR]  ${e}`);

console.log(
  `\n全局 DAG 总计: ${STAGE_DIRS.length} 阶段 / ${totalNodes} 节点 / ${totalIntraEdges} 阶段内边 + ${totalCrossEdges} 跨阶段边 = ${totalIntraEdges + totalCrossEdges} 总依赖边 / L0 直觉 ${totalL0}/${totalNodes} / 可运行 Lab ${totalLabs}/${totalNodes} / 全局拓扑 ${gTopo.length}/${totalNodes} / ${totalErrors} 错误 / ${totalWarnings} 警告`
);
if (totalErrors > 0) process.exit(1);
