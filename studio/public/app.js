/* Lazy dynamic module loaders: defer ~380KB secondary modules until needed */
const _modCache = {};
function loadModuleOnce(key, specifier) {
  if (!_modCache[key]) _modCache[key] = import(specifier);
  return _modCache[key];
}
const loadWidgetsMod = () => loadModuleOnce('widgets', './widgets.js');
const loadFsrsMod = () => loadModuleOnce('fsrs', './fsrs.js');
const loadDrillsMod = () => loadModuleOnce('drills', './drills.js');
const loadExaminerMod = () => loadModuleOnce('examiner', './examiner.js');

const IS_STATIC = Boolean(window.__STUDIO_STATIC__);
const IS_PUBLIC_READER = IS_STATIC;
const STATIC_STORE_KEY = 'ai-infra-studio-static-v1';
const READING_TIER_KEY = 'studio-reading-tier-v4';

const STATUS_TEXT = {
  mastered: '已掌握',
  learning: '学习中',
  unlocked: '已解锁',
  locked: '未解锁',
  todo: '待学',
};

const state = {
  baseWorkspace: null,
  workspace: null,
  glossary: null,
  repoAbsorptions: [],
  fsrsCards: [],
  fsrsDeckScope: 'all', // all | learned
  fsrsState: { cards: {}, reviewedToday: 0, lastDay: '' },
  drillStats: { total: 0, correct: 0, streak: 0, bestStreak: 0, byCategory: {} },
  staticSearchCorpus: null,
  view: 'home', // home | stage | global-dag | node | overview | library | inbox | fsrs | drills
  globalTrackFilter: 'all', // all | zero | agent | ai | active | widget
  globalCrossMode: 'subtle', // subtle | show | hover
  readingTier: localStorage.getItem(READING_TIER_KEY) || 'L3', // L3 (Full default) | L2 | L1 | L0
  overviewTab: 'progress', // progress | roadmap | publish
  libraryTab: 'matrix', // matrix | papers/README.md | GITHUB_RESOURCES.md | papers/<note>.md
  libraryStageFilter: 'all',
  libraryTypeFilter: 'all', // all | absorptions | books-courses | repos | papers | papers-unread
  libraryQuery: '',
  stageId: '00a-zero-foundations',
  stageFilter: 'all', // all | active | mastered
  nodeId: null,
  activeFilePath: null,
  activeFile: null,
  editorMode: 'read', // read | split | edit
  draftContent: '',
  dirty: false,
  labOutputs: {},
  pendingMastered: null,
  pendingScrollAnchor: null,
  searchResults: [],
  searchCursor: 0,
};

function readStaticOverrides() {
  try {
    const raw = localStorage.getItem(STATIC_STORE_KEY);
    const parsed = raw ? JSON.parse(raw) : {};
    return {
      statuses: parsed.statuses && typeof parsed.statuses === 'object' ? parsed.statuses : {},
      checkboxes: parsed.checkboxes && typeof parsed.checkboxes === 'object' ? parsed.checkboxes : {},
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
            byCategory: parsed.drillStats.byCategory && typeof parsed.drillStats.byCategory === 'object' ? parsed.drillStats.byCategory : {},
          }
        : { total: 0, correct: 0, streak: 0, bestStreak: 0, byCategory: {} },
      pyodideDrafts: parsed.pyodideDrafts && typeof parsed.pyodideDrafts === 'object' ? parsed.pyodideDrafts : {},
      publicCompleted: parsed.publicCompleted && typeof parsed.publicCompleted === 'object' ? parsed.publicCompleted : {},
    };
  } catch {
    return {
      statuses: {},
      checkboxes: {},
      quizPassed: {},
      labVerified: {},
      fsrs: { cards: {}, reviewedToday: 0, lastDay: '' },
      drillStats: { total: 0, correct: 0, streak: 0, bestStreak: 0, byCategory: {} },
      pyodideDrafts: {},
      publicCompleted: {},
    };
  }
}

function writeStaticOverrides(overrides) {
  localStorage.setItem(STATIC_STORE_KEY, JSON.stringify(overrides));
}

function computeClientMastery(node) {
  const checklistRatio = node.checklist.total > 0 ? node.checklist.checked / node.checklist.total : 1;
  const quizTotal = node.quizCount || 0;
  const quizDone = Math.min(quizTotal, (node.quizPassed || []).length);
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
  } else if (!hasAutoLab && node.labManualVerified) {
    labRatio = 1;
    labSummary = '已手动确认完成实验验收';
  } else if (hasAutoLab) {
    labRatio = 0;
    labSummary = '待完成 exercise.py 并运行自动化单测';
  } else if ((node.labs || []).length > 0) {
    labRatio = 0.25;
    labSummary = `已有 ${node.labs.length} 个实验文件，待运行测试`;
  }

  const paperCount = node.fusion?.paperCount || 0;
  const papersDone = node.fusion?.papersDone || 0;
  const hasNote = (node.notes || []).length > 0;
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
  if (labRatio < 1) missing.push(labSummary);
  if (outputRatio < 0.5) missing.push('建议在 notes/ 沉淀 1 篇个人总结或勾选相关论文');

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

function applyStaticOverridesToWorkspace(baseWs) {
  const { statuses, checkboxes, quizPassed, labVerified } = readStaticOverrides();
  // Zero-clone fast path: skip 306KB structuredClone & full Kahn topo sort when no local overrides exist
  if (
    Object.keys(statuses).length === 0 &&
    Object.keys(checkboxes).length === 0 &&
    Object.keys(quizPassed).length === 0 &&
    Object.keys(labVerified).length === 0
  ) {
    return baseWs;
  }
  const ws = structuredClone(baseWs);

  const globalById = new Map();
  const allNodes = [];
  const stageShortMap = new Map(ws.stages.map((s) => [s.id, s.shortLabel]));

  for (const stage of ws.stages) {
    for (const node of stage.nodes) {
      const key = `${stage.id}/${node.id}`;
      if (statuses[key]) node.rawStatus = statuses[key];

      const boxMap = checkboxes[node.indexPath];
      if (boxMap) {
        let delta = 0;
        for (const v of Object.values(boxMap)) delta += v ? 1 : 0;
        node.checklist.checked = Math.min(node.checklist.total, delta);
      }

      if (Array.isArray(quizPassed[key])) {
        node.quizPassed = [...new Set(quizPassed[key].map(Number).filter((x) => Number.isInteger(x) && x >= 0))];
      }
      if (key in labVerified) {
        node.labManualVerified = Boolean(labVerified[key]);
      }

      globalById.set(node.id, node);
      allNodes.push(node);
    }
  }

  // Global cross-stage Kahn topological sort
  const inDeg = new Map();
  const children = new Map();
  for (const n of allNodes) {
    const deps = (n.allPrereqs || [...(n.prereqs || []), ...(n.crossPrereqs || [])]).filter((p) => globalById.has(p));
    n.allPrereqs = [...new Set(deps)];
    inDeg.set(n.id, n.allPrereqs.length);
    children.set(n.id, []);
  }
  for (const n of allNodes) {
    for (const p of n.allPrereqs) children.get(p).push(n.id);
  }
  const queue = allNodes.filter((n) => inDeg.get(n.id) === 0).map((n) => n.id);
  const topo = [];
  while (queue.length) {
    const curr = queue.shift();
    topo.push(curr);
    for (const ch of children.get(curr) || []) {
      const rem = inDeg.get(ch) - 1;
      inDeg.set(ch, rem);
      if (rem === 0) queue.push(ch);
    }
  }
  for (const id of topo) {
    const n = globalById.get(id);
    const ready = n.allPrereqs.every((p) => globalById.get(p).computedStatus === 'mastered');
    if (!ready) n.computedStatus = 'locked';
    else if (n.rawStatus === 'todo') n.computedStatus = 'unlocked';
    else n.computedStatus = n.rawStatus;
  }

  const paperMap = checkboxes['papers/README.md'];
  if (paperMap && ws.fusion?.papers) {
    for (const p of ws.fusion.papers) {
      const k = String(p.paperIndex);
      if (k in paperMap) p.checked = Boolean(paperMap[k]);
    }
    ws.papers.checklist.checked = ws.fusion.papers.filter((p) => p.checked).length;
    const checkedSet = new Set(ws.fusion.papers.filter((p) => p.checked).map((p) => p.paperIndex));
    for (const stage of ws.stages) {
      if (stage.fusion?.paperIndices) {
        stage.fusion.papersDone = stage.fusion.paperIndices.filter((i) => checkedSet.has(i)).length;
      }
      for (const n of stage.nodes) {
        if (n.fusion?.paperIndices) {
          n.fusion.papersDone = n.fusion.paperIndices.filter((i) => checkedSet.has(i)).length;
        }
      }
    }
  } else if (paperMap) {
    ws.papers.checklist.checked = Object.values(paperMap).filter(Boolean).length;
  }

  for (const stage of ws.stages) {
    for (const n of stage.nodes) {
      n.unmetCrossPrereqs = (n.crossPrereqs || [])
        .map((cp) => globalById.get(cp))
        .filter((p) => p && p.computedStatus !== 'mastered')
        .map((p) => ({
          id: p.id,
          stageId: p.stageId,
          stageShortLabel: stageShortMap.get(p.stageId) || p.stageId,
          title: p.title,
          computedStatus: p.computedStatus,
        }));
      n.mastery = computeClientMastery(n);
    }
    stage.summary.checklistDone = stage.nodes.reduce((s, n) => s + n.checklist.checked, 0);
    stage.summary.counts = {
      mastered: stage.nodes.filter((n) => n.computedStatus === 'mastered').length,
      learning: stage.nodes.filter((n) => n.computedStatus === 'learning').length,
      unlocked: stage.nodes.filter((n) => n.computedStatus === 'unlocked').length,
      locked: stage.nodes.filter((n) => n.computedStatus === 'locked').length,
    };
    stage.summary.labsVerified = stage.nodes.filter((n) => n.mastery?.breakdown?.lab?.verified).length;
    stage.summary.avgMastery = stage.nodes.length
      ? Math.round(stage.nodes.reduce((s, n) => s + (n.mastery?.score || 0), 0) / stage.nodes.length)
      : 0;
  }

  ws.totals = {
    ...ws.totals,
    nodes: ws.stages.reduce((s, st) => s + st.summary.totalNodes, 0),
    mastered: ws.stages.reduce((s, st) => s + st.summary.counts.mastered, 0),
    learning: ws.stages.reduce((s, st) => s + st.summary.counts.learning, 0),
    unlocked: ws.stages.reduce((s, st) => s + st.summary.counts.unlocked, 0),
    locked: ws.stages.reduce((s, st) => s + st.summary.counts.locked, 0),
    notes: ws.stages.reduce((s, st) => s + st.summary.totalNotes, 0),
    labs: ws.stages.reduce((s, st) => s + st.summary.totalLabs, 0),
    labsVerified: ws.stages.reduce((s, st) => s + (st.summary.labsVerified || 0), 0),
    checklistTotal: ws.stages.reduce((s, st) => s + st.summary.checklistTotal, 0),
    checklistDone: ws.stages.reduce((s, st) => s + st.summary.checklistDone, 0),
    fusedResources: ws.fusion?.resources?.length || 0,
    fusedPapers: ws.fusion?.papers?.length || 0,
    avgMastery: allNodes.length
      ? Math.round(allNodes.reduce((s, n) => s + (n.mastery?.score || 0), 0) / allNodes.length)
      : 0,
  };

  return ws;
}

async function fetchWorkspace({ refresh = false } = {}) {
  if (!IS_STATIC) return api(refresh ? '/api/workspace?refresh=1' : '/api/workspace');
  let raw = null;
  if (!refresh && window.__STUDIO_WS_PROMISE__) {
    const pre = window.__STUDIO_WS_PROMISE__;
    window.__STUDIO_WS_PROMISE__ = null;
    raw = await pre;
  }
  if (!raw) raw = await api('./data/workspace.json');
  state.baseWorkspace = raw;
  return applyStaticOverridesToWorkspace(raw);
}

async function fetchGlossary() {
  try {
    const data = IS_STATIC ? await api('./data/glossary.json') : await api('/api/glossary');
    return Array.isArray(data?.terms) ? data.terms : [];
  } catch {
    return [];
  }
}

async function fetchRepoAbsorptions() {
  try {
    const data = IS_STATIC ? await api('./data/repo-absorptions.json') : await api('/api/repos');
    return Array.isArray(data?.repos) ? data.repos : [];
  } catch {
    return [];
  }
}

async function fetchFsrsCards() {
  try {
    const data = IS_STATIC ? await api('./data/fsrs-cards.json') : await api('/api/fsrs/cards');
    const cards = Array.isArray(data?.cards) ? data.cards : [];
    const fsrs = data?.fsrs && typeof data.fsrs === 'object' ? data.fsrs : null;
    return { cards, fsrs };
  } catch {
    return { cards: [], fsrs: null };
  }
}

function getTodayIsoDay() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

function getActiveFsrsDeck(scope = state.fsrsDeckScope) {
  const all = Array.isArray(state.fsrsCards) ? state.fsrsCards : [];
  if (scope !== 'learned' || !state.workspace) return all;
  const learnedIds = new Set();
  for (const st of state.workspace.stages || []) {
    for (const n of st.nodes || []) {
      if (n.computedStatus === 'mastered' || n.computedStatus === 'learning' || n.rawStatus === 'mastered' || n.rawStatus === 'learning') {
        learnedIds.add(n.id);
      }
    }
  }
  const filtered = all.filter((c) => learnedIds.has(c.nodeId));
  return filtered.length ? filtered : all;
}

function computeFsrsDueCount() {
  const deck = getActiveFsrsDeck();
  const map = state.fsrsState?.cards || {};
  const now = Date.now();
  let due = 0;
  for (const c of deck) {
    const saved = map[c.id];
    if (!saved || saved.state === 'new' || Number(saved.dueAt || 0) <= now) {
      due += 1;
    }
  }
  return due;
}

async function persistFsrsState() {
  if (IS_STATIC) {
    const ov = readStaticOverrides();
    ov.fsrs = state.fsrsState;
    writeStaticOverrides(ov);
    return;
  }
  try {
    await api('/api/fsrs/state', {
      method: 'POST',
      body: JSON.stringify({ fsrs: state.fsrsState }),
    });
  } catch (err) {
    console.warn('FSRS state save warning:', err);
  }
}

async function persistDrillStats(nextStats) {
  state.drillStats = {
    total: Number(nextStats?.total || 0),
    correct: Number(nextStats?.correct || 0),
    streak: Number(nextStats?.streak || 0),
    bestStreak: Number(nextStats?.bestStreak || 0),
    byCategory: nextStats?.byCategory && typeof nextStats.byCategory === 'object' ? nextStats.byCategory : {},
  };
  if (IS_STATIC) {
    const ov = readStaticOverrides();
    ov.drillStats = state.drillStats;
    writeStaticOverrides(ov);
    return;
  }
  try {
    await api('/api/drills/stats', {
      method: 'POST',
      body: JSON.stringify({ stats: state.drillStats }),
    });
  } catch (err) {
    console.warn('Drill stats save warning:', err);
  }
}

let _repoAbsIndexSource = null;
let _repoAbsByNode = new Map();

function getRepoAbsorptionsForNode(nodeId) {
  const list = state.repoAbsorptions || [];
  if (_repoAbsIndexSource !== list) {
    _repoAbsIndexSource = list;
    _repoAbsByNode = new Map();
    for (const r of list) {
      if (!Array.isArray(r.nodeIds)) continue;
      for (const nid of r.nodeIds) {
        let bucket = _repoAbsByNode.get(nid);
        if (!bucket) {
          bucket = [];
          _repoAbsByNode.set(nid, bucket);
        }
        bucket.push(r);
      }
    }
  }
  return _repoAbsByNode.get(nodeId) || [];
}

function renderRepoAbsorptionCardHtml(repo, { showNodePills = false, nodeLookup = {} } = {}) {
  const tour = Array.isArray(repo.codeTour) ? repo.codeTour : [];
  const kata = repo.nanoCloneKata || '';
  const pillsHtml = showNodePills
    ? `<div class="library-card__nodes">${(repo.nodeIds || [])
        .map((nid) => {
          const meta = nodeLookup[nid];
          if (!meta) return '';
          return `<button type="button" class="node-pill-btn" data-matrix-jump="${escapeHtml(meta.stageId)}/${escapeHtml(nid)}"><small>${escapeHtml(meta.stageShortLabel)}</small><span>${escapeHtml(meta.title)}</span><small>§4 →</small></button>`;
        })
        .join('')}</div>`
    : '';
  return `
    <div class="repo-absorb-card">
      <div class="repo-absorb-card__head">
        <a class="repo-absorb-card__repo" href="${escapeHtml(repo.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(repo.repo)} ↗</a>
        <span class="fusion-kind-badge fusion-kind-badge--repo">${escapeHtml(repo.category || '源码四件套')}</span>
      </div>
      ${
        tour.length
          ? `<div class="repo-absorb-block">
              <span class="repo-absorb-block__label">① 源码导读路径 (Code Tour)</span>
              <ol class="repo-absorb-tour">${tour.map((step) => `<li>${escapeHtml(step)}</li>`).join('')}</ol>
            </div>`
          : ''
      }
      ${
        repo.benchmarkClaim
          ? `<div class="repo-absorb-block">
              <span class="repo-absorb-block__label">③ 受控复现验证主张 (Benchmark Claim)</span>
              <div class="repo-absorb-claim">${escapeHtml(repo.benchmarkClaim)}</div>
            </div>`
          : ''
      }
      ${
        repo.tradeoffCard
          ? `<div class="repo-absorb-block">
              <span class="repo-absorb-block__label">④ 架构设计取舍卡 (Trade-off Card)</span>
              <div class="repo-absorb-tradeoff">${escapeHtml(repo.tradeoffCard)}</div>
            </div>`
          : ''
      }
      <div class="repo-absorb-foot">
        <span class="repo-absorb-block__label">② 剥壳复刻 Kata</span>
        ${
          kata
            ? `<button type="button" class="btn btn--sm btn--primary" data-jump-kata="${escapeHtml(kata)}">✎ 直达 ${escapeHtml(kata.split('/').slice(-3).join('/'))} →</button>`
            : '<span class="fusion-summary__meta">内化于对应节点 Lab</span>'
        }
      </div>
      ${pillsHtml}
    </div>
  `;
}

/* Client-side LRU file cache + in-flight request deduplication + hover prefetch */
const FILE_CACHE_MAX = 96;
const fileCache = new Map();
const inFlightFiles = new Map();

function cacheFilePayload(file) {
  if (!file || !file.path) return;
  if (fileCache.has(file.path)) fileCache.delete(file.path);
  else if (fileCache.size >= FILE_CACHE_MAX) {
    const oldest = fileCache.keys().next().value;
    fileCache.delete(oldest);
  }
  fileCache.set(file.path, file);
}

function invalidateFileCache(relPath = null) {
  if (relPath) fileCache.delete(relPath);
  else fileCache.clear();
}

async function fetchFile(relPath, { bypassCache = false } = {}) {
  if (!bypassCache) {
    const hit = fileCache.get(relPath);
    if (hit) {
      fileCache.delete(relPath);
      fileCache.set(relPath, hit);
      return hit;
    }
    const pending = inFlightFiles.get(relPath);
    if (pending) return pending;
  }

  const reqPromise = (async () => {
    const data = !IS_STATIC
      ? await api(`/api/file?path=${encodeURIComponent(relPath)}`)
      : await api(
          `./data/files/${relPath
            .split('/')
            .map((seg) => encodeURIComponent(seg))
            .join('/')}.json`
        );
    cacheFilePayload(data);
    return data;
  })().finally(() => {
    inFlightFiles.delete(relPath);
  });

  inFlightFiles.set(relPath, reqPromise);
  return reqPromise;
}

function prefetchFile(relPath) {
  if (!relPath || fileCache.has(relPath) || inFlightFiles.has(relPath)) return;
  fetchFile(relPath).catch(() => {});
}

/* Pre-indexed zero-alloc integer bigram static search engine + instant metadata fallback */
let staticSearchIndex = null;
let staticSearchLoadPromise = null;

function preloadStaticSearchCorpus() {
  if (!IS_STATIC || state.staticSearchCorpus) return Promise.resolve(state.staticSearchCorpus);
  if (!staticSearchLoadPromise) {
    staticSearchLoadPromise = api('./data/search-index.json')
      .then((corpus) => {
        state.staticSearchCorpus = corpus;
        staticSearchIndex = buildClientSearchIndex(corpus);
        return corpus;
      })
      .catch((err) => {
        staticSearchLoadPromise = null;
        throw err;
      });
  }
  return staticSearchLoadPromise;
}

function searchWorkspaceMetadataInstant(q) {
  const ws = state.workspace;
  if (!ws) return [];
  const needle = q.toLowerCase();
  const hits = [];
  for (const stage of ws.stages || []) {
    const stageLabel = `${stage.shortLabel} · ${stage.title}`;
    for (const node of stage.nodes || []) {
      const hay = `${node.id} ${node.title} ${node.titleEn || ''} ${node.deliverable || ''}`.toLowerCase();
      if (!hay.includes(needle)) continue;
      const titleHit = node.title.toLowerCase().includes(needle) || node.id.includes(needle);
      hits.push({
        type: 'node',
        stageId: stage.id,
        stageLabel,
        nodeId: node.id,
        title: node.title,
        subtitle: IS_PUBLIC_READER
          ? `${node.indexLabel} · ${node.stage}`
          : `${node.indexLabel} · ${node.stage} · ${node.computedStatus}`,
        path: node.indexPath,
        snippet: node.deliverable || node.titleEn || node.indexPath,
        score: titleHit ? 10 : 5,
      });
    }
  }
  return hits.sort((a, b) => b.score - a.score).slice(0, 30);
}

function buildClientSearchIndex(corpus) {
  const docs = new Array(corpus.length);
  const uniMap = new Map();
  const biMap = new Map();
  for (let i = 0; i < corpus.length; i += 1) {
    const item = corpus[i];
    const textLower = item.text.toLowerCase();
    const titleLower = item.title.toLowerCase();
    const nodeIdLower = item.nodeId || '';
    const hayLower = `${nodeIdLower} ${item.title} ${item.titleEn || ''} ${item.deliverable || ''} ${item.text}`.toLowerCase();
    docs[i] = { item, hayLower, textLower, titleLower, nodeIdLower };

    const len = hayLower.length;
    if (len === 0) continue;
    let prev = hayLower.charCodeAt(0);
    let uArr = uniMap.get(prev);
    if (!uArr) uniMap.set(prev, [i]);
    else if (uArr[uArr.length - 1] !== i) uArr.push(i);
    for (let j = 1; j < len; j += 1) {
      const cur = hayLower.charCodeAt(j);
      uArr = uniMap.get(cur);
      if (!uArr) uniMap.set(cur, [i]);
      else if (uArr[uArr.length - 1] !== i) uArr.push(i);
      const bi = (prev << 16) | cur;
      let bArr = biMap.get(bi);
      if (!bArr) biMap.set(bi, [i]);
      else if (bArr[bArr.length - 1] !== i) bArr.push(i);
      prev = cur;
    }
  }
  return { docs, uniMap, biMap, stamp: new Uint32Array(corpus.length), gen: 0 };
}

async function searchWorkspace(q) {
  if (!IS_STATIC) {
    const data = await api(`/api/search?q=${encodeURIComponent(q)}`);
    return data.results || [];
  }
  if (!staticSearchIndex) {
    // Trigger full-text index download without blocking immediate title/node search
    preloadStaticSearchCorpus()
      .then(() => {
        const inputEl = $('#search-input');
        const modal = $('#search-modal');
        if (modal && !modal.hidden && inputEl && inputEl.value.trim() === q) {
          searchWorkspace(q).then((fullHits) => {
            if (inputEl.value.trim() === q) {
              state.searchResults = fullHits;
              state.searchCursor = 0;
              renderSearchResults();
            }
          });
        }
      })
      .catch(() => {});
    return searchWorkspaceMetadataInstant(q);
  }
  const needle = q.toLowerCase();
  if (!needle) return [];

  const idx = staticSearchIndex;
  let candidates;
  if (needle.length === 1) {
    candidates = idx.uniMap.get(needle.charCodeAt(0)) || [];
  } else {
    const lists = [];
    let miss = false;
    for (let k = 0; k < needle.length - 1; k += 1) {
      const l = idx.biMap.get((needle.charCodeAt(k) << 16) | needle.charCodeAt(k + 1));
      if (!l) {
        miss = true;
        break;
      }
      lists.push(l);
    }
    if (miss) {
      candidates = [];
    } else {
      lists.sort((a, b) => a.length - b.length);
      candidates = lists[0];
      for (let li = 1; li < lists.length; li += 1) {
        const nl = lists[li];
        idx.gen += 1;
        for (let x = 0; x < nl.length; x += 1) idx.stamp[nl[x]] = idx.gen;
        const next = [];
        for (let x = 0; x < candidates.length; x += 1) {
          if (idx.stamp[candidates[x]] === idx.gen) next.push(candidates[x]);
        }
        candidates = next;
        if (!candidates.length) break;
      }
    }
  }

  const hits = [];
  for (let i = 0; i < candidates.length; i += 1) {
    const doc = idx.docs[candidates[i]];
    if (!doc.hayLower.includes(needle)) continue;
    const item = doc.item;
    const pos = doc.textLower.indexOf(needle);
    const snippet =
      pos !== -1
        ? item.text.slice(Math.max(0, pos - 36), pos + needle.length + 72).trim()
        : item.deliverable || item.path;
    const titleHit = doc.titleLower.includes(needle) || doc.nodeIdLower.includes(needle);
    hits.push({
      type: item.type,
      stageId: item.stageId,
      stageLabel: item.stageLabel,
      nodeId: item.nodeId,
      title: item.title,
      subtitle: IS_PUBLIC_READER ? String(item.subtitle || '').replace(/\s*·\s*(locked|unlocked|learning|mastered|todo)\s*$/i, '') : item.subtitle,
      path: item.path,
      snippet,
      score: titleHit ? 10 : item.type === 'node' ? 5 : 3,
    });
  }
  return hits.sort((a, b) => b.score - a.score).slice(0, 30);
}

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

function escapeHtml(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function toast(message) {
  const stack = $('#toast-stack');
  const el = document.createElement('div');
  el.className = 'toast';
  el.textContent = message;
  stack.appendChild(el);
  setTimeout(() => el.remove(), 2600);
}

async function api(url, options = {}) {
  const method = (options.method || 'GET').toUpperCase();
  const headers = { ...(options.headers || {}) };
  if (method !== 'GET' && method !== 'HEAD' && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }
  const res = await fetch(url, { ...options, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || `请求失败 (${res.status})`);
  }
  if (method !== 'GET') {
    if (data?.file?.path) cacheFilePayload(data.file);
    if (method === 'DELETE' && url.startsWith('/api/file?')) {
      const p = new URLSearchParams(url.slice(url.indexOf('?') + 1)).get('path');
      if (p) invalidateFileCache(p);
    } else if (url.startsWith('/api/sync/import') || url.startsWith('/api/placement/apply')) {
      invalidateFileCache();
    }
  }
  return data;
}

/* Lazy Mermaid Loader: avoids downloading & parsing 3.57 MB until a diagram is actually rendered */
let mermaidLoadPromise = null;
function initMermaidForCurrentTheme() {
  if (!window.mermaid) return;
  const theme = document.documentElement.dataset.theme || 'light';
  window.mermaid.initialize({
    startOnLoad: false,
    theme: theme === 'dark' ? 'dark' : 'neutral',
    securityLevel: 'loose',
    flowchart: { useMaxWidth: false, htmlLabels: true },
    sequence: { useMaxWidth: false },
  });
}

function ensureMermaidLoaded() {
  if (window.mermaid) return Promise.resolve(window.mermaid);
  if (!mermaidLoadPromise) {
    mermaidLoadPromise = new Promise((resolve, reject) => {
      const s = document.createElement('script');
      s.src = './vendor/mermaid/mermaid.min.js';
      s.async = true;
      s.onload = () => {
        initMermaidForCurrentTheme();
        resolve(window.mermaid);
      };
      s.onerror = () => reject(new Error('Failed to load Mermaid'));
      document.head.appendChild(s);
    });
  }
  return mermaidLoadPromise;
}

/* Theme management */
function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;
  localStorage.setItem('studio-theme', theme);
  $('#theme-icon').textContent = theme === 'dark' ? '☀' : '☾';
  const hljsLink = $('#hljs-theme-link');
  hljsLink.href =
    theme === 'dark'
      ? './vendor/hljs-styles/github-dark-dimmed.min.css'
      : './vendor/hljs-styles/github.min.css';
  initMermaidForCurrentTheme();
}

async function renderMermaidDiagrams(container) {
  const blocks = $$('.mermaid', container).filter(
    (b) => !b.dataset.mermaidRendered && !b.closest('.is-tier-folded')
  );
  if (!blocks.length) return;
  try {
    const mermaid = await ensureMermaidLoaded();
    if (!mermaid || !container.isConnected) return;
    const visible = blocks.filter(
      (b) => b.isConnected && !b.dataset.mermaidRendered && !b.closest('.is-tier-folded')
    );
    if (!visible.length) return;
    visible.forEach((b) => {
      b.removeAttribute('data-processed');
      b.dataset.mermaidRendered = '1';
    });
    await mermaid.run({ nodes: visible });
  } catch (err) {
    console.warn('Mermaid render warning:', err);
  }
}

/* Sidebar rendering */
function renderSidebar() {
  const ws = state.workspace;
  if (!ws) return;

  const { totals } = ws;
  if (IS_PUBLIC_READER) {
    const pubDone = Object.values(readStaticOverrides().publicCompleted || {}).filter(Boolean).length;
    const totalW = totals.totalChars ? `${Math.round(totals.totalChars / 10000)} 万+ 字` : '专著级深读';
    $('#global-progress').innerHTML = `
      <div class="prog-row" style="margin-bottom:5px">
        <span>开源工程教科书</span>
        <strong>${ws.stages.length} 阶段 · ${totals.nodes} 章</strong>
      </div>
      ${
        pubDone > 0
          ? `<div class="prog-bar" style="margin-bottom:6px"><div class="prog-bar__fill prog-bar__fill--ok" style="width:${Math.round((pubDone / Math.max(1, totals.nodes)) * 100)}%"></div></div>`
          : ''
      }
      <div class="prog-stats" style="margin-top:0">
        <span>${pubDone > 0 ? `已学 ${pubDone}/${totals.nodes}` : totalW}</span>
        <span>${totals.widgets || 41} 仿真</span>
        <span>${ws.papers.checklist.total} 论文</span>
      </div>
    `;
    $('#badge-papers').textContent = `${ws.papers.checklist.total} 篇`;
    const inboxBtn = $('#utility-nav [data-view="inbox"]');
    if (inboxBtn) inboxBtn.hidden = true;
    const overviewLbl = $('#utility-nav [data-view="overview"] .nav-item__text');
    if (overviewLbl) overviewLbl.textContent = '路线总览';
  } else {
    const pct = totals.nodes ? Math.round((totals.mastered / totals.nodes) * 100) : 0;
    $('#global-progress').innerHTML = `
      <div class="prog-row">
        <span>总掌握进度</span>
        <strong>${totals.mastered} / ${totals.nodes} (${pct}%)</strong>
      </div>
      <div class="prog-bar"><div class="prog-bar__fill" style="width:${pct}%"></div></div>
      <div class="prog-stats">
        <span>学习中 ${totals.learning}</span>
        <span>论文 ${ws.papers.checklist.checked}/${ws.papers.checklist.total}</span>
        <span>清单 ${totals.checklistDone}/${totals.checklistTotal}</span>
      </div>
    `;
    $('#badge-papers').textContent = `${ws.papers.checklist.checked}/${ws.papers.checklist.total}`;
    $('#badge-inbox').textContent = String(ws.inbox.notes.length);
  }
  const badgeEdges = $('#badge-edges');
  if (badgeEdges) badgeEdges.textContent = `${totals.totalEdges || 127} 边`;

  const badgeFsrs = $('#badge-fsrs');
  if (badgeFsrs) {
    const due = computeFsrsDueCount();
    badgeFsrs.textContent = due > 0 ? `${due} 待复习` : '已清空';
  }
  const badgeDrills = $('#badge-drills');
  if (badgeDrills) {
    const ds = state.drillStats || {};
    badgeDrills.textContent = ds.total > 0 ? `🔥${ds.streak || 0} · ${Math.round(((ds.correct || 0) / ds.total) * 100)}%` : '18 题型';
  }

  const homeBtn = $('#nav-home');
  if (homeBtn) homeBtn.classList.toggle('is-active', state.view === 'home');
  const globalDagBtn = $('#nav-global-dag');
  if (globalDagBtn) globalDagBtn.classList.toggle('is-active', state.view === 'global-dag');

  $$('#utility-nav .nav-item').forEach((btn) => {
    btn.classList.toggle('is-active', btn.dataset.view === state.view);
  });

  const stageNav = $('#stage-nav');
  stageNav.innerHTML = ws.stages
    .map((st) => {
      const stPct = st.summary.totalNodes
        ? Math.round((st.summary.counts.mastered / st.summary.totalNodes) * 100)
        : 0;
      const isActive = (state.view === 'stage' || state.view === 'node') && state.stageId === st.id;
      const f = st.fusion || { resourceCount: 0, paperCount: 0 };
      const fusionHint = f.paperCount ? `${f.resourceCount} 源 · ${f.paperCount} 论文` : `${f.resourceCount} 源`;
      return `
        <button type="button" class="stage-nav-item ${isActive ? 'is-active' : ''}" data-open-stage="${st.id}">
          <div class="stage-nav-item__top">
            <span class="stage-nav-item__code">${escapeHtml(st.shortLabel)}</span>
            <span class="stage-nav-item__code">${
              IS_PUBLIC_READER
                ? `${st.summary.totalNodes} 节点 · ${fusionHint}`
                : `${st.summary.counts.mastered}/${st.summary.totalNodes} · ${fusionHint}`
            }</span>
          </div>
          <div class="stage-nav-item__title">${escapeHtml(st.title)}</div>
          ${IS_PUBLIC_READER ? '' : `<div class="stage-mini-bar"><div class="stage-mini-bar__fill" style="width:${stPct}%"></div></div>`}
        </button>
      `;
    })
    .join('');

  $$('[data-open-stage]', stageNav).forEach((btn) => {
    btn.addEventListener('click', () => {
      if (!confirmLeaveDirty()) return;
      navigateToStage(btn.dataset.openStage);
    });
  });
}

function confirmLeaveDirty() {
  if (!state.dirty) return true;
  return window.confirm('当前编辑器有未保存修改，确定离开吗？');
}

function getCurrentStage() {
  return state.workspace?.stages.find((s) => s.id === state.stageId) || state.workspace?.stages[0];
}

function getCurrentNode() {
  const stage = getCurrentStage();
  return stage?.nodes.find((n) => n.id === state.nodeId) || null;
}

/* Navigation helpers */
function pushHash(hash) {
  if (window.location.hash !== hash) {
    history.replaceState(null, '', hash);
  }
}

async function navigateToStage(stageId) {
  hideReadingProgress();
  state.view = 'stage';
  state.stageId = stageId;
  state.nodeId = null;
  state.activeFilePath = null;
  state.activeFile = null;
  state.dirty = false;
  pushHash(`#stage=${encodeURIComponent(stageId)}`);
  renderSidebar();
  renderStageView();
}

function getFusionResourcesByIds(ids = []) {
  const all = state.workspace?.fusion?.resources || [];
  const byId = new Map(all.map((r) => [r.id, r]));
  return ids.map((id) => byId.get(id)).filter(Boolean);
}

function getFusionPapersByIndices(indices = []) {
  const all = state.workspace?.fusion?.papers || [];
  const byIdx = new Map(all.map((p) => [p.paperIndex, p]));
  return indices.map((idx) => byIdx.get(idx)).filter(Boolean);
}

async function togglePaperCheckboxByIndex(paperIndex, checked) {
  if (IS_STATIC) {
    const overrides = readStaticOverrides();
    if (!overrides.checkboxes['papers/README.md']) {
      overrides.checkboxes['papers/README.md'] = {};
      for (const p of state.baseWorkspace?.fusion?.papers || []) {
        overrides.checkboxes['papers/README.md'][String(p.paperIndex)] = Boolean(p.checked);
      }
    }
    overrides.checkboxes['papers/README.md'][String(paperIndex)] = Boolean(checked);
    writeStaticOverrides(overrides);
    state.workspace = applyStaticOverridesToWorkspace(state.baseWorkspace);
    renderSidebar();
    toast(checked ? '已勾选论文（暂存本机浏览器）' : '已取消论文勾选');
    return true;
  }
  const res = await api('/api/file/checkbox', {
    method: 'POST',
    body: JSON.stringify({ path: 'papers/README.md', index: paperIndex, checked: Boolean(checked), kind: 'paper' }),
  });
  state.workspace = res.workspace;
  if (state.activeFilePath === 'papers/README.md') {
    state.activeFile = res.file;
    state.draftContent = res.file.content;
  }
  renderSidebar();
  toast(checked ? '已勾选完成阅读，并同步 papers/README.md' : '已取消勾选');
  return true;
}

async function navigateToNode(stageId, nodeId, filePath = null, mode = 'read', { scrollTo = null } = {}) {
  state.view = 'node';
  state.stageId = stageId;
  state.nodeId = nodeId;
  state.editorMode = mode;
  state.dirty = false;
  state.pendingScrollAnchor = scrollTo || null;
  const stage = getCurrentStage();
  const node = stage?.nodes.find((n) => n.id === nodeId);
  if (!node) return navigateToStage(stageId);

  const targetFile = filePath || node.indexPath;
  state.activeFilePath = targetFile;
  pushHash(`#node=${encodeURIComponent(stageId)}/${encodeURIComponent(nodeId)}`);
  renderSidebar();
  await loadAndRenderNodeFile(targetFile);
}

async function navigateToUtility(view, filePath = null, mode = 'read') {
  // Normalize legacy view aliases into unified views
  let normalizedView = view;
  if (view === 'progress' || view === 'roadmap' || view === 'publish') {
    normalizedView = 'overview';
    state.overviewTab = view;
  } else if (view === 'papers') {
    normalizedView = 'library';
    state.libraryTab = filePath || 'matrix';
  } else if (view === 'github') {
    normalizedView = 'library';
    state.libraryTab = 'matrix';
  }

  state.view = normalizedView;
  state.editorMode = mode;
  state.dirty = false;
  pushHash(`#view=${encodeURIComponent(normalizedView)}`);
  renderSidebar();

  if (normalizedView === 'home') {
    hideReadingProgress();
    renderHomeView();
  } else if (normalizedView === 'global-dag') {
    hideReadingProgress();
    renderGlobalDagView();
  } else if (normalizedView === 'fsrs') {
    hideReadingProgress();
    renderFsrsPageView();
  } else if (normalizedView === 'drills') {
    hideReadingProgress();
    renderDrillsPageView();
  } else if (normalizedView === 'overview') {
    hideReadingProgress();
    await renderOverviewView(state.overviewTab);
  } else if (normalizedView === 'library') {
    hideReadingProgress();
    await renderLibraryView(filePath || state.libraryTab || 'matrix');
  } else if (normalizedView === 'inbox') {
    hideReadingProgress();
    const first = filePath || state.workspace.inbox.notes[0]?.path || 'inbox/README.md';
    await renderInboxView(first);
  }
}

function getSequentialCourseNodes() {
  const list = [];
  for (const st of state.workspace?.stages || []) {
    const sorted = [...(st.nodes || [])].sort(
      (a, b) => (a.stageOrder || 0) - (b.stageOrder || 0) || (a.order || 0) - (b.order || 0)
    );
    for (const n of sorted) list.push({ stage: st, node: n });
  }
  return list;
}

let _readingProgressCleanup = null;
function hideReadingProgress() {
  if (_readingProgressCleanup) {
    _readingProgressCleanup();
    _readingProgressCleanup = null;
  }
  const track = $('#reading-progress-track');
  const fill = $('#reading-progress-fill');
  if (track) track.hidden = true;
  if (fill) fill.style.width = '0%';
}

function mountReadingProgressAndToc(proseEl, tocAsideEl) {
  hideReadingProgress();
  const wsEl = $('#workspace');
  const track = $('#reading-progress-track');
  const fill = $('#reading-progress-fill');
  if (!wsEl || !proseEl) return;

  if (track && fill) {
    track.hidden = false;
    fill.style.width = '0%';
  }

  // Build H2 + H3 Sticky ToC
  const headings = [...proseEl.querySelectorAll('h2[id], h3[id]')];
  let tocLinks = [];
  if (tocAsideEl && headings.length >= 2) {
    tocAsideEl.innerHTML = `
      <div class="doc-toc__head">
        <span>本节深度大纲</span>
        <span class="doc-toc__pct" id="doc-toc-pct">0%</span>
      </div>
      <nav class="doc-toc__list" aria-label="文章目录">
        ${headings
          .map((h) => {
            const isH3 = h.tagName === 'H3';
            const label = (h.textContent || '').trim();
            return `<button type="button" class="doc-toc__item ${isH3 ? 'doc-toc__item--sub' : ''}" data-toc-target="${escapeHtml(h.id)}">${escapeHtml(label)}</button>`;
          })
          .join('')}
      </nav>
    `;
    tocLinks = [...tocAsideEl.querySelectorAll('[data-toc-target]')];
    tocLinks.forEach((btn) => {
      btn.addEventListener('click', () => {
        const target = document.getElementById(btn.dataset.tocTarget);
        if (!target) return;
        const sec = target.closest('section.lecture-sec');
        if (sec && sec.classList.contains('is-tier-folded')) {
          sec.classList.remove('is-tier-folded');
          renderMermaidDiagrams(sec);
        }
        target.scrollIntoView({ behavior: 'smooth', block: 'start' });
      });
    });
  }

  let rafPending = false;
  const onScroll = () => {
    if (rafPending) return;
    rafPending = true;
    requestAnimationFrame(() => {
      rafPending = false;
      const maxScroll = Math.max(1, wsEl.scrollHeight - wsEl.clientHeight);
      const pct = Math.max(0, Math.min(100, Math.round((wsEl.scrollTop / maxScroll) * 100)));
      if (fill) fill.style.width = `${pct}%`;
      const pctEl = $('#doc-toc-pct');
      if (pctEl) pctEl.textContent = `${pct}%`;

      if (tocLinks.length) {
        const wsTop = wsEl.getBoundingClientRect().top;
        let activeId = headings[0]?.id || '';
        for (const h of headings) {
          if (h.closest('.is-tier-folded')) continue;
          const top = h.getBoundingClientRect().top - wsTop;
          if (top <= 130) activeId = h.id;
          else break;
        }
        tocLinks.forEach((btn) => {
          const isActive = btn.dataset.tocTarget === activeId;
          btn.classList.toggle('is-active', isActive);
        });
      }
    });
  };

  wsEl.addEventListener('scroll', onScroll, { passive: true });
  onScroll();
  _readingProgressCleanup = () => {
    wsEl.removeEventListener('scroll', onScroll);
  };
}

function renderHomeView() {
  const ws = state.workspace;
  if (!ws) return;
  const totals = ws.totals || {};
  const pubDone = IS_PUBLIC_READER
    ? Object.values(readStaticOverrides().publicCompleted || {}).filter(Boolean).length
    : totals.mastered || 0;
  const totalWordsLabel = totals.totalChars ? `${Math.round(totals.totalChars / 10000)} 万+ 字` : '200 万+ 字';
  const uniqueSimCount = totals.uniqueWidgets || 26;
  const repoCount = state.repoAbsorptions?.length || 46;
  const glossaryCount = state.glossary?.length || 225;
  const paperCount = ws.papers?.checklist?.total || 55;

  const flagshipChapters = [
    { stageId: '04-ai-infra-advanced', id: 'flash-attention', tag: 'AI Infra 皇冠', badge: 'Online Softmax + FA1/2/3 + FlashInfer + NSA' },
    { stageId: '04-ai-infra-advanced', id: 'blackwell-cute-fp4', tag: '2026 前沿内核', badge: 'Blackwell TMEM + CuTe Swizzle + NVFP4 + Liger CE' },
    { stageId: '04-ai-infra-advanced', id: 'moe-cp-scaling', tag: '万卡架构剖析', badge: 'DeepSeek-V3 MLA + DualPipe + DeepEP + Ring CP' },
    { stageId: '03-ai-infra-basics', id: 'paged-attention', tag: '推理引擎基石', badge: 'vLLM BlockTable + CoW + Radix Prefix Cache' },
    { stageId: '01-agent-infra-basics', id: 'agent-loop-fsm', tag: 'Agent 内核', badge: '显式 FSM + 死循环熔断 + 结构化取消传播' },
    { stageId: '02-agent-infra-advanced', id: 'agent-security-redteam', tag: '纵深安全攻防', badge: 'CaMeL 污点能力隔离 + MCP Schema Pinning + 红队 CI' },
    { stageId: '02-agent-infra-advanced', id: 'microvm-warmpool', tag: '多租户沙箱', badge: 'Docker vs gVisor vs Firecracker + 预热暖池' },
    { stageId: '05-capstone-and-internship', id: 'agentic-rl-infra', tag: '双轨终极融合', badge: 'verl 3D-HybridEngine + AReaL 异步 GRPO + 沙箱 Verifier' },
  ];

  const globalMap = getGlobalNodeMap();
  const workspace = $('#workspace');
  workspace.scrollTop = 0;
  workspace.innerHTML = `
    <div class="page-container page-container--home">
      <section class="oss-hero">
        <div class="oss-hero__eyebrow">
          <span class="mini-pill mini-pill--accent">OPEN-SOURCE DEFINITIVE GUIDE · MIT</span>
          <span class="mini-pill">0→100 全栈双轨 · 零黑盒 · 不限篇幅专著级深度</span>
        </div>
        <h1 class="oss-hero__title">AI Infra × Agent Infra 开源权威工程教科书</h1>
        <p class="oss-hero__lead">
          告别零散碎片博客与“调包侠”教程。从二进制浮点、手写 micrograd 与现代 Transformer 起步，直通
          <strong>CUDA/Triton、FlashAttention-3、Blackwell CuTe &amp; NVFP4、DeepSeek MLA/DualPipe、vLLM/SGLang、MCP/A2A、CaMeL 安全攻防、Firecracker 沙箱与 Agentic RL</strong>——全部
          <strong>66 篇专著级深度章节</strong>配备手算逐帧推演、3 例真实生产事故排障手册、架构选型决策树、标杆源码逐行解剖、交互式仿真器与可运行 Red→Green TDD Kata。
        </p>
        <div class="oss-hero__actions">
          <button type="button" class="btn btn--primary" id="home-open-global-dag">◈ 探索 0→100 全局双轨地图</button>
          <button type="button" class="btn btn--emerald" id="home-open-placement">🧭 3 分钟测我的起跑线</button>
          <button type="button" class="btn" id="home-open-drills">⚡ 18 类大厂定量速算闯关</button>
          <a class="btn btn--ghost" href="https://github.com/kanzaler123/ai-infra-study" target="_blank" rel="noopener noreferrer">★ GitHub 开源仓库 ↗</a>
        </div>

        <div class="oss-metrics-grid">
          <div class="oss-metric"><strong>8 阶段 · ${totals.nodes || 66} 章</strong><span>${totalWordsLabel} · 专著级深读</span></div>
          <div class="oss-metric"><strong>${uniqueSimCount} 套仿真器</strong><span>覆盖 ${totals.widgets || 41} 个核心节点 · 零依赖</span></div>
          <div class="oss-metric"><strong>66 / 66 Kata</strong><span>Red→Green 单测 + 故障注入 + WASM</span></div>
          <div class="oss-metric"><strong>${repoCount}+ 顶级源码</strong><span>Code Tour + 取舍卡 + 复刻路径</span></div>
          <div class="oss-metric"><strong>${paperCount} 篇顶会论文</strong><span>经典奠基 + 2025–2026 前沿</span></div>
          <div class="oss-metric"><strong>${glossaryCount}+ 术语词典</strong><span>全站悬浮白话释义 + 18 类速算</span></div>
        </div>
      </section>

      <section class="home-section">
        <div class="home-section__head">
          <div>
            <h2>四类学习人群 · 一键精准起跑（66 章全开放无锁直读）</h2>
            <p>无论你是纯零基础转行，还是已有算法/后端经验准备冲击顶级 AI/Agent Infra 岗位，都可以按最优路径切入。</p>
          </div>
          ${pubDone > 0 ? `<span class="mini-pill mini-pill--ok">本机已学 ${pubDone} / ${totals.nodes || 66} 章</span>` : ''}
        </div>
        <div class="persona-grid">
          <button type="button" class="persona-card" data-home-jump="00a-zero-foundations/shell-git-uv">
            <span class="persona-card__tag">0→100 全栈起跑</span>
            <h3>🌱 纯零基础 / 非科班转行</h3>
            <p>从终端、Git、Python 工程、IEEE-754 浮点显存账起步，经由手写 micrograd、BPE 与完整现代 Transformer 彻底祛魅黑盒。</p>
            <span class="persona-card__cta">从阶段 0A 起跑 →</span>
          </button>
          <button type="button" class="persona-card" data-home-jump="03-ai-infra-basics/gpu-architecture">
            <span class="persona-card__tag">AI Infra 主轨</span>
            <h3>🧠 算法 / 模型方向转 AI Infra</h3>
            <p>直击 GPU 微架构、Roofline、KV Cache、PagedAttention、Triton/CUDA GEMM、FlashAttention、ZeRO/3D/MoE 与 Blackwell NVFP4。</p>
            <span class="persona-card__cta">直入阶段 3 硬件与算子 →</span>
          </button>
          <button type="button" class="persona-card" data-home-jump="01-agent-infra-basics/agent-loop-fsm">
            <span class="persona-card__tag">Agent Infra 主轨</span>
            <h3>⚙️ 后端 / 全栈转 Agent Infra</h3>
            <p>从显式 FSM、CodeAct、MCP/A2A、上下文编译与混合记忆，一路打穿 Durable WAL、Firecracker 暖池沙箱、OTel 回放与 CaMeL 纵深安全。</p>
            <span class="persona-card__cta">直入阶段 1 Agent 运行时 →</span>
          </button>
          <button type="button" class="persona-card" data-home-jump="05-capstone-and-internship/agentic-prefix-kv">
            <span class="persona-card__tag">高阶融合 / 面试</span>
            <h3>🎯 资深进阶 / 顶厂面试冲刺</h3>
            <p>攻克 Agent × Inference 终极交叉（Prefix KV TTL、XGrammar 受限解码、Agentic GRPO RL）+ 18 类定量速算 + Staff 级连环追问。</p>
            <span class="persona-card__cta">直入阶段 5 跨轨融合 →</span>
          </button>
        </div>
      </section>

      <section class="home-section">
        <div class="home-section__head">
          <div>
            <h2>为什么学 AI / Agent Infra 可以 100% 首选本项目？</h2>
            <p>全部 66 个章节均按统一「7 模块专著级工程标准」打磨，不省篇幅、不跳推导、拒绝浮于表面的概念拼凑。</p>
          </div>
        </div>
        <div class="pillar-grid">
          <div class="pillar-card"><strong>01 · 真·四层认知无痛跃迁</strong><p>默认全展开专著精读，同时支持一键切换 L0 5分钟白话直觉 / L1 原理 / L2 工程 / L3 源码论文，零基础与资深工程师各取所需。</p></div>
          <div class="pillar-card"><strong>02 · 全过程手算逐帧推演</strong><p>拒绝只甩公式：每章均用真实数字、字节偏移、协议帧或张量切片手把手把核心算法算通，把数学刻进工程肌肉记忆。</p></div>
          <div class="pillar-card"><strong>03 · 生产事故与排障手册</strong><p>每章附带 3 例真实线上事故复盘（报错日志/Profiler 特征 → 根因链 → nsys/ncu/py-spy/strace 诊断命令 → 生产防回归护栏）。</p></div>
          <div class="pillar-card"><strong>04 · 标杆源码逐行解剖</strong><p>深度拆解 vLLM、SGLang、FlashAttention、FlashInfer、Megatron-LM、verl、OpenHands、Firecracker 等 46+ 仓库核心数据结构与主循环。</p></div>
          <div class="pillar-card"><strong>05 · 浏览器即跑仿真 &amp; Kata</strong><p>26 套零依赖交互式模拟器 + 66 套 Red→Green TDD Kata（含 bugs.py 真实故障注入）+ 在线 Pyodide WASM 免安装运行。</p></div>
          <div class="pillar-card"><strong>06 · 费曼考官 + FSRS + 速算</strong><p>6–8 道 Staff 级连环追问闭卷自检、FSRS-4.5 科学间隔记忆曲线、Anki 导出与 18 类大厂面试定量速算随机出题。</p></div>
        </div>
      </section>

      <section class="home-section">
        <div class="home-section__head">
          <div>
            <h2>王牌硬核专题直达（先挑一篇感受专著级深度）</h2>
            <p>点击任意卡片立即进入完整精读模式（配备右侧大纲目录、交互仿真器与源码解剖）。</p>
          </div>
        </div>
        <div class="flagship-grid">
          ${flagshipChapters
            .map((fc) => {
              const nd = globalMap.get(fc.id);
              const title = nd?.title || fc.id;
              const estMin = nd?.estTime?.totalMin || 35;
              const chars = nd?.estTime?.totalChars ? `${Math.round(nd.estTime.totalChars / 1000)}K 字` : '';
              return `
                <button type="button" class="flagship-card" data-home-jump="${escapeHtml(fc.stageId)}/${escapeHtml(fc.id)}">
                  <div class="flagship-card__top">
                    <span class="mini-pill mini-pill--accent">${escapeHtml(fc.tag)}</span>
                    <span class="flagship-card__meta">${chars ? `${chars} · ` : ''}~${estMin}m</span>
                  </div>
                  <h3>${escapeHtml(title)}</h3>
                  <p>${escapeHtml(fc.badge)}</p>
                </button>`;
            })
            .join('')}
        </div>
      </section>

      <section class="home-section">
        <div class="home-section__head">
          <div>
            <h2>完整 8 阶段 · 66 节点课程体系一览</h2>
            <p>点击进入对应阶段的 DAG 依赖拓扑与全量章节列表。</p>
          </div>
        </div>
        <div class="home-stages-grid">
          ${ws.stages
            .map((st) => {
              const stChars = st.nodes.reduce((s, n) => s + (n.estTime?.totalChars || 0), 0);
              const simCnt = st.nodes.filter((n) => Boolean(n.widget)).length;
              return `
                <button type="button" class="home-stage-card" data-home-stage="${escapeHtml(st.id)}">
                  <div class="home-stage-card__head">
                    <span class="mini-pill">${escapeHtml(st.shortLabel)}</span>
                    <span class="home-stage-card__stat">${st.summary.totalNodes} 章 · ${simCnt} 仿真${stChars ? ` · ${Math.round(stChars / 10000)}万字` : ''}</span>
                  </div>
                  <h3>${escapeHtml(st.title)}</h3>
                  <p>${escapeHtml(st.subtitle || '')}</p>
                </button>`;
            })
            .join('')}
        </div>
      </section>
    </div>
  `;

  $('#home-open-global-dag', workspace)?.addEventListener('click', () => navigateToUtility('global-dag'));
  $('#home-open-placement', workspace)?.addEventListener('click', () => openPlacementModal());
  $('#home-open-drills', workspace)?.addEventListener('click', () => navigateToUtility('drills'));
  $$('[data-home-jump]', workspace).forEach((btn) => {
    btn.addEventListener('click', () => {
      const [stId, ndId] = btn.dataset.homeJump.split('/');
      navigateToNode(stId, ndId);
    });
  });
  $$('[data-home-stage]', workspace).forEach((btn) => {
    btn.addEventListener('click', () => navigateToStage(btn.dataset.homeStage));
  });
}

let staticSecondaryPromise = null;

function ensureStaticSecondaryLoaded() {
  if (!IS_STATIC) return Promise.resolve();
  if (!staticSecondaryPromise) {
    staticSecondaryPromise = Promise.all([fetchGlossary(), fetchRepoAbsorptions(), fetchFsrsCards()]).then(
      ([glossary, repoAbsorptions, fsrsSeed]) => {
        state.glossary = glossary;
        state.repoAbsorptions = repoAbsorptions;
        state.fsrsCards = fsrsSeed.cards || [];
        renderSidebar();
        if (state.view === 'node') {
          const proseEl = $('#rendered-prose');
          if (proseEl && state.nodeId) hydrateGlossaryTerms(proseEl, state.nodeId);
        } else if (state.view === 'home') {
          renderHomeView();
        }
      }
    );
  }
  return staticSecondaryPromise;
}

function renderFsrsPageView() {
  const workspace = $('#workspace');
  workspace.innerHTML = `<div class="page-container" id="fsrs-root"><div class="loading-state">正在加载 FSRS-4.5 复习引擎…</div></div>`;
  const root = $('#fsrs-root', workspace);
  const today = getTodayIsoDay();
  if (state.fsrsState.lastDay !== today) {
    state.fsrsState.reviewedToday = 0;
    state.fsrsState.lastDay = today;
  }
  Promise.all([loadFsrsMod(), ensureStaticSecondaryLoaded()]).then(([{ renderFsrsReviewView }]) => {
    if (!root.isConnected) return;
    renderFsrsReviewView(root, {
      cards: getActiveFsrsDeck(),
      fsrsState: state.fsrsState,
      onRate: async (cardId, rating, res) => {
        const nowDay = getTodayIsoDay();
        if (state.fsrsState.lastDay !== nowDay) {
          state.fsrsState.reviewedToday = 0;
          state.fsrsState.lastDay = nowDay;
        }
        state.fsrsState.cards[cardId] = {
          id: cardId,
          stability: res.card.stability,
          difficulty: res.card.difficulty,
          reps: res.card.reps,
          lapses: res.card.lapses,
          lastReview: res.card.lastReview,
          dueAt: res.card.dueAt,
          state: res.card.state,
        };
        state.fsrsState.reviewedToday += 1;
        await persistFsrsState();
        renderSidebar();
      },
      onSyncDeck: (scope) => {
        state.fsrsDeckScope = scope === 'learned' ? 'learned' : 'all';
        toast(
          state.fsrsDeckScope === 'learned'
            ? `已切换为已学节点卡组（共 ${getActiveFsrsDeck().length} 张）`
            : `已加载全量 66 节点 FSRS 卡组（共 ${state.fsrsCards.length} 张）`
        );
        renderSidebar();
        renderFsrsPageView();
      },
      onJumpNode: (stageId, nodeId) => {
        if (stageId && nodeId) navigateToNode(stageId, nodeId);
      },
    });
  });
}

function renderDrillsPageView() {
  const workspace = $('#workspace');
  workspace.innerHTML = `<div class="page-container" id="drills-root"><div class="loading-state">正在加载定量速算闯关…</div></div>`;
  const root = $('#drills-root', workspace);
  loadDrillsMod().then(({ renderDrillsView }) => {
    if (!root.isConnected) return;
    renderDrillsView(root, {
      stats: state.drillStats,
      onRecordResult: async ({ stats }) => {
        await persistDrillStats(stats);
        renderSidebar();
      },
      onJumpNode: (stageId, nodeId) => {
        if (stageId && nodeId) navigateToNode(stageId, nodeId);
      },
    });
  });
}

let _globalNodeMapWs = null;
let _globalNodeMapCache = new Map();

function getGlobalNodeMap() {
  if (_globalNodeMapWs === state.workspace) return _globalNodeMapCache;
  const map = new Map();
  for (const st of state.workspace?.stages || []) {
    for (const n of st.nodes) {
      map.set(n.id, { ...n, stageShortLabel: st.shortLabel, stageTitle: st.title, track: st.track });
    }
  }
  _globalNodeMapWs = state.workspace;
  _globalNodeMapCache = map;
  return map;
}

/* View G: Global Dual-Track Cross-Stage DAG View (Real SVG Directed Graph) */
function renderGlobalDagView() {
  const ws = state.workspace;
  if (!ws) return;
  const globalMap = getGlobalNodeMap();
  const f = state.globalTrackFilter;
  const crossMode = state.globalCrossMode || 'subtle';

  const matchesGlobalFilter = (n) => {
    if (f === 'all') return true;
    if (f === 'zero') return n.track === 'zero' || n.track === 'foundation';
    if (f === 'agent') return n.track === 'zero' || n.track === 'foundation' || n.track === 'agent' || n.track === 'convergence';
    if (f === 'ai') return n.track === 'zero' || n.track === 'foundation' || n.track === 'ai' || n.track === 'convergence';
    if (f === 'active') return n.computedStatus === 'learning' || n.computedStatus === 'unlocked';
    if (f === 'widget') return Boolean(n.widget);
    return true;
  };

  const stageById = new Map(ws.stages.map((s) => [s.id, s]));

  const renderLayeredStage = (stageId, { alignRow3Right = false } = {}) => {
    const st = stageById.get(stageId);
    if (!st) return '';
    const nodesById = new Map(st.nodes.map((n) => [n.id, n]));
    const visibleStageNodes = st.nodes.filter(matchesGlobalFilter);
    if (visibleStageNodes.length === 0) return '';

    return `
      <div class="gdag-stage-group" data-gdag-stage="${st.id}">
        <div class="gdag-stage-group__head">
          <div class="gdag-stage-group__title">
            <span class="gdag-stage-code">${escapeHtml(st.shortLabel)}</span>
            <strong>${escapeHtml(st.title)}</strong>
          </div>
          <button type="button" class="gdag-stage-link" data-jump-stage="${st.id}">阶段详图 →</button>
        </div>
        <div class="gdag-rows">
          ${st.rows
            .map((row) => {
              const rowNodes = row.nodeIds.map((id) => nodesById.get(id)).filter((n) => n && matchesGlobalFilter(n));
              if (!rowNodes.length) return '';
              const extraRowCls = alignRow3Right && row.stageOrder === 3 && rowNodes.length === 1 ? 'gdag-row--align-right' : '';
              return `
                <div class="gdag-row ${extraRowCls}">
                  ${rowNodes
                    .map(
                      (n) => `
                    <div
                      role="button"
                      tabindex="0"
                      class="gdag-node"
                      data-gdag-node="${n.id}"
                      data-stage-id="${st.id}"
                      data-status="${IS_PUBLIC_READER ? 'public' : n.computedStatus}"
                      data-track="${escapeHtml(st.track || 'foundation')}"
                      title="${escapeHtml(n.title)} (${escapeHtml(n.titleEn)})${n.widget ? ' · ⚡ 内置交互式模拟器' : ''}${IS_PUBLIC_READER ? '' : ` · ${STATUS_TEXT[n.computedStatus]}`}"
                    >
                      <span class="gdag-node__top">
                        <span class="gdag-node__idx">${escapeHtml(n.indexLabel)}</span>
                        <span class="gdag-node__icons">
                          ${n.widget ? '<span class="gdag-icon-bolt" title="内置交互式模拟器">⚡</span>' : ''}
                          ${IS_PUBLIC_READER ? '' : `<i class="status-dot status-dot--${n.computedStatus}"></i>`}
                        </span>
                      </span>
                      <span class="gdag-node__title">${escapeHtml(n.title)}</span>
                    </div>`
                    )
                    .join('')}
                </div>`;
            })
            .join('')}
        </div>
      </div>`;
  };

  const showAgentCol = f !== 'ai' && f !== 'zero';
  const showAiCol = f !== 'agent' && f !== 'zero';
  const singleCol = showAgentCol !== showAiCol;

  const workspace = $('#workspace');
  workspace.innerHTML = `
    <div class="page-container page-container--wide">
      <header class="stage-head">
        <div>
          <div class="stage-kicker">GLOBAL 0→100 DUAL-TRACK DAG · ${ws.stages.length} 阶段 · ${ws.totals.nodes} 节点 · ${ws.totals.totalEdges || 0} 条边（含 ${ws.totals.crossStageEdges || 0} 条跨阶段边）</div>
          <h1 class="stage-title">全局 0→100 双轨学习拓扑</h1>
          <p class="stage-sub">零基础从 0A/0B 起跑手写大模型，经 0C 系统底座分流 Agent Infra 与 AI Infra 双轨并行推进，最终在融合层通关。</p>
        </div>
        <div class="stage-actions">
          <button type="button" class="btn btn--primary btn--sm" id="gdag-open-placement">🧭 3 分钟测我的起跑线</button>
          <div class="segmented" id="gdag-filter-group">
            <button type="button" data-gfilter="all" class="${f === 'all' ? 'is-active' : ''}">全量 0→100</button>
            <button type="button" data-gfilter="zero" class="${f === 'zero' ? 'is-active' : ''}">0→40 启蒙</button>
            <button type="button" data-gfilter="agent" class="${f === 'agent' ? 'is-active' : ''}">Agent 轨</button>
            <button type="button" data-gfilter="ai" class="${f === 'ai' ? 'is-active' : ''}">AI Infra 轨</button>
            ${IS_PUBLIC_READER ? '' : `<button type="button" data-gfilter="active" class="${f === 'active' ? 'is-active' : ''}">当前可学</button>`}
            <button type="button" data-gfilter="widget" class="${f === 'widget' ? 'is-active' : ''}">⚡ 交互 (${ws.totals.widgets || 7})</button>
          </div>
          <div class="segmented" id="gdag-cross-group" title="控制非悬停时跨阶段连线的显示方式">
            <button type="button" data-gcross="subtle" class="${crossMode === 'subtle' ? 'is-active' : ''}">跨边淡显</button>
            <button type="button" data-gcross="show" class="${crossMode === 'show' ? 'is-active' : ''}">跨边全显</button>
            <button type="button" data-gcross="hover" class="${crossMode === 'hover' ? 'is-active' : ''}">仅悬停</button>
          </div>
        </div>
      </header>

      <section class="dag-canvas-card gdag-canvas-card" id="gdag-root">
        <div class="gdag-stage" data-gdag-stage>
          <svg class="dag-svg gdag-svg" data-gdag-svg aria-hidden="true">
            <defs>
              <marker id="g-arrow-intra" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6" markerHeight="6" markerUnits="userSpaceOnUse" orient="auto">
                <path d="M 0.8 1.2 L 7.2 4 L 0.8 6.8 L 2.2 4 Z" fill="var(--edge-primary)" />
              </marker>
              <marker id="g-arrow-cross" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="5.5" markerHeight="5.5" markerUnits="userSpaceOnUse" orient="auto">
                <path d="M 0.8 1.3 L 7.0 4 L 0.8 6.7 L 2.1 4 Z" fill="var(--accent)" />
              </marker>
              <marker id="g-arrow-up" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" markerUnits="userSpaceOnUse" orient="auto">
                <path d="M 0.8 1.2 L 7.2 4 L 0.8 6.8 L 2.2 4 Z" fill="var(--edge-upstream)" />
              </marker>
              <marker id="g-arrow-down" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" markerUnits="userSpaceOnUse" orient="auto">
                <path d="M 0.8 1.2 L 7.2 4 L 0.8 6.8 L 2.2 4 Z" fill="var(--mastered)" />
              </marker>
            </defs>
            <g data-gdag-layer="cross"></g>
            <g data-gdag-layer="intra"></g>
            <g data-gdag-layer="down"></g>
            <g data-gdag-layer="up"></g>
          </svg>

          <div class="gdag-layout">
            <div class="gdag-band-zone gdag-band-zone--ladder">
              ${renderLayeredStage('00a-zero-foundations')}
              ${renderLayeredStage('00b-llm-from-scratch')}
              ${renderLayeredStage('00-foundations', { alignRow3Right: true })}
            </div>

            ${
              showAgentCol || showAiCol
                ? `<div class="gdag-tracks-zone ${singleCol ? 'gdag-tracks-zone--single' : ''}">
                    ${
                      showAgentCol
                        ? `<div class="gdag-track-col gdag-track-col--agent">
                            <div class="gdag-track-tag">TRACK A · AGENT INFRA</div>
                            ${renderLayeredStage('01-agent-infra-basics')}
                            ${renderLayeredStage('02-agent-infra-advanced')}
                          </div>`
                        : ''
                    }
                    ${
                      showAiCol
                        ? `<div class="gdag-track-col gdag-track-col--ai">
                            <div class="gdag-track-tag gdag-track-tag--ai">TRACK B · AI INFRA</div>
                            ${renderLayeredStage('03-ai-infra-basics')}
                            ${renderLayeredStage('04-ai-infra-advanced')}
                          </div>`
                        : ''
                    }
                  </div>`
                : ''
            }

            <div class="gdag-band-zone">
              ${renderLayeredStage('05-capstone-and-internship')}
            </div>
          </div>
        </div>

        <footer class="dag-legend gdag-legend">
          <div class="dag-legend__items">
            ${
              IS_PUBLIC_READER
                ? ''
                : ['mastered', 'learning', 'unlocked', 'locked']
                    .map(
                      (st) =>
                        `<span class="dag-legend__item"><i class="status-dot status-dot--${st}"></i>${STATUS_TEXT[st]}</span>`
                    )
                    .join('')
            }
            <span class="gdag-legend-line"><i class="line-sample line-sample--solid"></i>阶段内</span>
            <span class="gdag-legend-line"><i class="line-sample line-sample--dash"></i>跨阶段</span>
          </div>
          <span class="gdag-legend-readout" id="gdag-hover-readout">悬停任意节点高亮全链路跨阶段依赖 · 点击进入学习台</span>
        </footer>
      </section>
    </div>
  `;

  $('#gdag-open-placement', workspace)?.addEventListener('click', () => openPlacementModal());

  $$('#gdag-filter-group button', workspace).forEach((btn) => {
    btn.addEventListener('click', () => {
      state.globalTrackFilter = btn.dataset.gfilter;
      renderGlobalDagView();
    });
  });

  const dagController = mountGlobalDagWiring($('#gdag-root', workspace), ws.globalDag?.edges || [], globalMap, crossMode);

  $$('#gdag-cross-group button', workspace).forEach((btn) => {
    btn.addEventListener('click', () => {
      state.globalCrossMode = btn.dataset.gcross;
      $$('#gdag-cross-group button', workspace).forEach((b) => {
        b.classList.toggle('is-active', b === btn);
      });
      if (dagController) dagController.setCrossMode(state.globalCrossMode);
    });
  });

  $$('[data-jump-stage]', workspace).forEach((btn) => {
    btn.addEventListener('click', () => navigateToStage(btn.dataset.jumpStage));
  });
}

let activeGlobalDagRO = null;

function mountGlobalDagWiring(rootEl, edges, globalMap, initialCrossMode) {
  if (activeGlobalDagRO) {
    activeGlobalDagRO.disconnect();
    activeGlobalDagRO = null;
  }

  const stageEl = $('[data-gdag-stage]', rootEl);
  const svgEl = $('[data-gdag-svg]', rootEl);
  const layerCross = $('[data-gdag-layer="cross"]', rootEl);
  const layerIntra = $('[data-gdag-layer="intra"]', rootEl);
  const layerDown = $('[data-gdag-layer="down"]', rootEl);
  const layerUp = $('[data-gdag-layer="up"]', rootEl);
  const readoutEl = $('#gdag-hover-readout', rootEl);
  const nodeEls = $$('[data-gdag-node]', rootEl);
  if (!stageEl || !svgEl || !layerCross || !layerIntra || !layerDown || !layerUp) return null;

  let crossMode = initialCrossMode;
  const visibleIds = new Set(nodeEls.map((el) => el.dataset.gdagNode));
  const activeEdges = edges.filter((e) => visibleIds.has(e.from) && visibleIds.has(e.to));

  // Precompute ancestor & dependent sets + readout strings once per mount (O(1) on every hover!)
  const ancestorsByNode = new Map();
  const dependentsByNode = new Map();
  const readoutByNode = new Map();
  for (const id of visibleIds) {
    const cur = globalMap.get(id);
    if (!cur) continue;
    const anc = new Set();
    const stack = [...(cur.allPrereqs || [])];
    while (stack.length) {
      const pid = stack.pop();
      if (!anc.has(pid) && globalMap.has(pid)) {
        anc.add(pid);
        for (const gp of globalMap.get(pid).allPrereqs || []) stack.push(gp);
      }
    }
    ancestorsByNode.set(id, anc);
    dependentsByNode.set(id, new Set(cur.allDependents || []));
    const pre = (cur.allPrereqs || []).map((p) => globalMap.get(p)?.title || p).join(' + ');
    const dep = (cur.allDependents || []).map((d) => globalMap.get(d)?.title || d).join(' / ');
    readoutByNode.set(id, `${cur.title}  ←  ${pre || '起点'}  |  解锁 →  ${dep || '收官'}`);
  }

  const svgNs = 'http://www.w3.org/2000/svg';
  const crossFrag = document.createDocumentFragment();
  const intraFrag = document.createDocumentFragment();
  const edgeMeta = activeEdges.map((e) => {
    const p = document.createElementNS(svgNs, 'path');
    p.setAttribute('fill', 'none');
    p.setAttribute('stroke-linecap', 'round');
    p.setAttribute('stroke-linejoin', 'round');
    p.classList.add('gdag-edge', e.crossStage ? 'gdag-edge--cross' : 'gdag-edge--intra');
    const homeLayer = e.crossStage ? layerCross : layerIntra;
    (e.crossStage ? crossFrag : intraFrag).appendChild(p);
    return { edge: e, el: p, homeLayer, curLayer: homeLayer, curTier: '', curMarker: '', curD: '' };
  });
  layerCross.appendChild(crossFrag);
  layerIntra.appendChild(intraFrag);

  const nodeState = nodeEls.map((el) => ({ el, id: el.dataset.gdagNode, curTier: '' }));
  const promoted = new Set();
  let hoveredId = null;
  let spotlightRaf = 0;

  function applySpotlightNow() {
    spotlightRaf = 0;
    const ancestors = hoveredId ? ancestorsByNode.get(hoveredId) : null;
    const directDeps = hoveredId ? dependentsByNode.get(hoveredId) : null;

    if (readoutEl) {
      readoutEl.textContent = hoveredId
        ? readoutByNode.get(hoveredId) || ''
        : '悬停任意节点高亮全链路跨阶段依赖 · 点击进入学习台';
    }

    for (let i = 0; i < nodeState.length; i += 1) {
      const ns = nodeState[i];
      let nextTier = '';
      if (hoveredId) {
        if (ns.id === hoveredId) nextTier = 'self';
        else if (ancestors?.has(ns.id)) nextTier = 'ancestor';
        else if (directDeps?.has(ns.id)) nextTier = 'dependent';
        else nextTier = 'muted';
      }
      if (ns.curTier !== nextTier) {
        ns.curTier = nextTier;
        if (nextTier) ns.el.dataset.gtier = nextTier;
        else ns.el.removeAttribute('data-gtier');
      }
    }

    // Restore previously promoted edges back to their home layer only if no longer promoted
    for (const em of promoted) {
      em.el.parentNode !== em.homeLayer && em.homeLayer.appendChild(em.el);
      em.curLayer = em.homeLayer;
    }
    promoted.clear();

    for (let i = 0; i < edgeMeta.length; i += 1) {
      const em = edgeMeta[i];
      const e = em.edge;
      let tier = 'intraRest';
      let marker = 'url(#g-arrow-intra)';
      let targetLayer = em.homeLayer;

      if (hoveredId) {
        const isUp = e.to === hoveredId || (ancestors?.has(e.to) && ancestors?.has(e.from));
        const isDown = e.from === hoveredId;
        if (isUp) {
          tier = 'up';
          marker = 'url(#g-arrow-up)';
          targetLayer = layerUp;
        } else if (isDown) {
          tier = 'down';
          marker = 'url(#g-arrow-down)';
          targetLayer = layerDown;
        } else {
          tier = 'muted';
          marker = '';
        }
      } else if (e.crossStage) {
        if (crossMode === 'hover') {
          tier = 'hidden';
          marker = '';
        } else if (crossMode === 'show') {
          tier = 'crossShow';
          marker = 'url(#g-arrow-cross)';
        } else {
          tier = 'crossRest';
          marker = 'url(#g-arrow-cross)';
        }
      }

      if (em.curTier !== tier) {
        em.curTier = tier;
        em.el.dataset.etier = tier;
      }
      if (em.curMarker !== marker) {
        em.curMarker = marker;
        if (marker) em.el.setAttribute('marker-end', marker);
        else em.el.removeAttribute('marker-end');
      }
      if (targetLayer !== em.curLayer) {
        targetLayer.appendChild(em.el);
        em.curLayer = targetLayer;
        if (targetLayer !== em.homeLayer) promoted.add(em);
      }
    }
  }

  function scheduleSpotlight() {
    if (!spotlightRaf) spotlightRaf = requestAnimationFrame(applySpotlightNow);
  }

  let lastW = 0;
  let lastH = 0;

  function measure() {
    if (!stageEl.isConnected) {
      if (activeGlobalDagRO) {
        activeGlobalDagRO.disconnect();
        activeGlobalDagRO = null;
      }
      return;
    }

    // Phase 1: Batch ALL DOM layout reads BEFORE any SVG writes (zero forced synchronous reflow!)
    // Use stageEl's layout box (rect) rather than scrollWidth/scrollHeight so SVG sizing shrinks cleanly on resize/zoom
    const rect = stageEl.getBoundingClientRect();
    const w = Math.ceil(rect.width);
    const h = Math.ceil(rect.height);
    const boxes = new Map();
    for (let i = 0; i < nodeEls.length; i += 1) {
      const el = nodeEls[i];
      const r = el.getBoundingClientRect();
      const left = r.left - rect.left;
      const top = r.top - rect.top;
      boxes.set(el.dataset.gdagNode, {
        left,
        top,
        right: left + r.width,
        bottom: top + r.height,
        width: r.width,
        height: r.height,
        cx: left + r.width / 2,
        cy: top + r.height / 2,
      });
    }

    // Phase 2: Pure JS path geometry computation
    const incoming = new Map();
    const outgoing = new Map();
    for (let i = 0; i < activeEdges.length; i += 1) {
      const e = activeEdges[i];
      const f = boxes.get(e.from);
      const t = boxes.get(e.to);
      if (!f || !t) continue;
      if (Math.abs(f.cy - t.cy) < Math.min(f.height, t.height) * 0.55) continue;
      let inc = incoming.get(e.to);
      if (!inc) { inc = []; incoming.set(e.to, inc); }
      inc.push(e);
      let out = outgoing.get(e.from);
      if (!out) { out = []; outgoing.set(e.from, out); }
      out.push(e);
    }

    const targetX = new Map();
    for (const [tid, list] of incoming.entries()) {
      const t = boxes.get(tid);
      if (list.length === 1) {
        targetX.set(list[0].id, t.cx);
      } else {
        const sorted = [...list].sort((a, b) => (boxes.get(a.from)?.cx ?? 0) - (boxes.get(b.from)?.cx ?? 0));
        const spread = Math.min(20, (t.width * 0.55) / (sorted.length - 1));
        sorted.forEach((e, idx) => targetX.set(e.id, t.cx + (idx - (sorted.length - 1) / 2) * spread));
      }
    }

    const sourceX = new Map();
    for (const [fid, list] of outgoing.entries()) {
      const f = boxes.get(fid);
      if (list.length === 1) {
        sourceX.set(list[0].id, f.cx);
      } else {
        const sorted = [...list].sort((a, b) => (boxes.get(a.to)?.cx ?? 0) - (boxes.get(b.to)?.cx ?? 0));
        const spread = Math.min(18, (f.width * 0.5) / (sorted.length - 1));
        sorted.forEach((e, idx) => sourceX.set(e.id, f.cx + (idx - (sorted.length - 1) / 2) * spread));
      }
    }

    // Phase 3: Batch ALL SVG writes (skip unchanged attributes)
    if (w !== lastW) {
      lastW = w;
      svgEl.setAttribute('width', String(w));
    }
    if (h !== lastH) {
      lastH = h;
      svgEl.setAttribute('height', String(h));
    }

    const GAP = 4;
    for (let i = 0; i < edgeMeta.length; i += 1) {
      const em = edgeMeta[i];
      const e = em.edge;
      const f = boxes.get(e.from);
      const t = boxes.get(e.to);
      if (!f || !t) continue;

      let d;
      const sameRow = Math.abs(f.cy - t.cy) < Math.min(f.height, t.height) * 0.55;
      if (sameRow) {
        const l2r = f.cx <= t.cx;
        const sx = l2r ? f.right + GAP : f.left - GAP;
        const ex = l2r ? t.left - GAP : t.right + GAP;
        const y = (f.cy + t.cy) / 2;
        d = `M ${sx.toFixed(1)} ${y.toFixed(1)} L ${ex.toFixed(1)} ${y.toFixed(1)}`;
      } else if (!e.crossStage) {
        const sx = sourceX.get(e.id) ?? f.cx;
        const sy = f.bottom + GAP;
        const ex = targetX.get(e.id) ?? t.cx;
        const ey = t.top - GAP;
        if (Math.abs(ex - sx) < 3) {
          d = `M ${sx.toFixed(1)} ${sy.toFixed(1)} L ${sx.toFixed(1)} ${ey.toFixed(1)}`;
        } else {
          const midY = sy + (ey - sy) * 0.5;
          d = buildRoundedOrthogonalPath(
            [
              { x: sx, y: sy },
              { x: sx, y: midY },
              { x: ex, y: midY },
              { x: ex, y: ey },
            ],
            6
          );
        }
      } else {
        const sx = sourceX.get(e.id) ?? f.cx;
        const sy = f.bottom + GAP;
        const ex = targetX.get(e.id) ?? t.cx;
        const ey = t.top - GAP;
        const dy = Math.max(36, Math.abs(ey - sy));
        const ctrlOffset = Math.min(160, dy * 0.48);
        d = `M ${sx.toFixed(1)} ${sy.toFixed(1)} C ${sx.toFixed(1)} ${(sy + ctrlOffset).toFixed(1)}, ${ex.toFixed(1)} ${(ey - ctrlOffset).toFixed(1)}, ${ex.toFixed(1)} ${ey.toFixed(1)}`;
      }

      if (em.curD !== d) {
        em.curD = d;
        em.el.setAttribute('d', d);
      }
    }

    applySpotlightNow();
  }

  // Event delegation on stageEl (3 listeners instead of 198 per render)
  let hoverPrefetchTimer = 0;
  stageEl.addEventListener('mouseover', (ev) => {
    const nodeBtn = ev.target.closest?.('[data-gdag-node]');
    if (!nodeBtn) return;
    const id = nodeBtn.dataset.gdagNode;
    if (hoveredId === id) return;
    hoveredId = id;
    scheduleSpotlight();
    clearTimeout(hoverPrefetchTimer);
    hoverPrefetchTimer = setTimeout(() => {
      const targetNode = globalMap.get(id);
      if (targetNode?.indexPath) prefetchFile(targetNode.indexPath);
    }, 35);
  });

  stageEl.addEventListener('mouseout', (ev) => {
    const nodeBtn = ev.target.closest?.('[data-gdag-node]');
    if (!nodeBtn) return;
    const nextBtn = ev.relatedTarget?.closest?.('[data-gdag-node]');
    if (nextBtn === nodeBtn) return;
    clearTimeout(hoverPrefetchTimer);
    if (!nextBtn && hoveredId !== null) {
      hoveredId = null;
      scheduleSpotlight();
    }
  });

  stageEl.addEventListener('click', (ev) => {
    const nodeBtn = ev.target.closest?.('[data-gdag-node]');
    if (!nodeBtn) return;
    navigateToNode(nodeBtn.dataset.stageId, nodeBtn.dataset.gdagNode);
  });

  stageEl.addEventListener('keydown', (ev) => {
    if (ev.key !== 'Enter' && ev.key !== ' ') return;
    const nodeBtn = ev.target.closest?.('[data-gdag-node]');
    if (!nodeBtn) return;
    ev.preventDefault();
    navigateToNode(nodeBtn.dataset.stageId, nodeBtn.dataset.gdagNode);
  });

  let measureRaf = 0;
  const ro = new ResizeObserver(() => {
    if (!measureRaf) {
      measureRaf = requestAnimationFrame(() => {
        measureRaf = 0;
        measure();
      });
    }
  });
  activeGlobalDagRO = ro;
  ro.observe(stageEl);
  requestAnimationFrame(measure);

  return {
    setCrossMode(nextMode) {
      crossMode = nextMode;
      applySpotlightNow();
    },
  };
}

async function openWorkspaceFile(relPath, mode = 'read') {
  const parts = relPath.split('/');
  const stageMatch = state.workspace.stages.find((s) => s.id === parts[0]);
  if (stageMatch && parts.length >= 3) {
    const node = stageMatch.nodes.find((n) => n.dirName === parts[1] || n.id === parts[1]);
    if (node) {
      return navigateToNode(stageMatch.id, node.id, relPath, mode);
    }
  }
  if (stageMatch && parts[1] === 'README.md') {
    state.stageId = stageMatch.id;
    return renderSingleDocView(`${stageMatch.shortLabel} · ${stageMatch.title} 总览`, relPath);
  }
  if (parts[0] === 'papers') return navigateToUtility('library', relPath, mode);
  if (parts[0] === 'inbox') return navigateToUtility('inbox', relPath, mode);
  if (relPath === 'ROADMAP.md') return navigateToUtility('roadmap');
  if (relPath === 'PROGRESS.md') return navigateToUtility('progress');
  if (relPath === 'GITHUB_RESOURCES.md') return navigateToUtility('library', 'GITHUB_RESOURCES.md', mode);
  if (relPath === 'templates/publish-to-site.md') return navigateToUtility('publish');
  return renderSingleDocView(relPath, relPath);
}

/* Orthogonal DAG Edge Router */
function buildRoundedOrthogonalPath(points, maxRadius = 7) {
  if (points.length < 2) return '';
  const deduped = [points[0]];
  for (let i = 1; i < points.length; i += 1) {
    const prev = deduped[deduped.length - 1];
    if (Math.hypot(points[i].x - prev.x, points[i].y - prev.y) > 0.5) deduped.push(points[i]);
  }
  const simp = [deduped[0]];
  for (let i = 1; i < deduped.length - 1; i += 1) {
    const a = simp[simp.length - 1];
    const b = deduped[i];
    const c = deduped[i + 1];
    const colX = Math.abs(a.x - b.x) < 0.5 && Math.abs(b.x - c.x) < 0.5;
    const colY = Math.abs(a.y - b.y) < 0.5 && Math.abs(b.y - c.y) < 0.5;
    if (!colX && !colY) simp.push(b);
  }
  if (deduped.length > 1) simp.push(deduped[deduped.length - 1]);
  if (simp.length === 2) {
    return `M ${simp[0].x.toFixed(1)} ${simp[0].y.toFixed(1)} L ${simp[1].x.toFixed(1)} ${simp[1].y.toFixed(1)}`;
  }
  let d = `M ${simp[0].x.toFixed(1)} ${simp[0].y.toFixed(1)}`;
  for (let i = 1; i < simp.length - 1; i += 1) {
    const prev = simp[i - 1];
    const curr = simp[i];
    const next = simp[i + 1];
    const v1x = curr.x - prev.x;
    const v1y = curr.y - prev.y;
    const v2x = next.x - curr.x;
    const v2y = next.y - curr.y;
    const len1 = Math.hypot(v1x, v1y);
    const len2 = Math.hypot(v2x, v2y);
    const r = Math.min(maxRadius, len1 / 2, len2 / 2);
    if (r < 0.5) {
      d += ` L ${curr.x.toFixed(1)} ${curr.y.toFixed(1)}`;
      continue;
    }
    const inX = curr.x - (v1x / len1) * r;
    const inY = curr.y - (v1y / len1) * r;
    const outX = curr.x + (v2x / len2) * r;
    const outY = curr.y + (v2y / len2) * r;
    d += ` L ${inX.toFixed(1)} ${inY.toFixed(1)} Q ${curr.x.toFixed(1)} ${curr.y.toFixed(1)} ${outX.toFixed(1)} ${outY.toFixed(1)}`;
  }
  const last = simp[simp.length - 1];
  return `${d} L ${last.x.toFixed(1)} ${last.y.toFixed(1)}`;
}

function mountDagWiring(stageRoot, edges) {
  const stageEl = $('[data-dag-stage]', stageRoot);
  const svgEl = $('[data-dag-svg]', stageRoot);
  const edgeGroup = $('[data-dag-edge-group]', stageRoot);
  const slots = $$('[data-dag-slot]', stageRoot);
  if (!stageEl || !svgEl || !edgeGroup) return;

  const prereqsMap = new Map();
  const depsMap = new Map();
  const statusMap = new Map();
  slots.forEach((slot) => {
    const id = slot.dataset.nodeId;
    prereqsMap.set(id, (slot.dataset.prereqs || '').split(',').filter(Boolean));
    depsMap.set(id, (slot.dataset.dependents || '').split(',').filter(Boolean));
    statusMap.set(id, slot.dataset.status);
  });

  const svgNs = 'http://www.w3.org/2000/svg';
  const edgePaths = new Map();
  edges.forEach((edge) => {
    const p = document.createElementNS(svgNs, 'path');
    p.setAttribute('fill', 'none');
    p.setAttribute('stroke-linecap', 'round');
    p.setAttribute('stroke-linejoin', 'round');
    p.classList.add('dag-edge');
    edgeGroup.appendChild(p);
    edgePaths.set(edge.id, p);
  });

  let hoveredId = null;

  function applySpotlight() {
    const visible = new Set(slots.filter((s) => !s.hidden).map((s) => s.dataset.nodeId));
    const activeId = hoveredId && visible.has(hoveredId) ? hoveredId : null;
    const ancestors = new Set();
    const directDeps = new Set();
    if (activeId) {
      const stack = [...(prereqsMap.get(activeId) || [])];
      while (stack.length) {
        const curr = stack.pop();
        if (!ancestors.has(curr) && prereqsMap.has(curr)) {
          ancestors.add(curr);
          for (const p of prereqsMap.get(curr) || []) if (!ancestors.has(p)) stack.push(p);
        }
      }
      for (const d of depsMap.get(activeId) || []) directDeps.add(d);
    }

    slots.forEach((slot) => {
      const id = slot.dataset.nodeId;
      const st = statusMap.get(id);
      let tier = st === 'locked' ? 'muted' : 'normal';
      if (activeId) {
        if (id === activeId || ancestors.has(id)) tier = 'focus';
        else if (directDeps.has(id)) tier = 'normal';
        else tier = 'muted';
      }
      slot.dataset.tier = tier;
    });

    const rank = { muted: 0, primary: 1, upstream: 2 };
    const ordered = [];
    edges.forEach((edge) => {
      const el = edgePaths.get(edge.id);
      const show = visible.has(edge.from) && visible.has(edge.to);
      el.style.display = show ? '' : 'none';
      if (!show) return;
      let tier;
      if (activeId) {
        if (edge.to === activeId || ancestors.has(edge.to)) tier = 'upstream';
        else if (edge.from === activeId) tier = 'primary';
        else tier = 'muted';
      } else {
        tier = statusMap.get(edge.to) === 'locked' ? 'muted' : 'primary';
      }
      el.dataset.edgeTier = tier;
      el.setAttribute('marker-end', `url(#arrow-${tier})`);
      ordered.push({ el, r: rank[tier] });
    });
    ordered.sort((a, b) => a.r - b.r).forEach(({ el }) => edgeGroup.appendChild(el));
  }

  function measure() {
    const rect = stageEl.getBoundingClientRect();
    const w = Math.ceil(rect.width);
    const h = Math.ceil(rect.height);
    svgEl.setAttribute('width', String(w));
    svgEl.setAttribute('height', String(h));

    const boxes = new Map();
    slots.forEach((slot) => {
      if (slot.hidden) return;
      const r = slot.getBoundingClientRect();
      const left = r.left - rect.left;
      const top = r.top - rect.top;
      boxes.set(slot.dataset.nodeId, {
        id: slot.dataset.nodeId,
        stageOrder: Number(slot.dataset.stageOrder),
        left,
        top,
        right: left + r.width,
        bottom: top + r.height,
        width: r.width,
        height: r.height,
        cx: left + r.width / 2,
        cy: top + r.height / 2,
      });
    });

    const GAP = 5;
    const isSameRow = (a, b) => Math.abs(a.cy - b.cy) < Math.min(a.height, b.height) * 0.5;
    const incoming = new Map();
    edges.forEach((e) => {
      const f = boxes.get(e.from);
      const t = boxes.get(e.to);
      if (!f || !t || isSameRow(f, t)) return;
      if (!incoming.has(e.to)) incoming.set(e.to, []);
      incoming.get(e.to).push(e);
    });

    const targetX = new Map();
    for (const [tid, list] of incoming.entries()) {
      const t = boxes.get(tid);
      const sorted = [...list].sort((a, b) => (boxes.get(a.from)?.cx ?? 0) - (boxes.get(b.from)?.cx ?? 0));
      if (sorted.length === 1) {
        targetX.set(sorted[0].id, t.cx);
      } else {
        const spread = Math.min(28, (t.width * 0.36) / (sorted.length - 1));
        sorted.forEach((e, idx) => targetX.set(e.id, t.cx + (idx - (sorted.length - 1) / 2) * spread));
      }
    }

    edges.forEach((e) => {
      const f = boxes.get(e.from);
      const t = boxes.get(e.to);
      const el = edgePaths.get(e.id);
      if (!f || !t) {
        el.removeAttribute('d');
        return;
      }
      if (isSameRow(f, t)) {
        const l2r = f.cx <= t.cx;
        const sx = l2r ? f.right + GAP : f.left - GAP;
        const ex = l2r ? t.left - GAP : t.right + GAP;
        const y = (f.cy + t.cy) / 2;
        el.setAttribute('d', buildRoundedOrthogonalPath([{ x: sx, y }, { x: ex, y }]));
      } else {
        const sx = f.cx;
        const sy = f.bottom + GAP;
        const ex = targetX.get(e.id) ?? t.cx;
        const ey = t.top - GAP;
        if (Math.abs(ex - sx) < 2) {
          el.setAttribute('d', buildRoundedOrthogonalPath([{ x: sx, y: sy }, { x: sx, y: ey }]));
        } else {
          const midY = (sy + ey) / 2;
          el.setAttribute(
            'd',
            buildRoundedOrthogonalPath([
              { x: sx, y: sy },
              { x: sx, y: midY },
              { x: ex, y: midY },
              { x: ex, y: ey },
            ])
          );
        }
      }
    });
    applySpotlight();
  }

  slots.forEach((slot) => {
    const id = slot.dataset.nodeId;
    slot.addEventListener('mouseenter', () => {
      hoveredId = id;
      applySpotlight();
    });
    slot.addEventListener('mouseleave', () => {
      hoveredId = null;
      applySpotlight();
    });
  });

  const ro = new ResizeObserver(() => requestAnimationFrame(measure));
  ro.observe(stageEl);
  requestAnimationFrame(measure);
}

/* View A: Stage DAG View */
function renderStageView() {
  const stage = getCurrentStage();
  if (!stage) return;
  const nodesById = new Map(stage.nodes.map((n) => [n.id, n]));
  const activeNodes = stage.nodes.filter((n) => n.computedStatus === 'learning' || n.computedStatus === 'unlocked');
  const stageResources = getFusionResourcesByIds(stage.fusion?.resourceIds || []);
  const stagePapers = getFusionPapersByIndices(stage.fusion?.paperIndices || []);
  const stageNodeIdSet = new Set(stage.nodes.map((n) => n.id));
  const pickPrimaryStageNode = (nodeIds) => nodeIds.find((id) => stageNodeIdSet.has(id)) || stage.nodes[0]?.id;

  const workspace = $('#workspace');
  workspace.innerHTML = `
    <div class="page-container">
      <header class="stage-head">
        <div>
          <div class="stage-kicker">${escapeHtml(stage.shortLabel)} · ${stage.summary.totalNodes} 个知识节点${IS_PUBLIC_READER ? '' : ` · ${stage.summary.counts.mastered} 已掌握`}</div>
          <h1 class="stage-title">${escapeHtml(stage.title)}</h1>
          <p class="stage-sub">${escapeHtml(stage.subtitle)}</p>
        </div>
        <div class="stage-actions">
          ${
            IS_PUBLIC_READER
              ? ''
              : `<div class="segmented" id="stage-filter-group">
                  <button type="button" data-filter="all" class="${state.stageFilter === 'all' ? 'is-active' : ''}">全部 (${stage.summary.totalNodes})</button>
                  <button type="button" data-filter="active" class="${state.stageFilter === 'active' ? 'is-active' : ''}">当前可学 (${activeNodes.length})</button>
                  <button type="button" data-filter="mastered" class="${state.stageFilter === 'mastered' ? 'is-active' : ''}">已掌握 (${stage.summary.counts.mastered})</button>
                </div>`
          }
          <button type="button" class="btn btn--sm" id="open-stage-readme">阶段说明</button>
        </div>
      </header>

      ${
        !IS_PUBLIC_READER && activeNodes.length
          ? `<div class="quick-strip">
              <span class="quick-strip__label">建议立刻开始：</span>
              ${activeNodes
                .slice(0, 4)
                .map(
                  (n) => `
                <button type="button" class="quick-chip" data-jump-node="${n.id}">
                  <i class="status-dot status-dot--${n.computedStatus}"></i>
                  <span>${escapeHtml(n.indexLabel)} · ${escapeHtml(n.title)}</span>
                </button>`
                )
                .join('')}
            </div>`
          : ''
      }

      ${
        stageResources.length || stagePapers.length
          ? `<details class="stage-fusion-strip">
              <summary class="fusion-summary">
                <div class="fusion-summary__left">
                  <span class="fusion-summary__star">✦</span>
                  <span>本阶段已融通 ${stageResources.length} 项开源书 / 课程 / 源码${
                    stagePapers.length
                      ? ` · ${stagePapers.length} 篇核心论文${IS_PUBLIC_READER ? '' : `（已读 ${stage.fusion.papersDone}/${stagePapers.length}）`}`
                      : ''
                  }</span>
                  <span class="fusion-summary__meta">全部精讲已内化到下方节点的 §4，无需外部东翻西找</span>
                </div>
                <div class="fusion-summary__right">
                  <span class="fusion-summary__meta">按源定位节点</span>
                  <span class="fusion-caret">▸</span>
                </div>
              </summary>
              <div class="fusion-body">
                ${
                  stageResources.length
                    ? `<div>
                        <div class="fusion-subhead">已融通的开源书 · 公开课 · 标杆源码（点击直达对应节点 §4 精讲）</div>
                        <div class="fusion-chip-wrap">
                          ${stageResources
                            .map((r) => {
                              const targetNode = pickPrimaryStageNode(r.nodeIds);
                              return `
                                <button type="button" class="fusion-chip" data-jump-fusion-node="${escapeHtml(targetNode)}" title="${escapeHtml(r.summary)}">
                                  <span class="fusion-kind-badge fusion-kind-badge--${escapeHtml(r.kind)}">${escapeHtml(r.kindLabel)}</span>
                                  <span>${escapeHtml(r.title)}</span>
                                </button>`;
                            })
                            .join('')}
                        </div>
                      </div>`
                    : ''
                }
                ${
                  stagePapers.length
                    ? `<div>
                        <div class="fusion-subhead">本阶段融通的核心论文（点击直达对应节点 §4 精要）</div>
                        <div class="fusion-chip-wrap">
                          ${stagePapers
                            .map((p) => {
                              const targetNode = pickPrimaryStageNode(p.nodeIds);
                              const showDone = !IS_PUBLIC_READER && p.checked;
                              return `
                                <button type="button" class="fusion-chip ${showDone ? 'fusion-chip--done' : 'fusion-chip--paper'}" data-jump-fusion-node="${escapeHtml(targetNode)}" title="${escapeHtml(p.fullTitle)}">
                                  <span>${showDone ? '✓' : '▤'} ${escapeHtml(p.shortTitle)}</span>
                                  <small style="opacity:0.75">${escapeHtml(p.venue)}</small>
                                </button>`;
                            })
                            .join('')}
                        </div>
                      </div>`
                    : ''
                }
              </div>
            </details>`
          : ''
      }

      <section class="dag-canvas-card" id="dag-root">
        <div class="dag-stage" data-dag-stage>
          <svg class="dag-svg" data-dag-svg aria-hidden="true">
            <defs>
              <marker id="arrow-upstream" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" markerUnits="userSpaceOnUse" orient="auto">
                <path d="M 0.8 1.2 L 7.2 4 L 0.8 6.8 L 2.2 4 Z" fill="var(--edge-upstream)" />
              </marker>
              <marker id="arrow-primary" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6.5" markerHeight="6.5" markerUnits="userSpaceOnUse" orient="auto">
                <path d="M 0.8 1.2 L 7.2 4 L 0.8 6.8 L 2.2 4 Z" fill="var(--edge-primary)" />
              </marker>
              <marker id="arrow-muted" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6" markerHeight="6" markerUnits="userSpaceOnUse" orient="auto">
                <path d="M 0.8 1.3 L 7.0 4 L 0.8 6.7 L 2.1 4 Z" fill="var(--edge-muted)" />
              </marker>
            </defs>
            <g data-dag-edge-group></g>
          </svg>

          <div class="dag-rows">
            ${stage.rows
              .map((row) => {
                const rowNodes = row.nodeIds.map((id) => nodesById.get(id)).filter(Boolean);
                const visibleInRow = rowNodes.filter((n) => matchesFilter(n));
                return `
                  <div class="dag-row-group" ${visibleInRow.length === 0 ? 'hidden' : ''}>
                    <div class="dag-row-label">第 ${row.stageOrder} 层 · ${escapeHtml(row.stage)} (${escapeHtml(row.stageEn)})</div>
                    <div class="dag-row">
                      ${rowNodes
                        .map((n) => {
                          const hidden = !matchesFilter(n);
                          const nf = n.fusion || { resourceCount: 0, paperCount: 0 };
                          return `
                            <div
                              class="dag-slot"
                              data-dag-slot
                              data-node-id="${n.id}"
                              data-stage-order="${n.stageOrder}"
                              data-status="${IS_PUBLIC_READER ? 'unlocked' : n.computedStatus}"
                              data-prereqs="${n.prereqs.join(',')}"
                              data-dependents="${n.dependents.join(',')}"
                              ${hidden ? 'hidden' : ''}
                            >
                              <div role="button" tabindex="0" class="dag-card" data-jump-node="${n.id}">
                                <div class="dag-card__top">
                                  <span class="dag-card__idx">${escapeHtml(n.indexLabel)}</span>
                                  <span style="display:flex;align-items:center;gap:5px">
                                    ${n.widget ? '<span class="mini-pill mini-pill--accent" title="内置交互式模拟器">⚡交互</span>' : ''}
                                    ${!IS_PUBLIC_READER && n.labStatus && n.labStatus.passed === n.labStatus.total && n.labStatus.total > 0 ? '<span class="mini-pill mini-pill--ok">✓Lab</span>' : n.labs.length ? '<span class="mini-pill">Lab</span>' : ''}
                                    ${
                                      IS_PUBLIC_READER
                                        ? ''
                                        : `<span class="status-pill status-pill--${n.computedStatus}">
                                            <i class="status-dot status-dot--${n.computedStatus}"></i>
                                            ${STATUS_TEXT[n.computedStatus]}
                                          </span>`
                                    }
                                  </span>
                                </div>
                                <div class="dag-card__title" title="${escapeHtml(n.title)}">${escapeHtml(n.title)}</div>
                                <div class="dag-card__en" title="${escapeHtml(n.titleEn)}">${escapeHtml(n.titleEn)}</div>
                                <div class="dag-card__foot">
                                  <span class="dag-card__metrics">
                                    ${
                                      IS_PUBLIC_READER
                                        ? `<span>L1 ~${n.estTime?.l1Min || 20}m</span>${nf.resourceCount ? `<span>· ${nf.resourceCount} 源</span>` : ''}${nf.paperCount ? `<span>· ${nf.paperCount} 论文</span>` : ''}`
                                        : `<span>掌握 ${n.mastery?.score || 0}%</span><span>· 清单 ${n.checklist.checked}/${n.checklist.total}</span>${(n.crossPrereqs || []).length ? `<span>· 跨前置 ${(n.crossPrereqs.length - (n.unmetCrossPrereqs || []).length)}/${n.crossPrereqs.length}</span>` : ''}${nf.paperCount ? `<span>· ${nf.paperCount} 论文</span>` : ''}`
                                    }
                                  </span>
                                  <span>${IS_PUBLIC_READER ? '阅读 →' : '进入 →'}</span>
                                </div>
                              </div>
                            </div>
                          `;
                        })
                        .join('')}
                    </div>
                  </div>
                `;
              })
              .join('')}
          </div>
        </div>

        <footer class="dag-legend">
          <div class="dag-legend__items">
            ${
              IS_PUBLIC_READER
                ? `<span class="dag-legend__item">本阶段共 ${stage.summary.totalNodes} 个节点 · 全部开放阅读</span>`
                : ['mastered', 'learning', 'unlocked', 'locked']
                    .map(
                      (st) =>
                        `<span class="dag-legend__item"><i class="status-dot status-dot--${st}"></i>${STATUS_TEXT[st]}</span>`
                    )
                    .join('')
            }
          </div>
          <span>悬停任意卡片高亮前置依赖 · 点击阅读讲义与交互实验</span>
        </footer>
      </section>
    </div>
  `;

  $$('[data-jump-node]', workspace).forEach((btn) => {
    btn.addEventListener('click', () => navigateToNode(stage.id, btn.dataset.jumpNode));
    btn.addEventListener('keydown', (ev) => {
      if (ev.key === 'Enter' || ev.key === ' ') {
        ev.preventDefault();
        navigateToNode(stage.id, btn.dataset.jumpNode);
      }
    });
  });

  $$('[data-jump-fusion-node]', workspace).forEach((btn) => {
    btn.addEventListener('click', () =>
      navigateToNode(stage.id, btn.dataset.jumpFusionNode, null, 'read', { scrollTo: 'sec-4' })
    );
  });

  $$('#stage-filter-group button', workspace).forEach((btn) => {
    btn.addEventListener('click', () => {
      state.stageFilter = btn.dataset.filter;
      renderStageView();
    });
  });

  $('#open-stage-readme', workspace)?.addEventListener('click', () => {
    renderSingleDocView(`${stage.shortLabel} · ${stage.title} 总览`, stage.readmePath);
  });

  mountDagWiring($('#dag-root', workspace), stage.edges);
}

function matchesFilter(node) {
  if (state.stageFilter === 'all') return true;
  if (state.stageFilter === 'active') {
    return node.computedStatus === 'learning' || node.computedStatus === 'unlocked';
  }
  if (state.stageFilter === 'mastered') return node.computedStatus === 'mastered';
  return true;
}

/* View B: Node Study Workspace */
async function loadAndRenderNodeFile(filePath) {
  try {
    const file = await fetchFile(filePath);
    state.activeFilePath = file.path;
    state.activeFile = file;
    state.draftContent = file.content;
    state.dirty = false;
    renderNodeWorkspace();
  } catch (err) {
    toast(err.message);
  }
}

function renderNodeWorkspace() {
  const stage = getCurrentStage();
  const node = getCurrentNode();
  const file = state.activeFile;
  if (!stage || !node || !file) return;

  const globalMap = getGlobalNodeMap();
  const allPrereqs = (node.allPrereqs || node.prereqs || []).map((id) => globalMap.get(id)).filter(Boolean);
  const allDependents = (node.allDependents || node.dependents || []).map((id) => globalMap.get(id)).filter(Boolean);
  const nodeResources = getFusionResourcesByIds(node.fusion?.resourceIds || []);
  const nodePapers = getFusionPapersByIndices(node.fusion?.paperIndices || []);
  const nodeAbsorptions = getRepoAbsorptionsForNode(node.id);
  const papersDone = nodePapers.filter((p) => p.checked).length;
  const isIndex = file.path === node.indexPath;
  const mastery = node.mastery || computeClientMastery(node);
  const est = node.estTime || { l1Min: 20, l2Min: 90, l3Min: 45, totalChars: 0, totalMin: 30 };
  const pubKey = `${stage.id}/${node.id}`;
  const isPublicDone = IS_PUBLIC_READER ? Boolean(readStaticOverrides().publicCompleted?.[pubKey]) : false;
  const showReadingToc = isIndex && state.editorMode === 'read';
  const seqNodes = getSequentialCourseNodes();
  const curSeqIdx = seqNodes.findIndex((x) => x.stage.id === stage.id && x.node.id === node.id);
  const prevSeq = curSeqIdx > 0 ? seqNodes[curSeqIdx - 1] : null;
  const nextSeq = curSeqIdx >= 0 && curSeqIdx < seqNodes.length - 1 ? seqNodes[curSeqIdx + 1] : null;
  const containerClass =
    state.editorMode === 'split'
      ? 'page-container page-container--split'
      : showReadingToc
        ? 'page-container page-container--reading-toc'
        : 'page-container page-container--reading';

  const workspace = $('#workspace');
  workspace.scrollTop = 0;
  workspace.innerHTML = `
    <div class="${containerClass}">
      <div class="node-topbar">
        <div class="breadcrumbs">
          <button type="button" id="back-to-home">⌂ 首页</button>
          <span>/</span>
          <button type="button" id="back-to-global">◈ 双轨图</button>
          <span>/</span>
          <button type="button" id="back-to-stage">${escapeHtml(stage.shortLabel)} · ${escapeHtml(stage.title)}</button>
          <span>/</span>
          <span>${escapeHtml(node.indexLabel)} · ${escapeHtml(node.stage)}</span>
        </div>
        ${
          IS_PUBLIC_READER
            ? `<button type="button" class="btn btn--sm ${isPublicDone ? 'btn--emerald' : 'btn--ghost'}" id="btn-public-complete" title="仅保存在你本机浏览器，不影响他人">
                ${isPublicDone ? '✓ 已学完本节' : '○ 标记本节已学'}
              </button>`
            : `<span class="status-pill status-pill--${node.computedStatus}">
                <i class="status-dot status-dot--${node.computedStatus}"></i>
                当前状态：${STATUS_TEXT[node.computedStatus]}
              </span>`
        }
      </div>

      <header class="node-hero">
        <div class="node-hero__top">
          <div>
            <h1 class="node-hero__title">${escapeHtml(node.title)}</h1>
            <div class="node-hero__en">
              ${escapeHtml(node.titleEn)} · ${escapeHtml(node.stageId)}/${escapeHtml(node.id)}
              ${est.totalChars ? `· 约 ${(est.totalChars / 1000).toFixed(1)}K 字` : ''}
              · 预计精读 ~${est.totalMin || 30}m（L0 ~${est.l0Min || 5}m / L1 ~${est.l1Min}m / Kata ~${Math.round((est.l2Min / 60) * 10) / 10}h）
            </div>
          </div>
          ${
            IS_PUBLIC_READER
              ? ''
              : `<div class="status-switcher" aria-label="切换学习状态">
                  <button type="button" data-set-status="todo" class="${node.rawStatus === 'todo' ? 'is-active' : ''}">
                    <i class="status-dot status-dot--${node.computedStatus === 'locked' ? 'locked' : 'unlocked'}"></i>待学
                  </button>
                  <button type="button" data-set-status="learning" class="${node.rawStatus === 'learning' ? 'is-active' : ''}">
                    <i class="status-dot status-dot--learning"></i>学习中
                  </button>
                  <button type="button" data-set-status="mastered" class="${node.rawStatus === 'mastered' ? 'is-active' : ''}">
                    <i class="status-dot status-dot--mastered"></i>已掌握
                  </button>
                </div>`
          }
        </div>
        <div class="deliverable-box">
          <div>
            <span class="deliverable-box__tag">${IS_PUBLIC_READER ? '核心实战目标' : '验收目标 Deliverable'}</span>
            <span>${escapeHtml(node.deliverable)}</span>
          </div>
          ${IS_PUBLIC_READER ? '' : `<span class="checklist-pill" id="hero-mastery-pill">掌握度 ${mastery.score}% · 清单 ${node.checklist.checked}/${node.checklist.total}</span>`}
        </div>

        ${
          IS_PUBLIC_READER
            ? ''
            : `<div class="mastery-strip">
                <div class="mastery-strip__bar-wrap">
                  <div class="mastery-strip__head">
                    <span>量化掌握度证据追踪（推荐验收线 ≥ ${mastery.threshold}%）</span>
                    <strong style="color:${mastery.ready ? 'var(--mastered)' : 'var(--learning)'}">${mastery.score}% ${mastery.ready ? '· 已达标' : '· 进行中'}</strong>
                  </div>
                  <div class="prog-bar"><div class="prog-bar__fill ${mastery.ready ? 'prog-bar__fill--ok' : ''}" style="width:${mastery.score}%"></div></div>
                </div>
                <div class="mastery-pills">
                  <span class="m-pill">清单 ${mastery.breakdown.checklist.done}/${mastery.breakdown.checklist.total} (${mastery.breakdown.checklist.score}/${mastery.breakdown.checklist.weight})</span>
                  <span class="m-pill">自检 ${mastery.breakdown.quiz.done}/${mastery.breakdown.quiz.total} (${mastery.breakdown.quiz.score}/${mastery.breakdown.quiz.weight})</span>
                  <span class="m-pill ${mastery.breakdown.lab.verified ? 'm-pill--ok' : ''}">Lab (${mastery.breakdown.lab.score}/${mastery.breakdown.lab.weight})</span>
                  <span class="m-pill">笔记/论文 (${mastery.breakdown.output.score}/${mastery.breakdown.output.weight})</span>
                </div>
              </div>`
        }

        ${
          !IS_PUBLIC_READER && (node.unmetCrossPrereqs || []).length
            ? `<div class="cross-prereq-banner">
                <span>⚡ 跨阶段建议前置尚未点亮 mastered：</span>
                <div class="cross-prereq-chips">
                  ${node.unmetCrossPrereqs
                    .map(
                      (cp) =>
                        `<button type="button" class="quick-chip quick-chip--sm" data-jump-cross="${escapeHtml(cp.stageId)}/${escapeHtml(cp.id)}">
                          <i class="status-dot status-dot--${cp.computedStatus}"></i>
                          <span>${escapeHtml(cp.stageShortLabel)} · ${escapeHtml(cp.title)}</span>
                        </button>`
                    )
                    .join('')}
                </div>
              </div>`
            : ''
        }
      </header>

      ${
        nodeResources.length || nodePapers.length || nodeAbsorptions.length
          ? `<details class="node-fusion-card" id="node-fusion-drawer">
              <summary class="fusion-summary">
                <div class="fusion-summary__left">
                  <span class="fusion-summary__star">✦</span>
                  <span>本节已融通：${nodeResources.length} 项开源书 / 课 / 源码${
                    nodeAbsorptions.length ? ` · ${nodeAbsorptions.length} 份源码四件套` : ''
                  }${
                    nodePapers.length
                      ? ` · ${nodePapers.length} 篇论文${IS_PUBLIC_READER ? '' : `（已读 <span id="node-paper-progress">${papersDone}/${nodePapers.length}</span>）`}`
                      : ''
                  }</span>
                </div>
                <div class="fusion-summary__right">
                  <button type="button" class="btn btn--sm" id="btn-scroll-sec4">直达 §4 融通精讲 ↓</button>
                  <span class="fusion-caret">▸</span>
                </div>
              </summary>
              <div class="fusion-body">
                ${
                  nodeAbsorptions.length
                    ? `<div>
                        <div class="fusion-subhead">GitHub 标杆仓库四件套深度吸收（导读路径 · 剥壳 Kata · 压测主张 · 设计取舍）</div>
                        <div class="repo-absorb-grid">
                          ${nodeAbsorptions.map((repo) => renderRepoAbsorptionCardHtml(repo)).join('')}
                        </div>
                      </div>`
                    : ''
                }
                ${
                  nodePapers.length
                    ? `<div>
                        <div class="fusion-subhead">${IS_PUBLIC_READER ? '本节点核心论文' : '本节点核心论文（勾选即同步全局论文进度）'}</div>
                        <div class="fusion-paper-list">
                          ${nodePapers
                            .map(
                              (p) => `
                            <div class="fusion-paper-row ${!IS_PUBLIC_READER && p.checked ? 'is-checked' : ''}" data-paper-row="${p.paperIndex}">
                              ${
                                IS_PUBLIC_READER
                                  ? '<span style="margin-top:2px;opacity:0.65">▤</span>'
                                  : `<input type="checkbox" class="studio-paper-checkbox" style="margin-top:3px" data-node-paper-idx="${p.paperIndex}" ${p.checked ? 'checked' : ''} />`
                              }
                              <div>
                                <div class="fusion-paper-row__head">
                                  <span class="fusion-kind-badge fusion-kind-badge--${p.priority === 'P0' ? 'p0' : 'p1'}">${escapeHtml(p.priority)}</span>
                                  <span class="fusion-kind-badge">${escapeHtml(p.venue)}</span>
                                  <span class="fusion-paper-row__title">${escapeHtml(p.shortTitle)}</span>
                                </div>
                                <div class="fusion-paper-row__repro">${escapeHtml(p.repro)}</div>
                                ${
                                  p.links.length
                                    ? `<div class="fusion-ext-links">${p.links
                                        .map(
                                          (l) =>
                                            `<a class="fusion-ext-link" href="${escapeHtml(l.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(l.label)} ↗</a>`
                                        )
                                        .join('')}</div>`
                                    : ''
                                }
                              </div>
                            </div>`
                            )
                            .join('')}
                        </div>
                      </div>`
                    : ''
                }
                ${
                  nodeResources.length
                    ? `<div>
                        <div class="fusion-subhead">已融汇的开源书 · 名校课 · 标杆源码（核心精华已写入正文 §4）</div>
                        <div class="fusion-source-grid">
                          ${nodeResources
                            .map(
                              (r) => `
                            <div class="fusion-source-card">
                              <div class="fusion-source-card__top">
                                <span class="fusion-kind-badge fusion-kind-badge--${escapeHtml(r.kind)}">${escapeHtml(r.subCategory || r.kindLabel)}</span>
                                <span class="fusion-summary__meta">${escapeHtml(r.badge)}</span>
                              </div>
                              <div class="fusion-source-card__title">${escapeHtml(r.title)}</div>
                              <div class="fusion-source-card__desc">${escapeHtml(r.summary)}</div>
                              ${
                                r.links.length
                                  ? `<div class="fusion-ext-links">${r.links
                                      .map(
                                        (l) =>
                                          `<a class="fusion-ext-link" href="${escapeHtml(l.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(l.label)} ↗</a>`
                                      )
                                      .join('')}</div>`
                                  : ''
                              }
                            </div>`
                            )
                            .join('')}
                        </div>
                      </div>`
                    : ''
                }
              </div>
            </details>`
          : ''
      }

      <div class="workspace-bar">
        <div class="tab-strip">
          <button type="button" class="doc-tab ${isIndex ? 'is-active' : ''}" data-open-tab="${escapeHtml(node.indexPath)}">
            导学与清单
          </button>
          ${node.notes
            .map(
              (n) => `
            <button type="button" class="doc-tab ${file.path === n.path ? 'is-active' : ''}" data-open-tab="${escapeHtml(n.path)}">
              ${escapeHtml(n.title)}
            </button>`
            )
            .join('')}
          ${node.labs
            .map(
              (l) => `
            <button type="button" class="doc-tab doc-tab--lab ${file.path === l.path ? 'is-active' : ''}" data-open-tab="${escapeHtml(l.path)}">
              Lab: ${escapeHtml(l.name)}
            </button>`
            )
            .join('')}
          ${IS_STATIC ? '' : '<button type="button" class="btn btn--sm" id="btn-new-node-note">+ 新建笔记</button>'}
        </div>

        <div class="editor-tools">
          <span class="dirty-badge" id="dirty-badge" ${state.dirty ? '' : 'hidden'}>● 未保存</span>
          ${
            file.editable
              ? `<div class="segmented">
                  <button type="button" data-mode="read" class="${state.editorMode === 'read' ? 'is-active' : ''}">精读</button>
                  <button type="button" data-mode="split" class="${state.editorMode === 'split' ? 'is-active' : ''}">分屏编辑</button>
                  <button type="button" data-mode="edit" class="${state.editorMode === 'edit' ? 'is-active' : ''}">写作</button>
                </div>`
              : ''
          }
          ${state.editorMode !== 'read' ? `<button type="button" class="btn btn--primary btn--sm" id="btn-save-file">保存 (Ctrl+S)</button>` : ''}
          ${file.deletable ? `<button type="button" class="btn btn--danger btn--sm" id="btn-delete-file">删除</button>` : ''}
        </div>
      </div>

      ${
        isIndex && state.editorMode === 'read'
          ? `<div class="tier-bar" id="tier-bar">
              <div class="tier-bar__left">
                <span class="tier-bar__label">阅读视图：</span>
                <div class="segmented" id="reading-tier-group">
                  <button type="button" data-reading-tier="L3" class="${state.readingTier === 'L3' ? 'is-active' : ''}">
                    L3 完整专著全展开
                  </button>
                  <button type="button" data-reading-tier="L2" class="${state.readingTier === 'L2' ? 'is-active' : ''}">
                    L2 原理与实战 Kata
                  </button>
                  <button type="button" data-reading-tier="L1" class="${state.readingTier === 'L1' ? 'is-active' : ''}">
                    L1 核心原理 (~${est.l1Min || 20}m)
                  </button>
                  <button type="button" data-reading-tier="L0" class="${state.readingTier === 'L0' ? 'is-active' : ''}">
                    L0 零基础速览 (~${est.l0Min || 5}m)
                  </button>
                </div>
              </div>
              <div class="tier-bar__jumps">
                ${[
                  ['0', '§0 直觉'],
                  ['1', '§1 痛点'],
                  ['2', '§2 原理/排障'],
                  ['3', '§3 实战代码'],
                  ['4', '§4 源码/论文'],
                  ['5', '§5 清单'],
                  ['6', '§6 Kata'],
                  ['7', '§7 面试自检'],
                ]
                  .map(([n, lbl]) => `<button type="button" class="tier-jump-btn" data-jump-sec="${n}">${lbl}</button>`)
                  .join('')}
              </div>
            </div>`
          : ''
      }

      ${
        !IS_STATIC && file.path.includes('/labs/') && file.path.endsWith('.py')
          ? `<div class="lab-runner-bar" id="lab-file-runner">
              <div class="lab-runner-bar__actions">
                <button type="button" class="btn btn--emerald btn--sm" id="btn-run-exercise-file">▶ ${state.editorMode !== 'read' ? '保存并运行测试' : '运行 exercise.py 单测'}</button>
                ${node.hasBugs ? '<button type="button" class="btn btn--sm" id="btn-run-bugs-file">🐞 运行故障注入演练</button>' : ''}
                ${node.hasSolution && !file.path.endsWith('/solution.py') ? '<button type="button" class="btn btn--ghost btn--sm" id="btn-open-solution-file">👁 对比参考解 (solution.py)</button>' : ''}
                ${file.path.endsWith('/exercise.py') ? '<button type="button" class="btn btn--ghost btn--sm" id="btn-reset-exercise-file">↺ 重置初始 TODO</button>' : ''}
              </div>
              <div class="lab-runner-console" id="lab-file-console" ${state.labOutputs[node.id] ? '' : 'hidden'}>${escapeHtml(state.labOutputs[node.id] || '')}</div>
            </div>`
          : ''
      }

      ${
        IS_STATIC && file.path.endsWith('/labs/exercise.py') && node.hasAutoLab
          ? (() => {
              const ov = readStaticOverrides();
              const draft = ov.pyodideDrafts[file.path] ?? file.content ?? '';
              return `
                <div class="lab-runner-bar" id="pyodide-file-runner">
                  <div class="lab-runner-bar__actions">
                    <button type="button" class="btn btn--emerald btn--sm" id="btn-run-pyodide-file">⚡ 浏览器内运行单测 (Pyodide WASM)</button>
                    ${node.hasSolution ? '<button type="button" class="btn btn--ghost btn--sm" id="btn-open-solution-file">👁 对比参考解 (solution.py)</button>' : ''}
                    <button type="button" class="btn btn--ghost btn--sm" id="btn-reset-pyodide-draft">↺ 重置初始代码</button>
                  </div>
                  <div class="lab-runner-console" id="lab-file-console" ${state.labOutputs[node.id] ? '' : 'hidden'}>${escapeHtml(state.labOutputs[node.id] || '')}</div>
                </div>
                <div class="pyodide-editor-card">
                  <div class="pyodide-editor-head">
                    <strong>✎ 浏览器零配置 Python WASM 练习区 · ${escapeHtml(file.path)}</strong>
                    <span>修改自动暂存本机浏览器 · 纯 Python / NumPy 关卡可免安装直接跑单测</span>
                  </div>
                  <textarea class="pyodide-textarea" id="pyodide-code-input" spellcheck="false">${escapeHtml(draft)}</textarea>
                </div>`;
            })()
          : showReadingToc
            ? `<div class="reading-layout">
                 <div class="reading-layout__main">${renderDocumentBody(file, { hideH1: isIndex })}</div>
                 <aside class="doc-toc-aside" id="doc-toc-aside" aria-label="章节大纲目录"></aside>
               </div>`
            : renderDocumentBody(file, { hideH1: isIndex })
      }

      ${
        isIndex && (prevSeq || nextSeq)
          ? `<nav class="seq-nav" aria-label="章节顺序连读">
              ${
                prevSeq
                  ? `<button type="button" class="seq-nav__btn" data-jump-rel="${escapeHtml(prevSeq.stage.id)}/${escapeHtml(prevSeq.node.id)}">
                      <span class="seq-nav__dir">← 上一章 · ${escapeHtml(prevSeq.stage.shortLabel)}</span>
                      <strong>${escapeHtml(prevSeq.node.title)}</strong>
                    </button>`
                  : '<div></div>'
              }
              ${
                nextSeq
                  ? `<button type="button" class="seq-nav__btn seq-nav__btn--next" data-jump-rel="${escapeHtml(nextSeq.stage.id)}/${escapeHtml(nextSeq.node.id)}">
                      <span class="seq-nav__dir">下一章 · ${escapeHtml(nextSeq.stage.shortLabel)} →</span>
                      <strong>${escapeHtml(nextSeq.node.title)}</strong>
                    </button>`
                  : '<div></div>'
              }
            </nav>`
          : ''
      }

      <section class="rel-grid">
        <div>
          <h3 class="rel-col__title">← 前置依赖（阶段内 + 跨阶段）</h3>
          ${
            allPrereqs.length
              ? `<div class="rel-list">${allPrereqs
                  .map((p) => {
                    const isCross = p.stageId !== stage.id;
                    return `
                <button type="button" class="rel-card ${isCross ? 'rel-card--cross' : ''}" data-jump-rel="${escapeHtml(p.stageId)}/${escapeHtml(p.id)}">
                  <div>
                    <div style="font-size:11.5px;color:var(--ink-muted);font-family:var(--mono)">
                      ${isCross ? `<span class="mini-pill mini-pill--accent" style="margin-right:4px">跨阶段 · ${escapeHtml(p.stageShortLabel)}</span>` : `${p.indexLabel} · `}${escapeHtml(p.stage)}
                    </div>
                    <div style="font-weight:600">${escapeHtml(p.title)}</div>
                  </div>
                  ${
                    IS_PUBLIC_READER
                      ? '<span style="font-size:12px;color:var(--ink-muted)">阅读 →</span>'
                      : `<span class="status-pill status-pill--${p.computedStatus}">
                          <i class="status-dot status-dot--${p.computedStatus}"></i>${STATUS_TEXT[p.computedStatus]}
                        </span>`
                  }
                </button>`;
                  })
                  .join('')}</div>`
              : `<div class="rel-empty">全局起点节点 · 无前置依赖，可立即开始</div>`
          }
        </div>
        <div>
          <h3 class="rel-col__title">${IS_PUBLIC_READER ? '后续进阶延伸 →' : '后续解锁（阶段内 + 跨阶段） →'}</h3>
          ${
            allDependents.length
              ? `<div class="rel-list">${allDependents
                  .map((d) => {
                    const isCross = d.stageId !== stage.id;
                    return `
                <button type="button" class="rel-card ${isCross ? 'rel-card--cross' : ''}" data-jump-rel="${escapeHtml(d.stageId)}/${escapeHtml(d.id)}">
                  <div>
                    <div style="font-size:11.5px;color:var(--ink-muted);font-family:var(--mono)">
                      ${isCross ? `<span class="mini-pill mini-pill--accent" style="margin-right:4px">跨阶段 · ${escapeHtml(d.stageShortLabel)}</span>` : `${d.indexLabel} · `}${escapeHtml(d.stage)}
                    </div>
                    <div style="font-weight:600">${escapeHtml(d.title)}</div>
                  </div>
                  ${
                    IS_PUBLIC_READER
                      ? '<span style="font-size:12px;color:var(--ink-muted)">阅读 →</span>'
                      : `<span class="status-pill status-pill--${d.computedStatus}">
                          <i class="status-dot status-dot--${d.computedStatus}"></i>${STATUS_TEXT[d.computedStatus]}
                        </span>`
                  }
                </button>`;
                  })
                  .join('')}</div>`
              : `<div class="rel-empty">${IS_PUBLIC_READER ? '该方向收官专题' : '路线收官节点 · 通关后可蒸馏发布到展示站'}</div>`
          }
        </div>
      </section>
    </div>
  `;

  $('#back-to-home', workspace)?.addEventListener('click', () => {
    if (!confirmLeaveDirty()) return;
    navigateToUtility('home');
  });

  $('#back-to-global', workspace)?.addEventListener('click', () => {
    if (!confirmLeaveDirty()) return;
    navigateToUtility('global-dag');
  });

  $('#btn-public-complete', workspace)?.addEventListener('click', () => {
    const ov = readStaticOverrides();
    const next = !ov.publicCompleted[pubKey];
    ov.publicCompleted[pubKey] = next;
    writeStaticOverrides(ov);
    renderSidebar();
    renderNodeWorkspace();
    toast(next ? `✓ 已标记「${node.title}」为已学完（暂存本机浏览器）` : '已取消本节已学标记');
  });

  $('#back-to-stage', workspace)?.addEventListener('click', () => {
    if (!confirmLeaveDirty()) return;
    navigateToStage(stage.id);
  });

  $$('[data-jump-cross]', workspace).forEach((btn) => {
    btn.addEventListener('click', () => {
      if (!confirmLeaveDirty()) return;
      const [stId, ndId] = btn.dataset.jumpCross.split('/');
      navigateToNode(stId, ndId);
    });
  });

  $$('[data-set-status]', workspace).forEach((btn) => {
    btn.addEventListener('click', () => handleStatusClick(stage.id, node, btn.dataset.setStatus));
  });

  $$('[data-open-tab]', workspace).forEach((btn) => {
    btn.addEventListener('click', () => {
      if (btn.dataset.openTab === file.path) return;
      if (!confirmLeaveDirty()) return;
      state.editorMode = 'read';
      loadAndRenderNodeFile(btn.dataset.openTab);
    });
  });

  $('#btn-new-node-note', workspace)?.addEventListener('click', () => {
    openCreateNoteModal({
      scope: 'node',
      stageId: stage.id,
      nodeId: node.id,
      heading: `新建节点笔记 · ${node.title}`,
      defaultTemplate: 'concept',
    });
  });

  $$('[data-jump-rel]', workspace).forEach((btn) => {
    btn.addEventListener('click', () => {
      if (!confirmLeaveDirty()) return;
      const [stId, ndId] = btn.dataset.jumpRel.split('/');
      navigateToNode(stId, ndId);
    });
  });

  $('#btn-scroll-sec4', workspace)?.addEventListener('click', async (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (!isIndex || state.editorMode !== 'read') {
      if (!confirmLeaveDirty()) return;
      state.editorMode = 'read';
      state.pendingScrollAnchor = 'sec-4';
      await loadAndRenderNodeFile(node.indexPath);
      return;
    }
    const sec4 = $('section.lecture-sec[data-sec="4"]', workspace);
    if (sec4) sec4.classList.remove('is-tier-folded');
    const target = $('#sec-4', workspace);
    if (target) target.scrollIntoView({ behavior: 'smooth', block: 'start' });
  });

  $$('[data-node-paper-idx]', workspace).forEach((box) => {
    box.addEventListener('change', async () => {
      const idx = Number(box.dataset.nodePaperIdx);
      try {
        await togglePaperCheckboxByIndex(idx, box.checked);
        const row = box.closest('.fusion-paper-row');
        if (row) row.classList.toggle('is-checked', box.checked);
        const freshNode = getCurrentNode();
        const progEl = $('#node-paper-progress', workspace);
        if (progEl && freshNode?.fusion) {
          progEl.textContent = `${freshNode.fusion.papersDone}/${freshNode.fusion.paperCount}`;
        }
      } catch (err) {
        box.checked = !box.checked;
        toast(err.message);
      }
    });
  });

  bindDocumentInteractions(workspace, file, () => renderNodeWorkspace());

  // Wire Lab file runner toolbar (when viewing/editing labs/*.py)
  const fileConsoleEl = $('#lab-file-console', workspace);
  $$('[data-jump-kata]', workspace).forEach((btn) => {
    btn.addEventListener('click', () => {
      if (!confirmLeaveDirty()) return;
      const kataPath = btn.dataset.jumpKata;
      if (kataPath) openWorkspaceFile(kataPath, IS_STATIC ? 'read' : 'edit');
    });
  });
  $('#btn-run-exercise-file', workspace)?.addEventListener('click', async () => {
    if (state.dirty && state.editorMode !== 'read') {
      await saveCurrentFile(null);
    }
    await runNodeLab(stage.id, node.id, 'exercise', fileConsoleEl);
  });
  $('#btn-run-bugs-file', workspace)?.addEventListener('click', async () => {
    await runNodeLab(stage.id, node.id, 'bugs', fileConsoleEl);
  });
  $('#btn-open-solution-file', workspace)?.addEventListener('click', () => {
    openSolutionModal(stage.id, node.id);
  });

  // Static Pyodide WASM inline Kata runner
  const pyodideTa = $('#pyodide-code-input', workspace);
  if (pyodideTa) {
    pyodideTa.addEventListener('input', () => {
      const ov = readStaticOverrides();
      ov.pyodideDrafts[file.path] = pyodideTa.value;
      writeStaticOverrides(ov);
    });
  }
  $('#btn-reset-pyodide-draft', workspace)?.addEventListener('click', () => {
    if (!window.confirm('确定恢复本关卡初始 exercise.py 代码吗？')) return;
    const ov = readStaticOverrides();
    delete ov.pyodideDrafts[file.path];
    writeStaticOverrides(ov);
    if (pyodideTa) pyodideTa.value = file.content || '';
    toast('已恢复初始 exercise.py 模板');
  });
  $('#btn-run-pyodide-file', workspace)?.addEventListener('click', async () => {
    const code = pyodideTa ? pyodideTa.value : file.content || '';
    await runStaticPyodideLab(stage.id, node.id, code, fileConsoleEl);
  });
  $('#btn-reset-exercise-file', workspace)?.addEventListener('click', async () => {
    if (!window.confirm('确定将 exercise.py 重置为初始 TODO 练习模板吗？当前修改将被覆盖。')) return;
    try {
      const res = await api('/api/lab/reset', {
        method: 'POST',
        body: JSON.stringify({ stageId: stage.id, nodeId: node.id }),
      });
      state.workspace = res.workspace;
      state.activeFile = res.file;
      state.draftContent = res.file.content;
      state.dirty = false;
      delete state.labOutputs[node.id];
      renderSidebar();
      renderNodeWorkspace();
      toast('已重置 exercise.py 为初始 TODO 模板');
    } catch (err) {
      toast(err.message);
    }
  });

  if (isIndex && state.editorMode === 'read') {
    const proseEl = $('#rendered-prose', workspace);
    if (proseEl) {
      enhanceLectureProse(proseEl, stage, node);
      hydrateGlossaryTerms(proseEl, node.id);
      mountReadingProgressAndToc(proseEl, $('#doc-toc-aside', workspace));
    }

    $$('#reading-tier-group button', workspace).forEach((btn) => {
      btn.addEventListener('click', () => {
        state.readingTier = btn.dataset.readingTier;
        localStorage.setItem(READING_TIER_KEY, state.readingTier);
        $$('#reading-tier-group button', workspace).forEach((b) =>
          b.classList.toggle('is-active', b.dataset.readingTier === state.readingTier)
        );
        const p = $('#rendered-prose', workspace);
        if (p) applyReadingTierToProse(p, state.readingTier);
      });
    });

    $$('[data-jump-sec]', workspace).forEach((btn) => {
      btn.addEventListener('click', () => {
        const secNum = btn.dataset.jumpSec;
        const secEl = $(`section.lecture-sec[data-sec="${secNum}"]`, workspace);
        if (secEl) {
          secEl.classList.remove('is-tier-folded');
          renderMermaidDiagrams(secEl);
          secEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      });
    });
  } else {
    hideReadingProgress();
  }

  if (state.pendingScrollAnchor) {
    const anchor = state.pendingScrollAnchor;
    state.pendingScrollAnchor = null;
    requestAnimationFrame(() => {
      const el = $(`#${anchor}`, workspace);
      if (el) {
        el.closest('section.lecture-sec')?.classList.remove('is-tier-folded');
        el.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    });
  }
}

function applyReadingTierToProse(proseEl, tier) {
  const rank = { L0: 0, L1: 1, L2: 2, L3: 3 };
  const hasL0 = Boolean($('section.lecture-sec[data-sec="0"]', proseEl));
  const effectiveTier = tier === 'L0' && !hasL0 ? 'L1' : tier;
  const activeRank = rank[effectiveTier] ?? 1;
  $$('section.lecture-sec', proseEl).forEach((sec) => {
    const secTier = sec.dataset.tier || 'L2';
    const secRank = rank[secTier] ?? 2;
    const shouldShow = secRank <= activeRank;
    sec.classList.toggle('is-tier-folded', !shouldShow);
  });
  const cta = $('.l0-next-cta', proseEl);
  if (cta) cta.hidden = effectiveTier !== 'L0';
  renderMermaidDiagrams(proseEl);
}

function enhanceLectureProse(proseEl, stage, node) {
  // 1. Add click-to-expand bars for collapsible L1/L2/L3 sections
  $$('section.lecture-sec', proseEl).forEach((sec) => {
    const secTier = sec.dataset.tier || 'L2';
    if (secTier === 'L0') return;
    if (sec.querySelector('.tier-folded-bar')) return;

    const bar = document.createElement('div');
    bar.className = 'tier-folded-bar';
    bar.innerHTML = `
      <div class="tier-folded-bar__left">
        <span class="mini-pill mini-pill--accent">${escapeHtml(sec.dataset.tierBadge || secTier)}</span>
        <strong>${escapeHtml(sec.dataset.secTitle || '')}</strong>
      </div>
      <div class="tier-folded-bar__right">
        <button type="button" class="btn btn--sm" data-expand-this-sec>展开本节</button>
        <button type="button" class="btn btn--sm" data-switch-tier="${escapeHtml(secTier)}">切换至 ${escapeHtml(secTier)} 模式</button>
      </div>
    `;
    sec.prepend(bar);

    bar.querySelector('[data-expand-this-sec]')?.addEventListener('click', () => {
      sec.classList.remove('is-tier-folded');
    });
    bar.querySelector('[data-switch-tier]')?.addEventListener('click', (e) => {
      const nextTier = e.currentTarget.dataset.switchTier;
      state.readingTier = nextTier;
      localStorage.setItem(READING_TIER_KEY, nextTier);
      $$('#reading-tier-group button').forEach((b) =>
        b.classList.toggle('is-active', b.dataset.readingTier === nextTier)
      );
      applyReadingTierToProse(proseEl, nextTier);
    });
  });

  // Add friendly L0 -> L1 progression card right after §0
  const sec0 = $('section.lecture-sec[data-sec="0"]', proseEl);
  if (sec0 && !proseEl.querySelector('.l0-next-cta')) {
    const cta = document.createElement('div');
    cta.className = 'l0-next-cta';
    cta.innerHTML = `
      <div>
        <strong>✨ 5 分钟直觉已建立！</strong>
        <span>点击下方按钮平滑进入 <b>L1 核心原理</b>，或直接跳到 <b>L2 红灯动手 Kata</b> 边写边学。</span>
      </div>
      <div style="display:flex;gap:8px;flex-wrap:wrap">
        <button type="button" class="btn btn--primary btn--sm" data-cta-tier="L1">下一步：L1 核心原理 →</button>
        <button type="button" class="btn btn--sm" data-cta-tier="L2">直接进 L2 动手实战</button>
      </div>
    `;
    sec0.insertAdjacentElement('afterend', cta);
    cta.querySelectorAll('[data-cta-tier]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const nextTier = btn.dataset.ctaTier;
        state.readingTier = nextTier;
        localStorage.setItem(READING_TIER_KEY, nextTier);
        $$('#reading-tier-group button').forEach((b) =>
          b.classList.toggle('is-active', b.dataset.readingTier === nextTier)
        );
        applyReadingTierToProse(proseEl, nextTier);
      });
    });
  }

  applyReadingTierToProse(proseEl, state.readingTier);

  // 2. Mount interactive teaching widget right after §0 or §1 (always visible in L0/L1/L2/L3!)
  if (node.widget) {
    const anchor = $('section.lecture-sec[data-sec="0"]', proseEl) || $('section.lecture-sec[data-sec="1"]', proseEl);
    const slot = document.createElement('div');
    slot.className = 'node-widget-slot';
    if (anchor) anchor.insertAdjacentElement('afterend', slot);
    else proseEl.prepend(slot);
    loadWidgetsMod().then(({ mountNodeWidget }) => {
      if (!slot.isConnected) return;
      mountNodeWidget(slot, node.widget, node.id);
    });
  }

  // 3. Inject Interactive Lab Runner bar at top of §6
  const sec6 = $('section.lecture-sec[data-sec="6"]', proseEl);
  if (sec6) {
    const quickLabLinks = (node.labs || [])
      .filter((l) => l.name !== 'solution.py')
      .slice(0, 5)
      .map(
        (l) =>
          `<button type="button" class="quick-chip quick-chip--sm ${l.name === 'exercise.py' ? 'quick-chip--primary' : ''}" data-open-lab-file="${escapeHtml(l.path)}">${l.name === 'exercise.py' ? '✎ 编程题: exercise.py' : escapeHtml(l.name)}</button>`
      )
      .join('');
    if (!IS_PUBLIC_READER || quickLabLinks) {
      const labBar = document.createElement('div');
      labBar.className = 'lab-evidence-bar';
      const hasAutoPassed = node.labStatus && node.labStatus.total > 0 && node.labStatus.passed === node.labStatus.total && !node.labStatus.todoStub;
      const hasAutoRun = node.labStatus && node.labStatus.total > 0;
      const exerciseFile = (node.labs || []).find((l) => l.name === 'exercise.py' || l.name === 'starter.py');
      labBar.innerHTML = IS_PUBLIC_READER
        ? `<div class="lab-evidence-bar__top">
             <div class="lab-evidence-bar__files"><strong>配套可运行 Kata 实验代码：</strong>${quickLabLinks}</div>
             ${
               node.hasAutoLab && exerciseFile
                 ? `<button type="button" class="btn btn--emerald btn--sm" data-open-lab-file="${escapeHtml(exerciseFile.path)}">⚡ 浏览器 Pyodide 运行 Kata</button>`
                 : ''
             }
           </div>`
        : `
          <div class="lab-evidence-bar__top">
            <div>
              <strong>红灯驱动 Kata 验收（占掌握度 35%）：</strong>
              ${
                hasAutoPassed
                  ? `<span style="color:var(--mastered);font-weight:600">✓ exercise.py 自动单测 ${node.labStatus.passed}/${node.labStatus.total} 全部通过（${escapeHtml(node.labStatus.hardware)}）</span>`
                  : hasAutoRun
                    ? `<span style="color:var(--learning);font-weight:600">● 当前进度 ${node.labStatus.passed}/${node.labStatus.total}${node.labStatus.todoStub ? '（exercise.py 仍有未完成 TODO）' : '（部分用例未通过）'}</span>`
                    : node.hasAutoLab
                      ? `<span>请打开 <code>exercise.py</code> 完成 TODO，然后点击右侧按钮一键跑测！</span>`
                      : node.labManualVerified
                        ? `<span style="color:var(--mastered);font-weight:600">✓ 已手动确认完成本节动手实验</span>`
                        : `<span>完成下方实验后勾选确认：</span>`
              }
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
              ${
                node.hasAutoLab && !IS_STATIC
                  ? `${exerciseFile ? `<button type="button" class="btn btn--sm" data-edit-exercise="${escapeHtml(exerciseFile.path)}">✎ 编辑 exercise.py</button>` : ''}
                     <button type="button" class="btn btn--emerald btn--sm" id="btn-sec6-run-exercise">▶ 一键运行单测</button>
                     ${node.hasBugs ? '<button type="button" class="btn btn--sm" id="btn-sec6-run-bugs">🐞 故障注入演练</button>' : ''}
                     ${node.hasSolution ? '<button type="button" class="btn btn--ghost btn--sm" id="btn-sec6-solution">👁 参考解</button>' : ''}`
                  : !node.hasAutoLab
                    ? `<label class="quiz-pass-toggle">
                        <input type="checkbox" id="chk-lab-manual" ${node.labManualVerified ? 'checked' : ''} />
                        <span>我已完成本节实验验证</span>
                      </label>`
                    : ''
              }
            </div>
          </div>
          ${quickLabLinks ? `<div class="lab-evidence-bar__files"><span>快捷打开实验文件：</span>${quickLabLinks}</div>` : ''}
          ${!IS_STATIC && node.hasAutoLab ? `<div class="lab-runner-console" id="sec6-lab-console" ${state.labOutputs[node.id] ? '' : 'hidden'}>${escapeHtml(state.labOutputs[node.id] || '')}</div>` : ''}
        `;
      const h2 = sec6.querySelector('h2');
      if (h2) h2.insertAdjacentElement('afterend', labBar);
      else sec6.prepend(labBar);

      labBar.querySelectorAll('[data-open-lab-file]').forEach((btn) => {
        btn.addEventListener('click', () => {
          state.editorMode = btn.dataset.openLabFile.endsWith('/exercise.py') && !IS_STATIC ? 'edit' : 'read';
          loadAndRenderNodeFile(btn.dataset.openLabFile);
        });
      });

      labBar.querySelector('[data-edit-exercise]')?.addEventListener('click', (e) => {
        state.editorMode = 'edit';
        loadAndRenderNodeFile(e.currentTarget.dataset.editExercise);
      });

      const sec6Console = labBar.querySelector('#sec6-lab-console');
      labBar.querySelector('#btn-sec6-run-exercise')?.addEventListener('click', async () => {
        await runNodeLab(stage.id, node.id, 'exercise', sec6Console);
      });
      labBar.querySelector('#btn-sec6-run-bugs')?.addEventListener('click', async () => {
        await runNodeLab(stage.id, node.id, 'bugs', sec6Console);
      });
      labBar.querySelector('#btn-sec6-solution')?.addEventListener('click', () => {
        openSolutionModal(stage.id, node.id);
      });

      labBar.querySelector('#chk-lab-manual')?.addEventListener('change', async (e) => {
        await toggleLabManualVerified(stage.id, node.id, e.target.checked);
      });
    }
  }

  // 4. Mount Closed-Book Feynman / AI Socratic Examiner + self-check pass toggles inside §7 <details>
  const passedSet = new Set((node.quizPassed || []).map(Number));
  const quizDetails = $$('section.lecture-sec[data-sec="7"] details[data-quiz-index]', proseEl);
  if (quizDetails.length) {
    const examinerMountTasks = [];
    quizDetails.forEach((det) => {
      const qIdx = Number(det.dataset.quizIndex);
      const checked = passedSet.has(qIdx);
      if (!IS_PUBLIC_READER) {
        const bar = document.createElement('div');
        bar.className = 'quiz-pass-bar';
        bar.innerHTML = `
          <label class="quiz-pass-toggle">
            <input type="checkbox" data-quiz-pass-idx="${qIdx}" ${checked ? 'checked' : ''} />
            <span>已独立闭卷口述 / 推导过关（计入掌握度 20%）</span>
          </label>
        `;
        det.appendChild(bar);
        bar.querySelector('input')?.addEventListener('change', async (e) => {
          await toggleQuizPassed(stage.id, node.id, qIdx, e.target.checked);
        });
      }
      examinerMountTasks.push({ det, qIdx, checked });
    });

    loadExaminerMod().then(({ mountFeynmanExaminer }) => {
      if (!proseEl.isConnected) return;
      for (const { det, qIdx, checked } of examinerMountTasks) {
        if (!det.isConnected) continue;
        mountFeynmanExaminer(det, {
          nodeTitle: node.title,
          stageId: stage.id,
          nodeId: node.id,
          quizIndex: qIdx,
          alreadyPassed: checked,
          isStatic: IS_STATIC,
          onMarkPassed: IS_PUBLIC_READER
            ? undefined
            : async (idx, passed) => {
                await toggleQuizPassed(stage.id, node.id, idx, passed);
              },
          onGradeRemote: IS_STATIC
            ? undefined
            : async ({ questionText, referenceText, userAnswerText, apiConfig }) => {
                if (!apiConfig?.baseUrl) {
                  throw new Error('请先点击右上角「⚙ AI 考官」配置兼容 OpenAI 的 Base URL（支持本地 Ollama / DeepSeek / OpenAI）。');
                }
                return api('/api/examiner/grade', {
                  method: 'POST',
                  body: JSON.stringify({
                    endpoint: apiConfig.baseUrl,
                    apiKey: apiConfig.apiKey || '',
                    model: apiConfig.model || 'gpt-4o-mini',
                    question: questionText,
                    reference: referenceText,
                    userAnswer: userAnswerText,
                  }),
                });
              },
        });
      }
    });
  }
}

async function toggleQuizPassed(stageId, nodeId, quizIndex, passed) {
  const key = `${stageId}/${nodeId}`;
  if (IS_STATIC) {
    const overrides = readStaticOverrides();
    const cur = new Set(Array.isArray(overrides.quizPassed[key]) ? overrides.quizPassed[key].map(Number) : []);
    if (passed) cur.add(quizIndex);
    else cur.delete(quizIndex);
    overrides.quizPassed[key] = [...cur].sort((a, b) => a - b);
    writeStaticOverrides(overrides);
    state.workspace = applyStaticOverridesToWorkspace(state.baseWorkspace);
    renderSidebar();
    refreshHeroMasteryOnly();
    toast(passed ? '已记录自检题过关（暂存本机）' : '已取消该题过关记录');
    return;
  }
  try {
    const res = await api(`/api/node/${encodeURIComponent(stageId)}/${encodeURIComponent(nodeId)}/quiz`, {
      method: 'POST',
      body: JSON.stringify({ quizIndex, passed }),
    });
    state.workspace = res.workspace;
    renderSidebar();
    refreshHeroMasteryOnly();
    toast(passed ? '已记录自检题过关并同步本地状态' : '已取消该题过关记录');
  } catch (err) {
    toast(err.message);
  }
}

async function toggleLabManualVerified(stageId, nodeId, verified) {
  const key = `${stageId}/${nodeId}`;
  if (IS_STATIC) {
    const overrides = readStaticOverrides();
    if (verified) overrides.labVerified[key] = true;
    else delete overrides.labVerified[key];
    writeStaticOverrides(overrides);
    state.workspace = applyStaticOverridesToWorkspace(state.baseWorkspace);
    renderSidebar();
    refreshHeroMasteryOnly();
    toast(verified ? '已标记 Lab 验收完成（暂存本机）' : '已取消 Lab 手动验收');
    return;
  }
  try {
    const res = await api(`/api/node/${encodeURIComponent(stageId)}/${encodeURIComponent(nodeId)}/lab-verify`, {
      method: 'POST',
      body: JSON.stringify({ verified }),
    });
    state.workspace = res.workspace;
    renderSidebar();
    refreshHeroMasteryOnly();
    toast(verified ? '已记录 Lab 验收完成' : '已取消 Lab 手动验收');
  } catch (err) {
    toast(err.message);
  }
}

function refreshHeroMasteryOnly() {
  const node = getCurrentNode();
  if (!node) return;
  const mastery = node.mastery || computeClientMastery(node);
  const pill = $('#hero-mastery-pill');
  if (pill) pill.textContent = `掌握度 ${mastery.score}% · 清单 ${node.checklist.checked}/${node.checklist.total}`;
  const strip = $('.mastery-strip');
  if (strip) {
    strip.innerHTML = `
      <div class="mastery-strip__bar-wrap">
        <div class="mastery-strip__head">
          <span>量化掌握度证据追踪（推荐验收线 ≥ ${mastery.threshold}%）</span>
          <strong style="color:${mastery.ready ? 'var(--mastered)' : 'var(--learning)'}">${mastery.score}% ${mastery.ready ? '· 已达标' : '· 进行中'}</strong>
        </div>
        <div class="prog-bar"><div class="prog-bar__fill ${mastery.ready ? 'prog-bar__fill--ok' : ''}" style="width:${mastery.score}%"></div></div>
      </div>
      <div class="mastery-pills">
        <span class="m-pill">清单 ${mastery.breakdown.checklist.done}/${mastery.breakdown.checklist.total} (${mastery.breakdown.checklist.score}/${mastery.breakdown.checklist.weight})</span>
        <span class="m-pill">自检 ${mastery.breakdown.quiz.done}/${mastery.breakdown.quiz.total} (${mastery.breakdown.quiz.score}/${mastery.breakdown.quiz.weight})</span>
        <span class="m-pill ${mastery.breakdown.lab.verified ? 'm-pill--ok' : ''}">Lab (${mastery.breakdown.lab.score}/${mastery.breakdown.lab.weight})</span>
        <span class="m-pill">笔记/论文 (${mastery.breakdown.output.score}/${mastery.breakdown.output.weight})</span>
      </div>
    `;
  }
}

function renderDocumentBody(file, { hideH1 = false } = {}) {
  if (state.editorMode === 'read') {
    return `
      <article class="content-surface content-surface--read">
        <div class="prose ${hideH1 ? 'prose--hide-h1' : ''}" id="rendered-prose">${file.html}</div>
      </article>
    `;
  }
  const editOnly = state.editorMode === 'edit' || !file.isMarkdown;
  return `
    <div class="content-surface">
      <div class="split-grid ${editOnly ? 'split-grid--edit-only' : ''}">
        <div class="editor-pane">
          <div class="editor-pane__bar">
            <span>${escapeHtml(file.path)}</span>
            <span>Markdown + KaTeX · Ctrl+S 保存</span>
          </div>
          <textarea class="md-textarea" id="md-editor-input" spellcheck="false">${escapeHtml(state.draftContent)}</textarea>
        </div>
        ${
          editOnly
            ? ''
            : `<div class="preview-pane">
                <div class="prose ${hideH1 ? 'prose--hide-h1' : ''}" id="live-preview-prose">${file.html}</div>
              </div>`
        }
      </div>
    </div>
  `;
}

let previewTimer = 0;

function bindDocumentInteractions(root, file, rerenderFn) {
  $$('[data-mode]', root).forEach((btn) => {
    btn.addEventListener('click', () => {
      state.editorMode = btn.dataset.mode;
      rerenderFn();
    });
  });

  $('#btn-save-file', root)?.addEventListener('click', () => saveCurrentFile(rerenderFn));

  $('#btn-delete-file', root)?.addEventListener('click', async () => {
    if (!window.confirm(`确定删除文件 ${file.path} 吗？此操作无法撤销。`)) return;
    try {
      const data = await api(`/api/file?path=${encodeURIComponent(file.path)}`, { method: 'DELETE' });
      state.workspace = data.workspace;
      state.dirty = false;
      toast('已删除笔记');
      renderSidebar();
      if (state.view === 'node') {
        const node = getCurrentNode();
        await loadAndRenderNodeFile(node.indexPath);
      } else if (state.view === 'inbox') {
        await renderInboxView(state.workspace.inbox.notes[0]?.path || 'inbox/README.md');
      } else if (state.view === 'library') {
        await renderLibraryView('matrix');
      }
    } catch (err) {
      toast(err.message);
    }
  });

  const textarea = $('#md-editor-input', root);
  if (textarea) {
    textarea.addEventListener('input', () => {
      state.draftContent = textarea.value;
      state.dirty = state.draftContent !== file.content;
      const badge = $('#dirty-badge', root);
      if (badge) badge.hidden = !state.dirty;

      if (state.editorMode === 'split' && file.isMarkdown) {
        clearTimeout(previewTimer);
        previewTimer = setTimeout(async () => {
          try {
            const { html } = await api('/api/render', {
              method: 'POST',
              body: JSON.stringify({ path: file.path, content: state.draftContent }),
            });
            const previewEl = $('#live-preview-prose', root);
            if (previewEl) {
              previewEl.innerHTML = html;
              await renderMermaidDiagrams(previewEl);
            }
          } catch {
            // ignore transient preview error
          }
        }, 160);
      }
    });
  }

  // Interactive task checkboxes in reading mode
  const prose = $('#rendered-prose', root);
  if (prose) {
    renderMermaidDiagrams(prose);
    bindProseHandlers(prose, file, rerenderFn);
  }
  const preview = $('#live-preview-prose', root);
  if (preview) {
    renderMermaidDiagrams(preview);
  }
}

function bindProseHandlers(proseEl, file, rerenderFn) {
  if (IS_PUBLIC_READER) {
    $$('.studio-task-checkbox, .studio-paper-checkbox', proseEl).forEach((box) => {
      box.disabled = true;
      box.checked = false;
    });
  } else if (IS_STATIC) {
    const { checkboxes } = readStaticOverrides();
    const saved = checkboxes[file.path];
    if (saved) {
      $$('.studio-task-checkbox', proseEl).forEach((box) => {
        const key = String(box.dataset.checkboxIndex);
        if (key in saved) box.checked = Boolean(saved[key]);
      });
      $$('.studio-paper-checkbox', proseEl).forEach((box) => {
        const key = String(box.dataset.paperCheckboxIndex);
        if (key in saved) box.checked = Boolean(saved[key]);
      });
    }
  }

  if (!IS_PUBLIC_READER) {
    $$('.studio-task-checkbox', proseEl).forEach((box) => {
    box.addEventListener('change', async () => {
      const idx = Number(box.dataset.checkboxIndex);
      if (IS_STATIC) {
        const overrides = readStaticOverrides();
        if (!overrides.checkboxes[file.path]) {
          overrides.checkboxes[file.path] = {};
          $$('.studio-task-checkbox', proseEl).forEach((b) => {
            overrides.checkboxes[file.path][String(b.dataset.checkboxIndex)] = b.checked;
          });
        }
        overrides.checkboxes[file.path][String(idx)] = box.checked;
        writeStaticOverrides(overrides);
        state.workspace = applyStaticOverridesToWorkspace(state.baseWorkspace);
        renderSidebar();
        refreshHeroMasteryOnly();
        return;
      }
      try {
        const res = await api('/api/file/checkbox', {
          method: 'POST',
          body: JSON.stringify({ path: file.path, index: idx, checked: box.checked, kind: 'task' }),
        });
        state.workspace = res.workspace;
        state.activeFile = res.file;
        state.draftContent = res.file.content;
        renderSidebar();
        rerenderFn();
      } catch (err) {
        box.checked = !box.checked;
        toast(err.message);
      }
    });
  });

  $$('.studio-paper-checkbox', proseEl).forEach((box) => {
    box.addEventListener('change', async () => {
      const idx = Number(box.dataset.paperCheckboxIndex);
      try {
        await togglePaperCheckboxByIndex(idx, box.checked);
        const ws = state.workspace;
        const kicker = $('#library-kicker');
        if (kicker) {
          kicker.textContent = `UNIFIED FUSION INDEX · ${ws.totals.fusedResources || 0} 项开源资源 · ${ws.papers.checklist.checked}/${ws.papers.checklist.total} 论文已读`;
        }
        const rawTab = $('[data-open-library="papers/README.md"]');
        if (rawTab) {
          rawTab.textContent = `论文总目原文 (${ws.papers.checklist.checked}/${ws.papers.checklist.total})`;
        }
      } catch (err) {
        box.checked = !box.checked;
        toast(err.message);
      }
    });
  });
  }

  $$('[data-workspace-href]', proseEl).forEach((link) => {
    link.addEventListener('click', (e) => {
      e.preventDefault();
      if (!confirmLeaveDirty()) return;
      openWorkspaceFile(link.dataset.workspaceHref);
    });
  });

  $$('[data-copy-code]', proseEl).forEach((btn) => {
    btn.addEventListener('click', async () => {
      const code = btn.closest('.code-card')?.querySelector('code')?.textContent || '';
      try {
        await navigator.clipboard.writeText(code);
        btn.textContent = '已复制';
        setTimeout(() => {
          btn.textContent = '复制';
        }, 1200);
      } catch {
        toast('复制失败');
      }
    });
  });
}

async function saveCurrentFile(rerenderFn) {
  if (!state.activeFile) return;
  try {
    const res = await api('/api/file', {
      method: 'PUT',
      body: JSON.stringify({ path: state.activeFile.path, content: state.draftContent }),
    });
    state.workspace = res.workspace;
    state.activeFile = res.file;
    state.draftContent = res.file.content;
    state.dirty = false;
    renderSidebar();
    toast('已保存到本地文件');
    if (rerenderFn) rerenderFn();
  } catch (err) {
    toast(err.message);
  }
}

/* Status Change & Quantified Mastery Deliverable Gate */
function handleStatusClick(stageId, node, nextStatus) {
  if (node.rawStatus === nextStatus) return;
  if (nextStatus === 'mastered') {
    state.pendingMastered = { stageId, nodeId: node.id };
    const m = node.mastery || computeClientMastery(node);
    const b = m.breakdown;
    $('#gate-deliverable').textContent = node.deliverable;
    $('#gate-score-card').innerHTML = `
      <div class="prog-row">
        <span>综合掌握度评分（推荐达标线 ≥ ${m.threshold}%）</span>
        <strong style="color:${m.ready ? 'var(--mastered)' : 'var(--learning)'};font-size:16px">${m.score}%</strong>
      </div>
      <div class="prog-bar"><div class="prog-bar__fill ${m.ready ? 'prog-bar__fill--ok' : ''}" style="width:${m.score}%"></div></div>
    `;
    const items = [
      {
        ok: b.checklist.done >= Math.ceil(b.checklist.total * 0.8),
        title: `知识掌握清单 (${b.checklist.done}/${b.checklist.total})`,
        score: `${b.checklist.score} / ${b.checklist.weight} 分`,
      },
      {
        ok: b.quiz.total === 0 || b.quiz.done >= Math.ceil(b.quiz.total * 0.6),
        title: `闭卷过关自检题 (${b.quiz.done}/${b.quiz.total})`,
        score: `${b.quiz.score} / ${b.quiz.weight} 分`,
      },
      {
        ok: b.lab.verified,
        title: `动手 Lab 实证 · ${b.lab.summary}`,
        score: `${b.lab.score} / ${b.lab.weight} 分`,
      },
      {
        ok: b.output.score >= 8,
        title: `笔记沉淀与论文精读 · ${b.output.summary}`,
        score: `${b.output.score} / ${b.output.weight} 分`,
      },
    ];
    $('#gate-rubric-list').innerHTML = items
      .map(
        (it) => `
        <div class="gate-rubric-item ${it.ok ? 'is-ok' : 'is-warn'}">
          <span>${it.ok ? '✓' : '○'} ${escapeHtml(it.title)}</span>
          <strong>${escapeHtml(it.score)}</strong>
        </div>`
      )
      .join('');

    $('#gate-checklist-summary').innerHTML = m.ready
      ? `<span style="color:var(--mastered);font-weight:600">✓ 已达到推荐掌握度门槛，确认后将解锁所有后续（含跨阶段）依赖节点。</span>`
      : `<span style="color:var(--learning)">尚未达到推荐验收条件（缺少：${escapeHtml(m.missing.join('；'))}）。建议补齐后再点亮 mastered。</span>`;

    const overrideWrap = $('#gate-override-wrap');
    const overrideChk = $('#gate-override-check');
    const confirmBtn = $('#confirm-mastered-btn');
    if (overrideWrap && overrideChk && confirmBtn) {
      overrideChk.checked = false;
      overrideWrap.hidden = m.ready;
      confirmBtn.disabled = !m.ready;
    }
    $('#mastered-modal').hidden = false;
    return;
  }
  commitNodeStatus(stageId, node.id, nextStatus);
}

/* Progress Sync Export / Import (Local <-> GitHub Pages Static) */
function openSyncModal() {
  const desc = $('#sync-mode-desc');
  if (desc) {
    desc.textContent = IS_STATIC
      ? '当前为 GitHub Pages 在线版：导出的 JSON 可导入本地 Studio 直接写回 Markdown 与 PROGRESS.md；也可导入本地导出的进度覆盖本机浏览器。'
      : '当前为本地读写版：导出 JSON 可带到在线站继续学习；导入在线站导出的 JSON 将直接同步写回本地 Markdown 文件、PROGRESS.md 与自检记录。';
  }
  $('#sync-json-input').value = '';
  $('#sync-modal').hidden = false;
}

async function handleExportSync() {
  let payload;
  if (IS_STATIC) {
    const ov = readStaticOverrides();
    payload = {
      schema: 'ai-infra-studio-progress-v3',
      exportedAt: new Date().toISOString(),
      source: 'github-pages-static',
      statuses: ov.statuses,
      checkboxes: ov.checkboxes,
      quizPassed: ov.quizPassed,
      labVerified: ov.labVerified,
      fsrs: ov.fsrs,
      drillStats: ov.drillStats,
      publicCompleted: ov.publicCompleted || {},
    };
  } else {
    payload = await api('/api/sync/export');
  }
  const text = JSON.stringify(payload, null, 2);
  $('#sync-json-input').value = text;
  const blob = new Blob([text], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `ai-infra-progress-${new Date().toISOString().slice(0, 10)}.json`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
  toast('已导出学习进度快照 JSON');
}

async function handleImportSync() {
  const raw = $('#sync-json-input').value.trim();
  if (!raw) {
    toast('请先选择 JSON 文件或粘贴快照内容');
    return;
  }
  let parsed;
  try {
    parsed = JSON.parse(raw);
  } catch {
    toast('JSON 格式无效，请检查内容');
    return;
  }

  if (IS_STATIC) {
    const cur = readStaticOverrides();
    const merged = {
      statuses: { ...cur.statuses, ...(parsed.statuses || {}) },
      checkboxes: { ...cur.checkboxes, ...(parsed.checkboxes || {}) },
      quizPassed: { ...cur.quizPassed, ...(parsed.quizPassed || {}) },
      labVerified: { ...cur.labVerified, ...(parsed.labVerified || {}) },
      fsrs: parsed.fsrs && typeof parsed.fsrs === 'object'
        ? {
            cards: { ...(cur.fsrs?.cards || {}), ...(parsed.fsrs.cards || {}) },
            reviewedToday: Number(parsed.fsrs.reviewedToday ?? cur.fsrs?.reviewedToday ?? 0),
            lastDay: String(parsed.fsrs.lastDay || cur.fsrs?.lastDay || ''),
          }
        : cur.fsrs,
      drillStats: parsed.drillStats && typeof parsed.drillStats === 'object' ? { ...cur.drillStats, ...parsed.drillStats } : cur.drillStats,
      pyodideDrafts: cur.pyodideDrafts || {},
      publicCompleted: { ...(cur.publicCompleted || {}), ...(parsed.publicCompleted || {}) },
    };
    writeStaticOverrides(merged);
    state.fsrsState = merged.fsrs;
    state.drillStats = merged.drillStats;
    state.workspace = applyStaticOverridesToWorkspace(state.baseWorkspace);
    $('#sync-modal').hidden = true;
    renderSidebar();
    rerenderCurrentView();
    toast('已导入进度快照并应用到本机浏览器');
    return;
  }

  try {
    const res = await api('/api/sync/import', {
      method: 'POST',
      body: JSON.stringify(parsed),
    });
    state.workspace = res.workspace;
    if (res.workspace?.fsrs) state.fsrsState = res.workspace.fsrs;
    if (res.workspace?.drillStats) state.drillStats = res.workspace.drillStats;
    $('#sync-modal').hidden = true;
    renderSidebar();
    rerenderCurrentView();
    toast(`已同步到本地磁盘（更新 ${res.appliedStatuses} 个状态、${res.appliedCheckboxes} 项勾选）`);
  } catch (err) {
    toast(err.message);
  }
}

async function rerenderCurrentView() {
  if (state.view === 'home') renderHomeView();
  else if (state.view === 'global-dag') renderGlobalDagView();
  else if (state.view === 'fsrs') renderFsrsPageView();
  else if (state.view === 'drills') renderDrillsPageView();
  else if (state.view === 'stage') renderStageView();
  else if (state.view === 'node' && state.activeFilePath) await loadAndRenderNodeFile(state.activeFilePath);
  else if (state.view === 'library') await renderLibraryView(state.libraryTab || 'matrix');
  else if (state.view === 'overview') await renderOverviewView(state.overviewTab || 'progress');
}

async function commitNodeStatus(stageId, nodeId, nextStatus) {
  if (IS_STATIC) {
    const overrides = readStaticOverrides();
    overrides.statuses[`${stageId}/${nodeId}`] = nextStatus;
    writeStaticOverrides(overrides);
    state.workspace = applyStaticOverridesToWorkspace(state.baseWorkspace);
    renderSidebar();
    renderNodeWorkspace();
    toast(`已标记为「${STATUS_TEXT[nextStatus]}」（暂存本机浏览器）`);
    return;
  }
  try {
    const res = await api(`/api/node/${encodeURIComponent(stageId)}/${encodeURIComponent(nodeId)}/status`, {
      method: 'POST',
      body: JSON.stringify({ status: nextStatus }),
    });
    state.workspace = res.workspace;
    if (state.activeFile && state.activeFile.path === `${stageId}/${nodeId}/index.md`) {
      state.activeFile = res.file;
      state.draftContent = res.file.content;
      state.dirty = false;
    }
    renderSidebar();
    renderNodeWorkspace();
    toast(`已更新为「${STATUS_TEXT[nextStatus]}」，并同步 PROGRESS.md`);
  } catch (err) {
    toast(err.message);
  }
}

/* View C: Unified Overview (Progress + Roadmap + Publish Guide) */
async function renderOverviewView(tab = 'progress') {
  if (IS_PUBLIC_READER) tab = 'roadmap';
  state.overviewTab = tab;
  const fileMap = {
    progress: 'PROGRESS.md',
    roadmap: 'ROADMAP.md',
    publish: 'templates/publish-to-site.md',
  };
  const targetPath = fileMap[tab] || 'ROADMAP.md';
  const file = await fetchFile(targetPath);
  state.activeFile = file;
  state.activeFilePath = file.path;
  state.draftContent = file.content;
  state.dirty = false;

  const ws = state.workspace;
  const workspace = $('#workspace');
  const titleMap = {
    progress: {
      kicker: 'STUDY OVERVIEW · PROGRESS.md',
      heading: '全局学习总览与路线',
      sub: `一处掌握 ${ws.stages.length} 阶段 ${ws.totals.nodes} 节点推进进度、全量路线拓扑与展示站单向蒸馏规范。`,
    },
    roadmap: {
      kicker: 'CURRICULUM TOPOLOGY · ROADMAP.md',
      heading: 'AI × Agent Infra 双轨总路线图',
      sub: `${ws.stages.length} 阶段 ${ws.totals.nodes} 个知识节点的宏观拓扑、前置依赖与核心实战目标总表。`,
    },
    publish: {
      kicker: 'DISTILLATION SPEC · templates/publish-to-site.md',
      heading: '展示站单向蒸馏规范',
      sub: '将学透验收过的节点精华按同构契约蒸馏到对外主页的操作清单。',
    },
  }[tab] || { kicker: '', heading: '全局路线图', sub: '' };

  workspace.innerHTML = `
    <div class="page-container">
      <header class="stage-head">
        <div>
          <div class="stage-kicker">${escapeHtml(titleMap.kicker)}</div>
          <h1 class="stage-title">${escapeHtml(titleMap.heading)}</h1>
          <p class="stage-sub">${escapeHtml(titleMap.sub)}</p>
        </div>
        <div class="editor-tools">
          <span class="dirty-badge" id="dirty-badge" hidden>● 未保存</span>
          ${
            file.editable
              ? `<div class="segmented">
                  <button type="button" data-mode="read" class="${state.editorMode === 'read' ? 'is-active' : ''}">精读</button>
                  <button type="button" data-mode="split" class="${state.editorMode === 'split' ? 'is-active' : ''}">分屏编辑</button>
                </div>`
              : ''
          }
          ${state.editorMode !== 'read' && file.editable ? `<button type="button" class="btn btn--primary btn--sm" id="btn-save-file">保存</button>` : ''}
        </div>
      </header>

      ${
        IS_PUBLIC_READER
          ? ''
          : `<div class="workspace-bar" style="margin-top:16px">
              <div class="tab-strip">
                <button type="button" class="doc-tab ${tab === 'progress' ? 'is-active' : ''}" data-overview-tab="progress">
                  进度总览与日志
                </button>
                <button type="button" class="doc-tab ${tab === 'roadmap' ? 'is-active' : ''}" data-overview-tab="roadmap">
                  六阶段总路线图
                </button>
                <button type="button" class="doc-tab ${tab === 'publish' ? 'is-active' : ''}" data-overview-tab="publish">
                  展示站蒸馏规范
                </button>
              </div>
            </div>`
      }

      ${
        tab === 'progress'
          ? `
            <div class="stats-grid">
              <div class="stat-card">
                <div class="stat-card__label">已掌握节点</div>
                <div class="stat-card__val" style="color:var(--mastered)">${ws.totals.mastered} / ${ws.totals.nodes}</div>
              </div>
              <div class="stat-card">
                <div class="stat-card__label">正在学习 / 已解锁</div>
                <div class="stat-card__val" style="color:var(--learning)">${ws.totals.learning} / ${ws.totals.unlocked}</div>
              </div>
              <div class="stat-card">
                <div class="stat-card__label">知识清单完成</div>
                <div class="stat-card__val">${ws.totals.checklistDone} / ${ws.totals.checklistTotal}</div>
              </div>
              <div class="stat-card">
                <div class="stat-card__label">已融通资源 · 论文已读</div>
                <div class="stat-card__val">${ws.totals.fusedResources || 0} 源 · ${ws.papers.checklist.checked}/${ws.papers.checklist.total}</div>
              </div>
            </div>

            <div class="stage-summary-grid">
              ${ws.stages
                .map((st) => {
                  const sp = st.summary.totalNodes ? Math.round((st.summary.counts.mastered / st.summary.totalNodes) * 100) : 0;
                  const f = st.fusion || { resourceCount: 0, paperCount: 0, papersDone: 0 };
                  return `
                    <button type="button" class="stage-summary-card" data-jump-stage="${st.id}">
                      <div class="prog-row">
                        <span style="font-family:var(--mono);color:var(--accent)">${escapeHtml(st.shortLabel)}</span>
                        <strong>${st.summary.counts.mastered}/${st.summary.totalNodes} (${sp}%)</strong>
                      </div>
                      <div style="font-weight:650;margin-bottom:8px">${escapeHtml(st.title)}</div>
                      <div class="prog-bar"><div class="prog-bar__fill" style="width:${sp}%"></div></div>
                      <div class="prog-stats">
                        <span>清单 ${st.summary.checklistDone}/${st.summary.checklistTotal}</span>
                        <span>${f.resourceCount} 源</span>
                        ${f.paperCount ? `<span>论文 ${f.papersDone}/${f.paperCount}</span>` : `<span>笔记 ${st.summary.totalNotes}</span>`}
                      </div>
                    </button>
                  `;
                })
                .join('')}
            </div>

            ${
              IS_STATIC
                ? ''
                : `<form class="log-composer" id="log-composer-form">
                    <h3>+ 记一条今日学习日志（自动倒序追加进 PROGRESS.md）</h3>
                    <div class="log-composer__row">
                      <input type="text" class="input-ctrl" id="log-title" placeholder="主题，例如：完成 F01 asyncio 并发调度器 Lab" required />
                      <button type="submit" class="btn btn--primary">写入日志</button>
                    </div>
                    <textarea class="input-ctrl" id="log-body" rows="3" placeholder="每行一条要点：做了什么 / 搞懂了什么 / 下一步卡点…" required></textarea>
                  </form>`
            }
          `
          : ''
      }

      ${renderDocumentBody(file)}
    </div>
  `;

  $$('[data-overview-tab]', workspace).forEach((btn) => {
    btn.addEventListener('click', () => {
      if (btn.dataset.overviewTab === tab) return;
      if (!confirmLeaveDirty()) return;
      state.editorMode = 'read';
      renderOverviewView(btn.dataset.overviewTab);
    });
  });

  $$('[data-jump-stage]', workspace).forEach((btn) => {
    btn.addEventListener('click', () => navigateToStage(btn.dataset.jumpStage));
  });

  $('#log-composer-form', workspace)?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const title = $('#log-title').value.trim();
    const body = $('#log-body').value.trim();
    if (!title || !body) return;
    try {
      const res = await api('/api/progress/log', {
        method: 'POST',
        body: JSON.stringify({ title, body }),
      });
      state.activeFile = res.file;
      state.draftContent = res.file.content;
      toast('已追加到学习日志');
      renderOverviewView('progress');
    } catch (err) {
      toast(err.message);
    }
  });

  bindDocumentInteractions(workspace, file, () => renderOverviewView(tab));
}

/* View D: Unified Fusion Library (Books + Courses + Repos + 35 Papers + Paper Notes) */
function renderLibraryMatrixHtml() {
  const ws = state.workspace;
  const fusion = ws.fusion || { resources: [], papers: [], nodeLookup: {} };
  const nodeLookup = fusion.nodeLookup || {};
  const q = state.libraryQuery.trim().toLowerCase();
  const stageFilter = state.libraryStageFilter;
  const typeFilter = state.libraryTypeFilter;

  const matchesStage = (nodeIds) => {
    if (stageFilter === 'all') return true;
    return (nodeIds || []).some((id) => nodeLookup[id]?.stageId === stageFilter);
  };

  const renderNodePills = (nodeIds) =>
    (nodeIds || [])
      .map((nid) => {
        const meta = nodeLookup[nid];
        if (!meta) return '';
        return `
          <button type="button" class="node-pill-btn" data-matrix-jump="${escapeHtml(meta.stageId)}/${escapeHtml(nid)}">
            <small>${escapeHtml(meta.stageShortLabel)}</small>
            <span>${escapeHtml(meta.title)}</span>
            <small>§4 →</small>
          </button>`;
      })
      .join('');

  const showPapers = typeFilter === 'all' || typeFilter === 'papers' || typeFilter === 'papers-unread';
  const showResources = typeFilter === 'all' || typeFilter === 'books-courses' || typeFilter === 'repos';
  const showAbsorptions = typeFilter === 'all' || typeFilter === 'absorptions';

  const filteredAbsorptions = showAbsorptions
    ? (state.repoAbsorptions || []).filter((repo) => {
        if (!matchesStage(repo.nodeIds)) return false;
        if (!q) return true;
        const nodeText = (repo.nodeIds || []).map((id) => `${id} ${nodeLookup[id]?.title || ''}`).join(' ');
        const tourText = Array.isArray(repo.codeTour) ? repo.codeTour.join(' ') : '';
        return `${repo.repo} ${repo.category} ${tourText} ${repo.benchmarkClaim} ${repo.tradeoffCard} ${nodeText}`.toLowerCase().includes(q);
      })
    : [];

  const filteredPapers = showPapers
    ? fusion.papers.filter((p) => {
        if (typeFilter === 'papers-unread' && p.checked) return false;
        if (!matchesStage(p.nodeIds)) return false;
        if (!q) return true;
        const nodeText = p.nodeIds.map((id) => `${id} ${nodeLookup[id]?.title || ''}`).join(' ');
        return `${p.shortTitle} ${p.fullTitle} ${p.venue} ${p.repro} ${nodeText}`.toLowerCase().includes(q);
      })
    : [];

  const filteredResources = showResources
    ? fusion.resources.filter((r) => {
        const isBookOrCourse = r.kind === 'book' || r.kind === 'course';
        if (typeFilter === 'books-courses' && !isBookOrCourse) return false;
        if (typeFilter === 'repos' && isBookOrCourse) return false;
        if (!matchesStage(r.nodeIds)) return false;
        if (!q) return true;
        const nodeText = r.nodeIds.map((id) => `${id} ${nodeLookup[id]?.title || ''}`).join(' ');
        return `${r.title} ${r.summary} ${r.kindLabel} ${r.subCategory} ${nodeText}`.toLowerCase().includes(q);
      })
    : [];

  if (!filteredAbsorptions.length && !filteredPapers.length && !filteredResources.length) {
    return `<div class="content-surface content-surface--read"><div class="search-empty">当前筛选条件下无匹配资源，试试清空关键词或切换阶段筛选。</div></div>`;
  }

  let html = '';

  if (filteredAbsorptions.length) {
    html += `
      <div class="library-section-title">
        <span>⚡ GitHub 顶流项目源码四件套深度吸收（导读 · 剥壳 Kata · 压测主张 · 设计取舍）</span>
        <span class="fusion-summary__meta">显示 ${filteredAbsorptions.length} / ${(state.repoAbsorptions || []).length} 份源码四件套</span>
      </div>
      <div class="repo-absorb-grid" style="margin-bottom:22px">
        ${filteredAbsorptions
          .map((repo) => renderRepoAbsorptionCardHtml(repo, { showNodePills: true, nodeLookup }))
          .join('')}
      </div>`;
  }

  if (filteredResources.length) {
    html += `
      <div class="library-section-title">
        <span>开源书 · 名校公开课 · 标杆源码仓库</span>
        <span class="fusion-summary__meta">显示 ${filteredResources.length} / ${fusion.resources.length} 项（均已深度融通进对应节点 §4）</span>
      </div>
      <div class="library-matrix">
        ${filteredResources
          .map(
            (r) => `
          <div class="library-card">
            <div class="library-card__head">
              <div class="library-card__badges">
                <span class="fusion-kind-badge fusion-kind-badge--${escapeHtml(r.kind)}">${escapeHtml(r.subCategory || r.kindLabel)}</span>
                ${r.badge ? `<span class="fusion-kind-badge">${escapeHtml(r.badge)}</span>` : ''}
              </div>
              ${
                r.links.length
                  ? `<a class="fusion-ext-link" href="${escapeHtml(r.links[0].url)}" target="_blank" rel="noopener noreferrer">原仓库 ↗</a>`
                  : ''
              }
            </div>
            <div class="library-card__title">${escapeHtml(r.title)}</div>
            <div class="library-card__desc">${escapeHtml(r.summary)}</div>
            <div class="library-card__nodes">${renderNodePills(r.nodeIds)}</div>
          </div>`
          )
          .join('')}
      </div>`;
  }

  if (filteredPapers.length) {
    html += `
      <div class="library-section-title">
        <span>${IS_PUBLIC_READER ? '核心与前沿论文' : '核心与前沿论文（原地勾选进度）'}</span>
        <span class="fusion-summary__meta">显示 ${filteredPapers.length} / ${fusion.papers.length} 篇${IS_PUBLIC_READER ? '' : `（已读 ${ws.papers.checklist.checked}/${ws.papers.checklist.total}）`}</span>
      </div>
      <div class="library-matrix">
        ${filteredPapers
          .map(
            (p) => `
          <div class="library-card ${!IS_PUBLIC_READER && p.checked ? 'library-card--checked' : ''}" data-matrix-paper-card="${p.paperIndex}">
            <div class="library-card__head">
              <div class="library-card__badges">
                ${
                  IS_PUBLIC_READER
                    ? ''
                    : `<label class="paper-check-label" title="标记为已读">
                        <input type="checkbox" class="studio-paper-checkbox" data-matrix-paper-idx="${p.paperIndex}" ${p.checked ? 'checked' : ''} />
                      </label>`
                }
                <span class="fusion-kind-badge fusion-kind-badge--${p.priority === 'P0' ? 'p0' : 'p1'}">${escapeHtml(p.priority)}</span>
                <span class="fusion-kind-badge">${escapeHtml(p.venue)}</span>
              </div>
              ${
                p.links.length
                  ? `<a class="fusion-ext-link" href="${escapeHtml(p.links[0].url)}" target="_blank" rel="noopener noreferrer">官方库 ↗</a>`
                  : ''
              }
            </div>
            <div class="library-card__title">${escapeHtml(p.shortTitle)}</div>
            <div class="library-card__desc">${escapeHtml(p.repro)}</div>
            <div class="library-card__nodes">${renderNodePills(p.nodeIds)}</div>
          </div>`
          )
          .join('')}
      </div>`;
  }

  return html;
}

function bindLibraryMatrixHandlers(container) {
  $$('[data-matrix-jump]', container).forEach((btn) => {
    btn.addEventListener('click', () => {
      const [stageId, nodeId] = btn.dataset.matrixJump.split('/');
      if (stageId && nodeId) {
        navigateToNode(stageId, nodeId, null, 'read', { scrollTo: 'sec-4' });
      }
    });
  });

  $$('[data-jump-kata]', container).forEach((btn) => {
    btn.addEventListener('click', () => {
      const kataPath = btn.dataset.jumpKata;
      if (kataPath) openWorkspaceFile(kataPath, IS_STATIC ? 'read' : 'edit');
    });
  });

  $$('[data-matrix-paper-idx]', container).forEach((box) => {
    box.addEventListener('change', async () => {
      const idx = Number(box.dataset.matrixPaperIdx);
      try {
        await togglePaperCheckboxByIndex(idx, box.checked);
        const card = box.closest('.library-card');
        if (card) card.classList.toggle('library-card--checked', box.checked);
        const ws = state.workspace;
        const kicker = $('#library-kicker');
        if (kicker) {
          kicker.textContent = `UNIFIED FUSION INDEX · ${ws.totals.fusedResources || 0} 项开源资源 · ${ws.papers.checklist.checked}/${ws.papers.checklist.total} 论文已读`;
        }
      } catch (err) {
        box.checked = !box.checked;
        toast(err.message);
      }
    });
  });
}

async function renderLibraryView(tab = 'matrix') {
  state.libraryTab = tab;
  const ws = state.workspace;
  const workspace = $('#workspace');
  const isMatrix = tab === 'matrix';

  let file = null;
  if (!isMatrix) {
    file = await fetchFile(tab);
    state.activeFile = file;
    state.activeFilePath = file.path;
    state.draftContent = file.content;
    state.dirty = false;
  } else {
    state.activeFile = null;
    state.activeFilePath = null;
    state.dirty = false;
  }

  workspace.innerHTML = `
    <div class="page-container ${!isMatrix && state.editorMode === 'split' ? 'page-container--split' : ''}">
      <header class="stage-head">
        <div>
          <div class="stage-kicker" id="library-kicker">UNIFIED FUSION INDEX · ${ws.totals.fusedResources || 0} 项开源资源 · ${
            IS_PUBLIC_READER ? `${ws.papers.checklist.total} 篇核心论文` : `${ws.papers.checklist.checked}/${ws.papers.checklist.total} 论文已读`
          }</div>
          <h1 class="stage-title">融通总索引（书 · 课 · 源码四件套 · 论文）</h1>
          <p class="stage-sub">所有开源书、公开课、36+ 顶级开源仓库四件套与 ${ws.papers.checklist.total} 篇顶会论文均已拆解织入 ${ws.totals.nodes} 个学习节点；点任意胶囊即可直达对应 §4 精讲或 Kata。</p>
        </div>
        <div class="stage-actions">
          ${IS_STATIC ? '' : '<button type="button" class="btn btn--primary btn--sm" id="btn-new-paper">+ 新建论文精读</button>'}
          ${
            !isMatrix && file
              ? `<span class="dirty-badge" id="dirty-badge" hidden>● 未保存</span>
                ${
                  file.editable
                    ? `<div class="segmented">
                        <button type="button" data-mode="read" class="${state.editorMode === 'read' ? 'is-active' : ''}">精读</button>
                        <button type="button" data-mode="split" class="${state.editorMode === 'split' ? 'is-active' : ''}">分屏编辑</button>
                      </div>`
                    : ''
                }
                ${state.editorMode !== 'read' && file.editable ? `<button type="button" class="btn btn--primary btn--sm" id="btn-save-file">保存</button>` : ''}
                ${file.deletable ? `<button type="button" class="btn btn--danger btn--sm" id="btn-delete-file">删除</button>` : ''}`
              : ''
          }
        </div>
      </header>

      <div class="workspace-bar" style="margin-top:16px">
        <div class="tab-strip">
          <button type="button" class="doc-tab ${isMatrix ? 'is-active' : ''}" data-open-library="matrix">
            ✦ 融通交互矩阵
          </button>
          <button type="button" class="doc-tab ${tab === 'papers/README.md' ? 'is-active' : ''}" data-open-library="papers/README.md">
            论文总目原文 (${IS_PUBLIC_READER ? `${ws.papers.checklist.total} 篇` : `${ws.papers.checklist.checked}/${ws.papers.checklist.total}`})
          </button>
          <button type="button" class="doc-tab ${tab === 'GITHUB_RESOURCES.md' ? 'is-active' : ''}" data-open-library="GITHUB_RESOURCES.md">
            GitHub 总库原文
          </button>
          ${ws.papers.notes
            .map(
              (n) => `
            <button type="button" class="doc-tab ${tab === n.path ? 'is-active' : ''}" data-open-library="${escapeHtml(n.path)}">
              ${escapeHtml(n.title)}
            </button>`
            )
            .join('')}
        </div>
      </div>

      ${
        isMatrix
          ? `
            <div class="library-toolbar">
              <div class="library-filter-row">
                <span class="quick-strip__label">按阶段：</span>
                <button type="button" class="filter-pill ${state.libraryStageFilter === 'all' ? 'is-active' : ''}" data-lib-stage="all">全部阶段</button>
                ${ws.stages
                  .map(
                    (st) =>
                      `<button type="button" class="filter-pill ${state.libraryStageFilter === st.id ? 'is-active' : ''}" data-lib-stage="${st.id}">${escapeHtml(st.shortLabel)} · ${escapeHtml(st.title)}</button>`
                  )
                  .join('')}
              </div>
              <div class="library-filter-row">
                <span class="quick-strip__label">按类型：</span>
                ${[
                  ['all', '全部'],
                  ['absorptions', '⚡ 源码四件套'],
                  ['books-courses', '开源书与公开课'],
                  ['repos', '标杆源码与工具'],
                  ['papers', '全部论文'],
                  ...(IS_PUBLIC_READER ? [] : [['papers-unread', '未读论文']]),
                ]
                  .map(
                    ([val, label]) =>
                      `<button type="button" class="filter-pill ${state.libraryTypeFilter === val ? 'is-active' : ''}" data-lib-type="${val}">${label}</button>`
                  )
                  .join('')}
                <input
                  type="text"
                  class="library-filter-input"
                  id="library-search-input"
                  value="${escapeHtml(state.libraryQuery)}"
                  placeholder="快速过滤书名、仓库、论文或节点（如 CS336、nano-vllm、Firecracker）…"
                />
              </div>
            </div>
            <div id="library-matrix-content">${renderLibraryMatrixHtml()}</div>
          `
          : `<div>${renderDocumentBody(file)}</div>`
      }
    </div>
  `;

  $$('[data-open-library]', workspace).forEach((btn) => {
    btn.addEventListener('click', () => {
      if (btn.dataset.openLibrary === tab) return;
      if (!confirmLeaveDirty()) return;
      state.editorMode = 'read';
      renderLibraryView(btn.dataset.openLibrary);
    });
  });

  $('#btn-new-paper', workspace)?.addEventListener('click', () => {
    openCreateNoteModal({
      scope: 'paper',
      heading: '新建论文精读笔记',
      defaultTemplate: 'paper',
    });
  });

  if (isMatrix) {
    const matrixEl = $('#library-matrix-content', workspace);
    bindLibraryMatrixHandlers(matrixEl);

    const refreshMatrixOnly = () => {
      matrixEl.innerHTML = renderLibraryMatrixHtml();
      bindLibraryMatrixHandlers(matrixEl);
    };

    $$('[data-lib-stage]', workspace).forEach((btn) => {
      btn.addEventListener('click', () => {
        state.libraryStageFilter = btn.dataset.libStage;
        $$('[data-lib-stage]', workspace).forEach((b) =>
          b.classList.toggle('is-active', b.dataset.libStage === state.libraryStageFilter)
        );
        refreshMatrixOnly();
      });
    });

    $$('[data-lib-type]', workspace).forEach((btn) => {
      btn.addEventListener('click', () => {
        state.libraryTypeFilter = btn.dataset.libType;
        $$('[data-lib-type]', workspace).forEach((b) =>
          b.classList.toggle('is-active', b.dataset.libType === state.libraryTypeFilter)
        );
        refreshMatrixOnly();
      });
    });

    $('#library-search-input', workspace)?.addEventListener('input', (e) => {
      state.libraryQuery = e.target.value;
      refreshMatrixOnly();
    });
  } else if (file) {
    bindDocumentInteractions(workspace, file, () => renderLibraryView(file.path));
  }
}

/* View E: Inbox Scratchpad */
async function renderInboxView(filePath) {
  const file = await fetchFile(filePath);
  state.activeFile = file;
  state.activeFilePath = file.path;
  state.draftContent = file.content;
  state.dirty = false;

  const ws = state.workspace;
  const workspace = $('#workspace');
  workspace.innerHTML = `
    <div class="page-container page-container--split">
      <header class="stage-head">
        <div>
          <div class="stage-kicker">LOW-FRICTION SCRATCHPAD · inbox/</div>
          <h1 class="stage-title">碎片草稿箱</h1>
          <p class="stage-sub">随时丢进报错现场、临时推导、灵感或待查问题，周末再归档进对应节点。</p>
        </div>
        <div class="stage-actions">
          ${IS_STATIC ? '' : '<button type="button" class="btn btn--primary btn--sm" id="btn-new-inbox">+ 随手记一条</button>'}
          <span class="dirty-badge" id="dirty-badge" hidden>● 未保存</span>
          ${
            file.editable
              ? `<div class="segmented">
                  <button type="button" data-mode="read" class="${state.editorMode === 'read' ? 'is-active' : ''}">阅读</button>
                  <button type="button" data-mode="split" class="${state.editorMode === 'split' ? 'is-active' : ''}">分屏编辑</button>
                  <button type="button" data-mode="edit" class="${state.editorMode === 'edit' ? 'is-active' : ''}">写作</button>
                </div>`
              : ''
          }
          ${state.editorMode !== 'read' && file.editable ? `<button type="button" class="btn btn--primary btn--sm" id="btn-save-file">保存</button>` : ''}
          ${file.deletable ? `<button type="button" class="btn btn--danger btn--sm" id="btn-delete-file">删除</button>` : ''}
        </div>
      </header>

      <div class="two-col-notes">
        <div class="note-list-panel">
          ${ws.inbox.notes
            .map(
              (n) => `
            <button type="button" class="note-list-item ${file.path === n.path ? 'is-active' : ''}" data-open-inbox="${escapeHtml(n.path)}">
              <span class="note-list-item__title">${escapeHtml(n.title)}</span>
              <span class="note-list-item__meta">${escapeHtml(n.name)}</span>
            </button>`
            )
            .join('')}
          <button type="button" class="note-list-item ${file.path === 'inbox/README.md' ? 'is-active' : ''}" data-open-inbox="inbox/README.md">
            <span class="note-list-item__title">使用说明</span>
            <span class="note-list-item__meta">inbox/README.md</span>
          </button>
        </div>
        <div>${renderDocumentBody(file)}</div>
      </div>
    </div>
  `;

  $$('[data-open-inbox]', workspace).forEach((btn) => {
    btn.addEventListener('click', () => {
      if (!confirmLeaveDirty()) return;
      state.editorMode = btn.dataset.openInbox === 'inbox/README.md' ? 'read' : 'split';
      renderInboxView(btn.dataset.openInbox);
    });
  });

  $('#btn-new-inbox', workspace)?.addEventListener('click', () => {
    openCreateNoteModal({
      scope: 'inbox',
      heading: '新建碎片草稿',
      defaultTemplate: 'blank',
    });
  });

  bindDocumentInteractions(workspace, file, () => renderInboxView(file.path));
}

/* Single Document View (Roadmap / Publish Guide / Stage README) */
async function renderSingleDocView(heading, filePath) {
  const file = await fetchFile(filePath);
  state.activeFile = file;
  state.activeFilePath = file.path;
  state.draftContent = file.content;
  state.dirty = false;

  const workspace = $('#workspace');
  workspace.innerHTML = `
    <div class="page-container ${state.editorMode === 'split' ? 'page-container--split' : 'page-container--reading'}">
      <header class="stage-head" style="margin-bottom:18px">
        <div>
          <div class="stage-kicker">${escapeHtml(file.path)}</div>
          <h1 class="stage-title">${escapeHtml(heading)}</h1>
        </div>
        <div class="editor-tools">
          <span class="dirty-badge" id="dirty-badge" hidden>● 未保存</span>
          ${
            file.editable
              ? `<div class="segmented">
                  <button type="button" data-mode="read" class="${state.editorMode === 'read' ? 'is-active' : ''}">精读</button>
                  <button type="button" data-mode="split" class="${state.editorMode === 'split' ? 'is-active' : ''}">分屏编辑</button>
                </div>`
              : ''
          }
          ${state.editorMode !== 'read' && file.editable ? `<button type="button" class="btn btn--primary btn--sm" id="btn-save-file">保存</button>` : ''}
        </div>
      </header>
      ${renderDocumentBody(file)}
    </div>
  `;
  bindDocumentInteractions(workspace, file, () => renderSingleDocView(heading, filePath));
}

/* Create Note Modal */
function openCreateNoteModal({ scope, stageId = '', nodeId = '', heading = '新建笔记', defaultTemplate = 'concept' }) {
  $('#create-note-title').textContent = heading;
  $('#cn-scope').value = scope;
  $('#cn-stage').value = stageId;
  $('#cn-node').value = nodeId;
  $('#cn-title').value = '';
  $('#cn-filename').value = '';
  $('#cn-template').value = defaultTemplate;
  $('#create-note-modal').hidden = false;
  setTimeout(() => $('#cn-title').focus(), 40);
}

/* Global Search Palette */
function openSearchModal() {
  $('#search-modal').hidden = false;
  if (IS_STATIC) preloadStaticSearchCorpus().catch(() => {});
  const input = $('#search-input');
  input.value = '';
  state.searchResults = [];
  state.searchCursor = 0;
  $('#search-results').innerHTML =
    '<div class="search-empty">键入关键词开始检索（如 FlashAttention、MCP、沙箱、ZeRO、XGrammar）</div>';
  setTimeout(() => input.focus(), 30);
}

function renderSearchResults() {
  const container = $('#search-results');
  if (!state.searchResults.length) {
    container.innerHTML = '<div class="search-empty">未找到匹配内容</div>';
    return;
  }
  container.innerHTML = state.searchResults
    .map(
      (r, idx) => `
      <button type="button" class="search-hit ${idx === state.searchCursor ? 'is-selected' : ''}" data-hit-idx="${idx}">
        <div class="search-hit__top">
          <span class="search-hit__title">${escapeHtml(r.title)}</span>
          <span class="search-hit__sub">${escapeHtml(r.stageLabel || r.subtitle)}</span>
        </div>
        <div class="search-hit__snippet">${escapeHtml(r.snippet)}</div>
      </button>
    `
    )
    .join('');

  $$('[data-hit-idx]', container).forEach((btn) => {
    btn.addEventListener('click', () => activateSearchResult(Number(btn.dataset.hitIdx)));
  });
}

function activateSearchResult(idx) {
  const hit = state.searchResults[idx];
  if (!hit) return;
  $('#search-modal').hidden = true;
  if (!confirmLeaveDirty()) return;
  if (hit.type === 'node' || hit.type === 'note') {
    navigateToNode(hit.stageId, hit.nodeId, hit.path, 'read');
  } else {
    openWorkspaceFile(hit.path);
  }
}

/* Global Event Wiring */
function setupGlobalListeners() {
  $('#theme-toggle').addEventListener('click', () => {
    const next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
    applyTheme(next);
    const prose = $('#rendered-prose') || $('#live-preview-prose');
    if (prose) renderMermaidDiagrams(prose);
  });

  $('#refresh-workspace')?.addEventListener('click', async () => {
    if (IS_STATIC) {
      if (!window.confirm('重置当前浏览器中暂存的勾选和状态覆盖，恢复到仓库发布时的状态？')) return;
      localStorage.removeItem(STATIC_STORE_KEY);
      state.workspace = applyStaticOverridesToWorkspace(state.baseWorkspace);
      renderSidebar();
      await rerenderCurrentView();
      toast('已恢复为仓库同步进度');
      return;
    }
    invalidateFileCache();
    state.workspace = await fetchWorkspace({ refresh: true });
    renderSidebar();
    await rerenderCurrentView();
    toast('已重新扫描本地文件');
  });

  // Self-healing wheel scroll fallback for DAG nodes:
  // If browser/driver/extension stalls native scrolling when wheeling over a node,
  // detect unchanged #workspace.scrollTop after ~40ms and apply the accumulated delta without double-scrolling.
  let dagWheelPendingDy = 0;
  let dagWheelBeforeTop = 0;
  let dagWheelCheckTimer = 0;
  window.addEventListener(
    'wheel',
    (ev) => {
      if (ev.ctrlKey || ev.metaKey || ev.deltaY === 0) return;
      const wsEl = $('#workspace');
      if (!wsEl || !(ev.target instanceof Element) || !wsEl.contains(ev.target)) return;
      if (!ev.target.closest?.('[data-gdag-node], .dag-card, .gdag-stage-link')) return;
      const maxTop = wsEl.scrollHeight - wsEl.clientHeight;
      if (maxTop <= 0) return;
      const dy =
        ev.deltaMode === 1
          ? ev.deltaY * 36
          : ev.deltaMode === 2
            ? ev.deltaY * wsEl.clientHeight
            : ev.deltaY;
      if ((dy > 0 && wsEl.scrollTop >= maxTop - 1) || (dy < 0 && wsEl.scrollTop <= 0)) return;
      if (!dagWheelCheckTimer) {
        dagWheelBeforeTop = wsEl.scrollTop;
        dagWheelPendingDy = dy;
        dagWheelCheckTimer = setTimeout(() => {
          dagWheelCheckTimer = 0;
          const pending = dagWheelPendingDy;
          dagWheelPendingDy = 0;
          if (wsEl.scrollTop === dagWheelBeforeTop && pending !== 0) {
            wsEl.scrollTop += pending;
          }
        }, 40);
      } else {
        dagWheelPendingDy += dy;
      }
    },
    { capture: true, passive: true }
  );

  // Delegated hover prefetch: warm file cache during pointer hover (~150ms before click)
  $('#workspace')?.addEventListener('mouseover', (e) => {
    const labBtn = e.target.closest?.('[data-open-lab-file]');
    if (labBtn?.dataset.openLabFile) {
      prefetchFile(labBtn.dataset.openLabFile);
      return;
    }
    const nodeEl = e.target.closest?.('[data-jump-node],[data-node-id],[data-matrix-jump]');
    if (!nodeEl) return;
    const rawId = nodeEl.dataset.jumpNode || nodeEl.dataset.nodeId || nodeEl.dataset.matrixJump?.split('/')[1];
    if (!rawId) return;
    const targetNode = getGlobalNodeMap().get(rawId);
    if (targetNode?.indexPath) prefetchFile(targetNode.indexPath);
  });

  $('#nav-home')?.addEventListener('click', () => {
    if (!confirmLeaveDirty()) return;
    navigateToUtility('home');
  });

  $('#nav-global-dag')?.addEventListener('click', () => {
    if (!confirmLeaveDirty()) return;
    navigateToUtility('global-dag');
  });

  $('#open-placement-modal')?.addEventListener('click', () => openPlacementModal());
  $('#btn-eval-placement')?.addEventListener('click', () => evaluatePlacementQuiz());

  $('#open-sync-modal')?.addEventListener('click', openSyncModal);
  $('#btn-export-sync')?.addEventListener('click', () => handleExportSync().catch((e) => toast(e.message)));
  $('#btn-import-sync')?.addEventListener('click', () => handleImportSync().catch((e) => toast(e.message)));
  $('#sync-file-input')?.addEventListener('change', async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const text = await file.text();
    $('#sync-json-input').value = text;
    e.target.value = '';
    toast(`已载入 ${file.name}，点击「应用导入」生效`);
  });

  $('#gate-override-check')?.addEventListener('change', (e) => {
    const confirmBtn = $('#confirm-mastered-btn');
    if (confirmBtn) confirmBtn.disabled = !e.target.checked;
  });

  $$('#utility-nav .nav-item').forEach((btn) => {
    btn.addEventListener('click', () => {
      if (!confirmLeaveDirty()) return;
      navigateToUtility(btn.dataset.view);
    });
  });

  const openSearchBtn = $('#open-search');
  openSearchBtn.addEventListener('click', openSearchModal);
  if (IS_STATIC) {
    openSearchBtn.addEventListener('mouseenter', () => preloadStaticSearchCorpus().catch(() => {}), { once: true });
  }

  $$('[data-close-modal]').forEach((btn) => {
    btn.addEventListener('click', () => {
      $(`#${btn.dataset.closeModal}`).hidden = true;
    });
  });

  $$('.modal-backdrop').forEach((bg) => {
    bg.addEventListener('click', (e) => {
      if (e.target === bg) bg.hidden = true;
    });
  });

  $('#confirm-mastered-btn').addEventListener('click', async () => {
    const pending = state.pendingMastered;
    $('#mastered-modal').hidden = true;
    state.pendingMastered = null;
    if (pending) {
      await commitNodeStatus(pending.stageId, pending.nodeId, 'mastered');
    }
  });

  $('#create-note-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const payload = {
      scope: $('#cn-scope').value,
      stageId: $('#cn-stage').value,
      nodeId: $('#cn-node').value,
      title: $('#cn-title').value.trim(),
      filename: $('#cn-filename').value.trim(),
      template: $('#cn-template').value,
    };
    try {
      const res = await api('/api/notes/create', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      state.workspace = res.workspace;
      $('#create-note-modal').hidden = true;
      renderSidebar();
      toast(`已创建 ${res.path}`);
      if (payload.scope === 'node') {
        await navigateToNode(payload.stageId, payload.nodeId, res.path, 'split');
      } else if (payload.scope === 'paper') {
        await navigateToUtility('library', res.path, 'split');
      } else if (payload.scope === 'inbox') {
        await navigateToUtility('inbox', res.path, 'split');
      }
    } catch (err) {
      toast(err.message);
    }
  });

  let searchTimer = 0;
  $('#search-input').addEventListener('input', (e) => {
    const q = e.target.value.trim();
    clearTimeout(searchTimer);
    if (!q) {
      state.searchResults = [];
      $('#search-results').innerHTML =
        '<div class="search-empty">键入关键词开始检索（如 FlashAttention、MCP、沙箱、ZeRO、XGrammar）</div>';
      return;
    }
    searchTimer = setTimeout(async () => {
      state.searchResults = await searchWorkspace(q);
      state.searchCursor = 0;
      renderSearchResults();
    }, 40);
  });

  document.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
      e.preventDefault();
      if ($('#search-modal').hidden) openSearchModal();
      else $('#search-modal').hidden = true;
      return;
    }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') {
      if (state.editorMode !== 'read' && state.activeFile) {
        e.preventDefault();
        saveCurrentFile(() => {
          if (state.view === 'node') renderNodeWorkspace();
          else if (state.view === 'overview') renderOverviewView(state.overviewTab);
          else if (state.view === 'library') renderLibraryView(state.activeFile.path);
          else if (state.view === 'inbox') renderInboxView(state.activeFile.path);
        });
      }
      return;
    }
    if (e.key === 'Escape') {
      $$('.modal-backdrop').forEach((m) => {
        m.hidden = true;
      });
      return;
    }
    if (!$('#search-modal').hidden && state.searchResults.length) {
      if (e.key === 'ArrowDown') {
        e.preventDefault();
        state.searchCursor = (state.searchCursor + 1) % state.searchResults.length;
        renderSearchResults();
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        state.searchCursor = (state.searchCursor - 1 + state.searchResults.length) % state.searchResults.length;
        renderSearchResults();
      } else if (e.key === 'Enter') {
        e.preventDefault();
        activateSearchResult(state.searchCursor);
      }
    }
  });
}

/* ============================================================================
 * Studio 2.0: Interactive Lab Runner, Solution Compare, Glossary & Placement
 * ========================================================================== */
async function runNodeLab(stageId, nodeId, mode, consoleEl) {
  if (consoleEl) {
    consoleEl.hidden = false;
    consoleEl.className = 'lab-runner-console is-running';
    consoleEl.textContent = `⏳ 正在隔离 Python 子进程中运行 ${nodeId} (${mode})...`;
  }
  try {
    const res = await api('/api/lab/run', {
      method: 'POST',
      body: JSON.stringify({ stageId, nodeId, mode }),
    });
    const st = res.status || {};
    const header =
      mode === 'bugs'
        ? `[BUG DRILL] ${res.ok ? '已复现故障演练' : '执行异常'} (${st.elapsedMs ?? 0} ms)`
        : res.ok
          ? `[PASS ✓] ${st.target || mode}.py · ${st.passed}/${st.total} 测试通过 (${res.hardware}, ${st.elapsedMs ?? 0} ms)`
          : `[${st.todoStub ? 'RED · TODO 未完成' : 'FAIL ✗'}] ${st.target || mode}.py · ${st.passed ?? 0}/${st.total ?? 0} 通过 (${st.elapsedMs ?? 0} ms)`;
    const text = `${header}\n${'─'.repeat(56)}\n${res.output || '(无输出)'}`;
    state.labOutputs[nodeId] = text;
    if (res.workspace) {
      state.workspace = res.workspace;
      renderSidebar();
      refreshHeroMasteryOnly();
    }
    if (consoleEl) {
      consoleEl.hidden = false;
      consoleEl.className = `lab-runner-console ${res.ok ? 'is-pass' : 'is-fail'}`;
      consoleEl.textContent = text;
    }
    toast(res.ok ? `✓ ${nodeId} (${mode}) 运行通过！` : `${nodeId} (${mode}) 尚未通过，请查看控制台输出`);
  } catch (err) {
    if (consoleEl) {
      consoleEl.hidden = false;
      consoleEl.className = 'lab-runner-console is-fail';
      consoleEl.textContent = `执行出错：${err.message}`;
    }
    toast(err.message);
  }
}

async function runStaticPyodideLab(stageId, nodeId, exerciseCode, consoleEl) {
  const show = (cls, text) => {
    state.labOutputs[nodeId] = text;
    if (consoleEl) {
      consoleEl.hidden = false;
      consoleEl.className = `lab-runner-console ${cls}`;
      consoleEl.textContent = text;
    }
  };
  show('is-running', `⏳ 正在加载测试套件并初始化浏览器 Pyodide WASM 沙箱...`);
  try {
    const [testFile, { runPyodideExercise }] = await Promise.all([
      fetchFile(`${stageId}/${nodeId}/labs/test_correctness.py`),
      loadExaminerMod(),
    ]);
    const res = await runPyodideExercise({
      exerciseCode,
      testCode: testFile.content || '',
      onStatus: (msg) => show('is-running', `⏳ ${msg}`),
    });
    if (!res.supported) {
      show('is-fail', `[LOCAL REQUIRED]\n${res.reason}`);
      toast(res.reason);
      return;
    }
    const header = res.ok
      ? `[PASS ✓ · Pyodide WASM] exercise.py · ${res.passed}/${res.total} 测试通过`
      : `[${res.todoStub ? 'RED · TODO 未完成' : 'FAIL ✗'} · Pyodide WASM] exercise.py · ${res.passed}/${res.total} 通过`;
    show(res.ok ? 'is-pass' : 'is-fail', `${header}\n${'─'.repeat(56)}\n${res.output || '(无输出)'}`);
    if (res.ok) {
      const ov = readStaticOverrides();
      ov.labVerified[`${stageId}/${nodeId}`] = true;
      writeStaticOverrides(ov);
      state.workspace = applyStaticOverridesToWorkspace(state.baseWorkspace);
      renderSidebar();
      toast(`✓ ${nodeId} 在浏览器 WASM 单测全部通过！`);
    } else {
      toast(`${nodeId} 尚未通过 (${res.passed}/${res.total})，请查看控制台输出`);
    }
  } catch (err) {
    show('is-fail', `Pyodide WASM 执行出错：${err?.message || String(err)}`);
    toast(err?.message || String(err));
  }
}

async function openSolutionModal(stageId, nodeId) {
  const rel = `${stageId}/${nodeId}/labs/solution.py`;
  $('#solution-modal-title').textContent = `参考实现 · ${rel}`;
  $('#solution-modal-content').innerHTML = '<div class="loading-state">正在加载参考代码…</div>';
  $('#solution-modal').hidden = false;
  try {
    const file = await fetchFile(rel);
    $('#solution-modal-content').innerHTML = file.html;
  } catch (err) {
    $('#solution-modal-content').innerHTML = `<div class="search-empty">无法加载参考实现：${escapeHtml(err.message)}</div>`;
  }
}

/* Global Glossary Popover Engine */
let activeGlossaryTimer = 0;

function hideGlossaryPopover() {
  const pop = $('#glossary-popover');
  if (pop) pop.hidden = true;
}

function showGlossaryPopover(targetEl, entry) {
  const pop = $('#glossary-popover');
  if (!pop || !entry) return;
  clearTimeout(activeGlossaryTimer);
  const canJump = Boolean(entry.stageId && entry.nodeId);
  pop.innerHTML = `
    <div class="gp-head">
      <strong>${escapeHtml(entry.term)}</strong>
      <span class="gp-zh">${escapeHtml(entry.zh)}</span>
    </div>
    <p class="gp-one">${escapeHtml(entry.oneLiner)}</p>
    <div class="gp-analogy"><span>💡 白话类比：</span>${escapeHtml(entry.analogy)}</div>
    ${
      canJump
        ? `<div class="gp-foot">
            <button type="button" class="btn btn--sm btn--primary" data-gp-jump="${escapeHtml(entry.stageId)}/${escapeHtml(entry.nodeId)}">精学所属节点 →</button>
          </div>`
        : ''
    }
  `;
  pop.hidden = false;
  const rect = targetEl.getBoundingClientRect();
  const pw = Math.min(340, window.innerWidth - 24);
  const left = Math.max(12, Math.min(window.innerWidth - pw - 12, rect.left));
  const top = rect.bottom + 8 + 180 > window.innerHeight ? Math.max(12, rect.top - 185) : rect.bottom + 8;
  pop.style.left = `${left}px`;
  pop.style.top = `${top}px`;

  pop.querySelector('[data-gp-jump]')?.addEventListener('click', (e) => {
    const [stId, ndId] = e.currentTarget.dataset.gpJump.split('/');
    hideGlossaryPopover();
    if (!confirmLeaveDirty()) return;
    navigateToNode(stId, ndId);
  });
}

let _compiledGlossarySrc = null;
let _compiledGlossaryLookup = null;
let _compiledGlossaryByCanonical = null;
let _compiledGlossaryPattern = null;
let _glossaryWorkspaceDelegated = false;

function getCompiledGlossary() {
  const terms = state.glossary;
  if (!Array.isArray(terms) || terms.length === 0) return null;
  if (_compiledGlossarySrc === terms && _compiledGlossaryPattern) {
    return {
      lookup: _compiledGlossaryLookup,
      byCanonical: _compiledGlossaryByCanonical,
      pattern: _compiledGlossaryPattern,
    };
  }
  const lookup = new Map();
  const byCanonical = new Map();
  const tokens = [];
  for (const t of terms) {
    byCanonical.set(t.term, t);
    const forms = [t.term, ...(Array.isArray(t.aliases) ? t.aliases : [])].filter((s) => s && s.length >= 2);
    for (const f of forms) {
      const key = f.toLowerCase();
      if (!lookup.has(key)) {
        lookup.set(key, t);
        tokens.push(f);
      }
    }
  }
  tokens.sort((a, b) => b.length - a.length);
  const escRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const pattern = new RegExp(`(?<![A-Za-z0-9_])(${tokens.map(escRe).join('|')})(?![A-Za-z0-9_])`, 'gi');
  _compiledGlossarySrc = terms;
  _compiledGlossaryLookup = lookup;
  _compiledGlossaryByCanonical = byCanonical;
  _compiledGlossaryPattern = pattern;
  return { lookup, byCanonical, pattern };
}

const GLOSSARY_SKIP_TAGS = new Set(['CODE', 'PRE', 'A', 'H1', 'H2', 'H3', 'H4', 'BUTTON', 'SCRIPT', 'STYLE', 'SVG']);

function collectGlossaryTextNodes(root, out) {
  for (let child = root.firstChild; child; child = child.nextSibling) {
    if (child.nodeType === 3) {
      if (child.nodeValue && child.nodeValue.trim().length >= 2) {
        out.push(child);
      }
    } else if (child.nodeType === 1) {
      // Prune entire subtrees (KaTeX, Mermaid, code cards, widgets, headings) in O(1)
      if (
        GLOSSARY_SKIP_TAGS.has(child.tagName) ||
        child.classList.contains('katex') ||
        child.classList.contains('mermaid') ||
        child.classList.contains('node-widget-slot') ||
        child.classList.contains('glossary-term')
      ) {
        continue;
      }
      collectGlossaryTextNodes(child, out);
    }
  }
}

function hydrateGlossaryTerms(proseEl, currentNodeId = '') {
  const compiled = getCompiledGlossary();
  if (!proseEl || !compiled) return;
  const { lookup, byCanonical, pattern } = compiled;

  const textNodes = [];
  collectGlossaryTextNodes(proseEl, textNodes);

  const seenCanonical = new Set();
  for (let i = 0; i < textNodes.length; i += 1) {
    if (seenCanonical.size >= 36) break;
    const tn = textNodes[i];
    const text = tn.nodeValue;
    pattern.lastIndex = 0;
    let m;
    let lastIdx = 0;
    let frag = null;
    while ((m = pattern.exec(text)) !== null) {
      const entry = lookup.get(m[0].toLowerCase());
      if (!entry || seenCanonical.has(entry.term)) continue;
      if (entry.nodeId === currentNodeId && seenCanonical.size > 12) continue;
      seenCanonical.add(entry.term);
      if (!frag) frag = document.createDocumentFragment();
      if (m.index > lastIdx) frag.appendChild(document.createTextNode(text.slice(lastIdx, m.index)));
      const span = document.createElement('span');
      span.className = 'glossary-term';
      span.tabIndex = 0;
      span.textContent = m[0];
      span.dataset.glossaryKey = entry.term;
      frag.appendChild(span);
      lastIdx = m.index + m[0].length;
    }
    if (frag) {
      if (lastIdx < text.length) frag.appendChild(document.createTextNode(text.slice(lastIdx)));
      tn.parentNode?.replaceChild(frag, tn);
    }
  }

  // Event delegation on #workspace (1 listener total instead of 108 per render)
  if (!_glossaryWorkspaceDelegated) {
    _glossaryWorkspaceDelegated = true;
    const wsEl = $('#workspace');
    if (wsEl) {
      wsEl.addEventListener('mouseover', (ev) => {
        const span = ev.target.closest?.('.glossary-term');
        if (!span) return;
        const entry = _compiledGlossaryByCanonical?.get(span.dataset.glossaryKey);
        if (entry) showGlossaryPopover(span, entry);
      });
      wsEl.addEventListener('mouseout', (ev) => {
        if (ev.target.closest?.('.glossary-term')) {
          activeGlossaryTimer = setTimeout(hideGlossaryPopover, 260);
        }
      });
      wsEl.addEventListener('click', (ev) => {
        const span = ev.target.closest?.('.glossary-term');
        if (!span) return;
        const entry = _compiledGlossaryByCanonical?.get(span.dataset.glossaryKey);
        if (entry) {
          ev.stopPropagation();
          showGlossaryPopover(span, entry);
        }
      });
    }
  }

  const pop = $('#glossary-popover');
  if (pop && !pop.dataset.bound) {
    pop.dataset.bound = '1';
    pop.addEventListener('mouseenter', () => clearTimeout(activeGlossaryTimer));
    pop.addEventListener('mouseleave', () => {
      activeGlossaryTimer = setTimeout(hideGlossaryPopover, 200);
    });
    document.addEventListener('click', (e) => {
      if (!pop.contains(e.target) && !e.target.classList?.contains('glossary-term')) {
        hideGlossaryPopover();
      }
    });
  }
}

/* 3-Minute Entry Placement Diagnostic Modal */
const PLACEMENT_QUESTIONS = [
  {
    id: 'q1',
    tier: '0A',
    q: '1. 你能在命令行里熟练使用 Git 分支/提交、Python 虚拟环境（venv/uv）并独立写出带单元测试的函数吗？',
    opts: [
      { score: 0, label: '不太熟，刚接触编程或很少用终端与 Git' },
      { score: 1, label: '偶尔用过，但经常卡在环境配置和报错排查' },
      { score: 2, label: '非常熟练，日常开发标配' },
    ],
  },
  {
    id: 'q2',
    tier: '0A',
    q: '2. 你清楚 BF16 和 FP16 浮点表示的区别、HTTP POST JSON 请求结构，以及 CPU 和 GPU 硬件设计核心差异吗？',
    opts: [
      { score: 0, label: '基本没听说过或只有模糊印象' },
      { score: 1, label: '大概听说过名词，但算不清字节和原理' },
      { score: 2, label: '非常清楚，能脱口而出核心差异' },
    ],
  },
  {
    id: 'q3',
    tier: '0B',
    q: '3. 如果不调 PyTorch 的 `nn.Transformer`，你能解释（或写出）反向传播链式法则、BPE 分词与 Causal Self-Attention 的工作过程吗？',
    opts: [
      { score: 0, label: '不会，只用过 ChatGPT 或调过现成 API' },
      { score: 1, label: '看过概念文章，但没亲手实现过 Attention/Autograd' },
      { score: 2, label: '手写过或完全掌握 Transformer、RoPE、GQA 与采样原理' },
    ],
  },
  {
    id: 'q4',
    tier: '0C',
    q: '4. 你对 Python `asyncio` 事件循环/取消传播、Linux 进程/虚拟内存/cgroups，以及 PyTorch 异步 CUDA 执行与 Stride 视图是否扎实？',
    opts: [
      { score: 0, label: '不熟悉，需要系统补齐底层地基' },
      { score: 1, label: '只熟其中 1 块，其余没系统学过' },
      { score: 2, label: '全部熟练，可直接进入专业轨道' },
    ],
  },
  {
    id: 'q5',
    tier: 'track',
    q: '5. 你当前最想优先突破的方向是？',
    opts: [
      { score: 0, label: '全栈双修：AI Infra + Agent Infra 都要学透（推荐）' },
      { score: 1, label: '优先 Agent Infra（Harness / MCP / 沙箱 / 观测评测）' },
      { score: 2, label: '优先 AI Infra（GPU / Triton / vLLM / FlashAttention / 分布式）' },
    ],
  },
];

function openPlacementModal() {
  const body = $('#placement-body');
  if (!body) return;
  body.innerHTML = `
    <p class="dialog-lead">诚实勾选以下 5 题，系统将为你计算精准起跑阶段（零基础从 <b>阶段 0A</b> 起跑，有基础可一键跳过已掌握前置阶段直接解锁后续 DAG）：</p>
    <div class="placement-list">
      ${PLACEMENT_QUESTIONS.map(
        (item) => `
        <div class="placement-q">
          <div class="placement-q__title">${escapeHtml(item.q)}</div>
          <div class="placement-opts">
            ${item.opts
              .map(
                (o, idx) => `
              <label class="placement-opt">
                <input type="radio" name="${item.id}" value="${o.score}" ${idx === 0 ? 'checked' : ''} />
                <span>${escapeHtml(o.label)}</span>
              </label>`
              )
              .join('')}
          </div>
        </div>`
      ).join('')}
    </div>
    <div id="placement-result" hidden></div>
  `;
  $('#placement-modal').hidden = false;
}

function evaluatePlacementQuiz() {
  const getVal = (name) => Number($(`input[name="${name}"]:checked`)?.value ?? 0);
  const s0a = getVal('q1') + getVal('q2'); // 0..4
  const s0b = getVal('q3'); // 0..2
  const s0c = getVal('q4'); // 0..2
  const trackPref = getVal('q5');

  let targetStage = '00a-zero-foundations';
  let skipStages = [];
  let title = '🌱 推荐起跑线：阶段 0A · 零基础编程与系统启蒙（0→20 分）';
  let desc = '建议把默认阅读模式设为 L0 零基础直觉，配合全局术语悬浮字典，先花 3–5 天打通 Shell/Git/Python/浮点/HTTP/CPU-GPU 与测试排错，再进入手写 LLM！';
  let recTier = 'L0';

  if (s0a >= 3 && s0b < 2) {
    targetStage = '00b-llm-from-scratch';
    skipStages = ['00a-zero-foundations'];
    title = '🔥 推荐起跑线：阶段 0B · 数学直觉与从零手写 LLM（20→40 分）';
    desc = '你的编程工程基础已过关！直接从手写 micrograd 自动微分、BPE 分词、RoPE 自注意力与 250 行现代 Transformer 开始，打通大模型黑盒。';
    recTier = 'L1';
  } else if (s0a >= 3 && s0b === 2 && s0c < 2) {
    targetStage = '00-foundations';
    skipStages = ['00a-zero-foundations', '00b-llm-from-scratch'];
    title = '⚡ 推荐起跑线：阶段 0C · 双轨系统底层底座（40→55 分）';
    desc = '你已具备 Python 与 Transformer 基础！建议直接按需攻克阶段 0C 的左/中/右三条系统支线，随后切入双轨实战。';
    recTier = 'L1';
  } else if (s0a >= 3 && s0b === 2 && s0c === 2) {
    targetStage = trackPref === 2 ? '03-ai-infra-basics' : '01-agent-infra-basics';
    skipStages = ['00a-zero-foundations', '00b-llm-from-scratch', '00-foundations'];
    title =
      trackPref === 2
        ? '🚀 推荐起跑线：直入阶段 3 · AI Infra 单卡引擎与算子（55→100 分）'
        : '🚀 推荐起跑线：直入阶段 1 · Agent Infra 核心内核（55→100 分）';
    desc = '你的底层基础很扎实！可以直接跳过 0A/0B/0C 前置阶段，把阅读模式切至 L2 工程实战与 Kata 直接开写！';
    recTier = 'L2';
  }

  const resEl = $('#placement-result');
  if (!resEl) return;
  resEl.hidden = false;
  resEl.innerHTML = `
    <div class="placement-res-card">
      <h4>${escapeHtml(title)}</h4>
      <p>${escapeHtml(desc)}</p>
      <div class="placement-res-actions">
        <button type="button" class="btn btn--emerald btn--sm" id="btn-apply-placement">
          ${skipStages.length && !IS_STATIC ? `一键跳过前置 ${skipStages.length} 个阶段并直达起跑线 →` : '立即前往推荐起跑阶段 →'}
        </button>
      </div>
    </div>
  `;

  resEl.querySelector('#btn-apply-placement')?.addEventListener('click', async () => {
    state.readingTier = recTier;
    localStorage.setItem(READING_TIER_KEY, recTier);
    if (skipStages.length && !IS_STATIC) {
      try {
        const resp = await api('/api/placement/apply', {
          method: 'POST',
          body: JSON.stringify({ skipStages }),
        });
        state.workspace = resp.workspace;
        renderSidebar();
        toast(`已为你快速点亮 ${resp.updated} 个前置基础节点，推荐阅读层已切至 ${recTier}`);
      } catch (err) {
        toast(err.message);
      }
    }
    $('#placement-modal').hidden = true;
    navigateToStage(targetStage);
  });
}

async function boot() {
  applyTheme(localStorage.getItem('studio-theme') || 'light');
  if (IS_PUBLIC_READER) {
    document.documentElement.dataset.readerMode = 'public';
    const foot = $('.sidebar__foot');
    if (foot) {
      foot.innerHTML = `
        <a class="text-btn" href="https://kanzaler123.github.io/" style="font-weight:600">← 主页</a>
        <div class="sidebar__foot-actions">
          <button type="button" class="text-btn" id="open-sync-modal" title="备份/导入本机学习记录 JSON">同步</button>
          <a class="text-btn" href="https://github.com/kanzaler123/ai-infra-study" target="_blank" rel="noopener noreferrer">GitHub ↗</a>
        </div>
      `;
    }
  } else if (IS_STATIC) {
    const hint = $('#studio-mode-hint');
    if (hint) hint.textContent = 'GitHub Pages 在线版 · 勾选暂存本机';
    const refBtn = $('#refresh-workspace');
    if (refBtn) {
      refBtn.textContent = '重置本机勾选';
      refBtn.title = '清空本机浏览器暂存的状态覆盖';
    }
  }
  setupGlobalListeners();

  const renderInitialRoute = () => {
    const hash = window.location.hash;
    if (hash.startsWith('#node=')) {
      const [st, nd] = decodeURIComponent(hash.slice(6)).split('/');
      if (st && nd) return navigateToNode(st, nd);
    }
    if (hash.startsWith('#stage=')) {
      const st = decodeURIComponent(hash.slice(7));
      if (state.workspace.stages.some((s) => s.id === st)) return navigateToStage(st);
    }
    if (hash.startsWith('#view=')) {
      const v = decodeURIComponent(hash.slice(6));
      const allowed = IS_PUBLIC_READER
        ? ['home', 'global-dag', 'fsrs', 'drills', 'overview', 'library', 'papers', 'github', 'roadmap']
        : ['home', 'global-dag', 'fsrs', 'drills', 'overview', 'library', 'inbox', 'progress', 'papers', 'github', 'roadmap', 'publish'];
      if (allowed.includes(v)) {
        return navigateToUtility(v);
      }
    }
    return navigateToUtility(IS_PUBLIC_READER ? 'home' : 'global-dag');
  };

  if (!IS_STATIC) {
    // Single pre-compressed HTTP round-trip instead of 4 sequential/parallel API calls
    const bundle = await api('/api/bootstrap');
    state.workspace = bundle.workspace;
    state.glossary = Array.isArray(bundle.glossary?.terms) ? bundle.glossary.terms : [];
    state.repoAbsorptions = Array.isArray(bundle.repos?.repos) ? bundle.repos.repos : [];
    state.fsrsCards = Array.isArray(bundle.fsrsCards) ? bundle.fsrsCards : [];
    state.fsrsState = bundle.fsrs || bundle.workspace?.fsrs || { cards: {}, reviewedToday: 0, lastDay: '' };
    state.drillStats = bundle.workspace?.drillStats || { total: 0, correct: 0, streak: 0, bestStreak: 0, byCategory: {} };
    renderSidebar();
    await renderInitialRoute();
    return;
  }

  // Static mode: render immediately once workspace.json arrives with ZERO bandwidth contention from 134KB fsrs-cards.json
  const ov = readStaticOverrides();
  state.fsrsState = ov.fsrs || { cards: {}, reviewedToday: 0, lastDay: '' };
  state.drillStats = ov.drillStats || { total: 0, correct: 0, streak: 0, bestStreak: 0, byCategory: {} };

  state.workspace = await fetchWorkspace();
  renderSidebar();
  await renderInitialRoute();

  // Defer secondary bundles + SW registration until after initial DAG / view paint
  const warmSecondary = () => {
    ensureStaticSecondaryLoaded().catch(() => {});
    if ('serviceWorker' in navigator) {
      navigator.serviceWorker.register('./sw.js', { scope: './', updateViaCache: 'none' }).catch(() => {});
    }
  };
  if ('requestIdleCallback' in window) requestIdleCallback(warmSecondary, { timeout: 1200 });
  else setTimeout(warmSecondary, 120);
}

boot().catch((err) => {
  $('#workspace').innerHTML = `<div class="loading-state">加载失败：${escapeHtml(err.message)}</div>`;
});
