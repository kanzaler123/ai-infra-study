import { mountNodeWidget } from './widgets.js';

const IS_STATIC = Boolean(window.__STUDIO_STATIC__);
const IS_PUBLIC_READER = IS_STATIC;
const STATIC_STORE_KEY = 'ai-infra-studio-static-v1';
const READING_TIER_KEY = 'studio-reading-tier';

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
  staticSearchCorpus: null,
  view: 'stage', // stage | global-dag | node | overview | library | inbox
  globalTrackFilter: 'all', // all | agent | ai | active | widget
  globalCrossMode: 'subtle', // subtle | show | hover
  readingTier: localStorage.getItem(READING_TIER_KEY) || 'L1', // L1 | L2 | L3
  overviewTab: 'progress', // progress | roadmap | publish
  libraryTab: 'matrix', // matrix | papers/README.md | GITHUB_RESOURCES.md | papers/<note>.md
  libraryStageFilter: 'all',
  libraryTypeFilter: 'all', // all | books-courses | repos | papers | papers-unread
  libraryQuery: '',
  stageId: '00-foundations',
  stageFilter: 'all', // all | active | mastered
  nodeId: null,
  activeFilePath: null,
  activeFile: null,
  editorMode: 'read', // read | split | edit
  draftContent: '',
  dirty: false,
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
    };
  } catch {
    return { statuses: {}, checkboxes: {}, quizPassed: {}, labVerified: {} };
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

  let labRatio = 0;
  let labSummary = '尚未配置或运行 Lab';
  if (node.labStatus && node.labStatus.total > 0) {
    labRatio = node.labStatus.passed / node.labStatus.total;
    labSummary = `自动测试 ${node.labStatus.passed}/${node.labStatus.total} 通过 (${node.labStatus.hardware})`;
  } else if (node.labManualVerified) {
    labRatio = 1;
    labSummary = '已手动确认完成实验验收';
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

  const checklistScore = Math.round(checklistRatio * 35);
  const quizScore = Math.round(quizRatio * 25);
  const labScore = Math.round(labRatio * 25);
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

  return {
    score,
    threshold: 75,
    ready: score >= 75,
    missing,
    breakdown: {
      checklist: { weight: 35, score: checklistScore, done: node.checklist.checked, total: node.checklist.total },
      quiz: { weight: 25, score: quizScore, done: quizDone, total: quizTotal },
      lab: { weight: 25, score: labScore, summary: labSummary, verified: labRatio >= 1 },
      output: { weight: 15, score: outputScore, summary: outputSummary },
    },
  };
}

function applyStaticOverridesToWorkspace(baseWs) {
  const ws = structuredClone(baseWs);
  const { statuses, checkboxes, quizPassed, labVerified } = readStaticOverrides();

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

async function fetchWorkspace() {
  if (!IS_STATIC) return api('/api/workspace');
  const raw = await api('./data/workspace.json');
  state.baseWorkspace = raw;
  return applyStaticOverridesToWorkspace(raw);
}

async function fetchFile(relPath) {
  if (!IS_STATIC) return api(`/api/file?path=${encodeURIComponent(relPath)}`);
  const encoded = relPath
    .split('/')
    .map((seg) => encodeURIComponent(seg))
    .join('/');
  return api(`./data/files/${encoded}.json`);
}

async function searchWorkspace(q) {
  if (!IS_STATIC) {
    const data = await api(`/api/search?q=${encodeURIComponent(q)}`);
    return data.results || [];
  }
  if (!state.staticSearchCorpus) {
    state.staticSearchCorpus = await api('./data/search-index.json');
  }
  const needle = q.toLowerCase();
  const hits = [];
  for (const item of state.staticSearchCorpus) {
    const hay = `${item.nodeId || ''} ${item.title} ${item.titleEn || ''} ${item.deliverable || ''} ${item.text}`.toLowerCase();
    if (!hay.includes(needle)) continue;
    const pos = item.text.toLowerCase().indexOf(needle);
    const snippet =
      pos !== -1
        ? item.text.slice(Math.max(0, pos - 36), pos + needle.length + 72).trim()
        : item.deliverable || item.path;
    const titleHit = item.title.toLowerCase().includes(needle) || (item.nodeId || '').includes(needle);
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
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || `请求失败 (${res.status})`);
  }
  return data;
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
  if (window.mermaid) {
    window.mermaid.initialize({
      startOnLoad: false,
      theme: theme === 'dark' ? 'dark' : 'neutral',
      securityLevel: 'loose',
      flowchart: { useMaxWidth: false, htmlLabels: true },
      sequence: { useMaxWidth: false },
    });
  }
}

async function renderMermaidDiagrams(container) {
  if (!window.mermaid) return;
  const blocks = $$('.mermaid', container);
  if (!blocks.length) return;
  try {
    blocks.forEach((b) => b.removeAttribute('data-processed'));
    await window.mermaid.run({ nodes: blocks });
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
    $('#global-progress').innerHTML = `
      <div class="prog-row" style="margin-bottom:5px">
        <span>知识体系总览</span>
        <strong>${ws.stages.length} 阶段 · ${totals.nodes} 节点</strong>
      </div>
      <div class="prog-stats" style="margin-top:0">
        <span>${totals.fusedResources || 0} 开源资源</span>
        <span>${ws.papers.checklist.total} 核心论文</span>
        <span>${totals.widgets || 7} 交互实验</span>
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
  if (badgeEdges) badgeEdges.textContent = `${totals.totalEdges || 85} 边`;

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

  if (normalizedView === 'global-dag') {
    renderGlobalDagView();
  } else if (normalizedView === 'overview') {
    await renderOverviewView(state.overviewTab);
  } else if (normalizedView === 'library') {
    await renderLibraryView(filePath || state.libraryTab || 'matrix');
  } else if (normalizedView === 'inbox') {
    const first = filePath || state.workspace.inbox.notes[0]?.path || 'inbox/README.md';
    await renderInboxView(first);
  }
}

function getGlobalNodeMap() {
  const map = new Map();
  for (const st of state.workspace?.stages || []) {
    for (const n of st.nodes) {
      map.set(n.id, { ...n, stageShortLabel: st.shortLabel, stageTitle: st.title, track: st.track });
    }
  }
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
    if (f === 'agent') return n.track === 'foundation' || n.track === 'agent' || n.track === 'convergence';
    if (f === 'ai') return n.track === 'foundation' || n.track === 'ai' || n.track === 'convergence';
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
                    <button
                      type="button"
                      class="gdag-node"
                      data-gdag-node="${n.id}"
                      data-stage-id="${st.id}"
                      data-status="${IS_PUBLIC_READER ? 'public' : n.computedStatus}"
                      data-track="${escapeHtml(st.track || 'foundation')}"
                      title="${escapeHtml(n.title)} (${escapeHtml(n.titleEn)})${IS_PUBLIC_READER ? '' : ` · ${STATUS_TEXT[n.computedStatus]}`}"
                    >
                      <span class="gdag-node__top">
                        <span class="gdag-node__idx">${escapeHtml(n.indexLabel)}</span>
                        <span class="gdag-node__icons">
                          ${n.widget ? '<span class="gdag-icon-bolt" title="内置交互式模拟器">⚡</span>' : ''}
                          ${IS_PUBLIC_READER ? '' : `<i class="status-dot status-dot--${n.computedStatus}"></i>`}
                        </span>
                      </span>
                      <span class="gdag-node__title">${escapeHtml(n.title)}</span>
                    </button>`
                    )
                    .join('')}
                </div>`;
            })
            .join('')}
        </div>
      </div>`;
  };

  const showAgentCol = f !== 'ai';
  const showAiCol = f !== 'agent';
  const singleCol = showAgentCol !== showAiCol;

  const workspace = $('#workspace');
  workspace.innerHTML = `
    <div class="page-container page-container--wide">
      <header class="stage-head">
        <div>
          <div class="stage-kicker">GLOBAL DUAL-TRACK DAG · ${ws.totals.nodes} 节点 · ${ws.totals.totalEdges || 85} 条边（含 ${ws.totals.crossStageEdges || 44} 条跨阶段边）</div>
          <h1 class="stage-title">全局双轨学习拓扑</h1>
          <p class="stage-sub">共同基础层分流，Agent Infra 与 AI Infra 双轨并行推进，最终在跨方向融合层汇合。</p>
        </div>
        <div class="stage-actions">
          <div class="segmented" id="gdag-filter-group">
            <button type="button" data-gfilter="all" class="${f === 'all' ? 'is-active' : ''}">全量双轨</button>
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
            <g data-gdag-edge-group></g>
          </svg>

          <div class="gdag-layout">
            <div class="gdag-band-zone">
              ${renderLayeredStage('00-foundations', { alignRow3Right: true })}
            </div>

            <div class="gdag-tracks-zone ${singleCol ? 'gdag-tracks-zone--single' : ''}">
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
            </div>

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

  $$('#gdag-filter-group button', workspace).forEach((btn) => {
    btn.addEventListener('click', () => {
      state.globalTrackFilter = btn.dataset.gfilter;
      renderGlobalDagView();
    });
  });

  $$('#gdag-cross-group button', workspace).forEach((btn) => {
    btn.addEventListener('click', () => {
      state.globalCrossMode = btn.dataset.gcross;
      renderGlobalDagView();
    });
  });

  $$('[data-jump-stage]', workspace).forEach((btn) => {
    btn.addEventListener('click', () => navigateToStage(btn.dataset.jumpStage));
  });

  mountGlobalDagWiring($('#gdag-root', workspace), ws.globalDag?.edges || [], globalMap, crossMode);
}

function mountGlobalDagWiring(rootEl, edges, globalMap, crossMode) {
  const stageEl = $('[data-gdag-stage]', rootEl);
  const svgEl = $('[data-gdag-svg]', rootEl);
  const edgeGroup = $('[data-gdag-edge-group]', rootEl);
  const readoutEl = $('#gdag-hover-readout', rootEl);
  const nodeEls = $$('[data-gdag-node]', rootEl);
  if (!stageEl || !svgEl || !edgeGroup) return;

  const visibleIds = new Set(nodeEls.map((el) => el.dataset.gdagNode));
  const activeEdges = edges.filter((e) => visibleIds.has(e.from) && visibleIds.has(e.to));

  const svgNs = 'http://www.w3.org/2000/svg';
  const edgePaths = new Map();
  activeEdges.forEach((e) => {
    const p = document.createElementNS(svgNs, 'path');
    p.setAttribute('fill', 'none');
    p.setAttribute('stroke-linecap', 'round');
    p.setAttribute('stroke-linejoin', 'round');
    p.classList.add('gdag-edge', e.crossStage ? 'gdag-edge--cross' : 'gdag-edge--intra');
    edgeGroup.appendChild(p);
    edgePaths.set(e.id, p);
  });

  let hoveredId = null;

  function applySpotlight() {
    const ancestors = new Set();
    const directDeps = new Set();
    if (hoveredId && globalMap.has(hoveredId)) {
      const cur = globalMap.get(hoveredId);
      const stack = [...(cur.allPrereqs || [])];
      while (stack.length) {
        const pid = stack.pop();
        if (!ancestors.has(pid) && globalMap.has(pid)) {
          ancestors.add(pid);
          for (const gp of globalMap.get(pid).allPrereqs || []) stack.push(gp);
        }
      }
      for (const d of cur.allDependents || []) directDeps.add(d);

      if (readoutEl) {
        const pre = (cur.allPrereqs || [])
          .map((id) => globalMap.get(id)?.title || id)
          .join(' + ');
        const dep = (cur.allDependents || [])
          .map((id) => globalMap.get(id)?.title || id)
          .join(' / ');
        readoutEl.textContent = `${cur.title}  ←  ${pre || '起点'}  |  解锁 →  ${dep || '收官'}`;
      }
    } else if (readoutEl) {
      readoutEl.textContent = '悬停任意节点高亮全链路跨阶段依赖 · 点击进入学习台';
    }

    nodeEls.forEach((el) => {
      const id = el.dataset.gdagNode;
      if (!hoveredId) {
        el.removeAttribute('data-gtier');
      } else if (id === hoveredId) {
        el.dataset.gtier = 'self';
      } else if (ancestors.has(id)) {
        el.dataset.gtier = 'ancestor';
      } else if (directDeps.has(id)) {
        el.dataset.gtier = 'dependent';
      } else {
        el.dataset.gtier = 'muted';
      }
    });

    const rank = { hidden: 0, muted: 1, crossRest: 2, intraRest: 3, down: 4, up: 5 };
    const ordered = [];
    activeEdges.forEach((e) => {
      const pathEl = edgePaths.get(e.id);
      let tier = 'intraRest';
      let marker = 'url(#g-arrow-intra)';

      if (hoveredId) {
        const isUp = e.to === hoveredId || (ancestors.has(e.to) && ancestors.has(e.from));
        const isDown = e.from === hoveredId;
        if (isUp) {
          tier = 'up';
          marker = 'url(#g-arrow-up)';
        } else if (isDown) {
          tier = 'down';
          marker = 'url(#g-arrow-down)';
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
      } else {
        tier = 'intraRest';
        marker = 'url(#g-arrow-intra)';
      }

      pathEl.dataset.etier = tier;
      if (marker) pathEl.setAttribute('marker-end', marker);
      else pathEl.removeAttribute('marker-end');
      ordered.push({ pathEl, r: rank[tier] ?? 2 });
    });

    ordered.sort((a, b) => a.r - b.r).forEach(({ pathEl }) => edgeGroup.appendChild(pathEl));
  }

  function measure() {
    const rect = stageEl.getBoundingClientRect();
    const w = stageEl.scrollWidth || rect.width;
    const h = stageEl.scrollHeight || rect.height;
    svgEl.setAttribute('width', String(w));
    svgEl.setAttribute('height', String(h));

    const boxes = new Map();
    nodeEls.forEach((el) => {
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
    });

    // Spread multiple incoming edges across target card top width for clean arrowheads
    const incoming = new Map();
    const outgoing = new Map();
    activeEdges.forEach((e) => {
      const f = boxes.get(e.from);
      const t = boxes.get(e.to);
      if (!f || !t) return;
      const sameRow = Math.abs(f.cy - t.cy) < Math.min(f.height, t.height) * 0.55;
      if (sameRow) return;
      if (!incoming.has(e.to)) incoming.set(e.to, []);
      incoming.get(e.to).push(e);
      if (!outgoing.has(e.from)) outgoing.set(e.from, []);
      outgoing.get(e.from).push(e);
    });

    const targetX = new Map();
    for (const [tid, list] of incoming.entries()) {
      const t = boxes.get(tid);
      const sorted = [...list].sort((a, b) => (boxes.get(a.from)?.cx ?? 0) - (boxes.get(b.from)?.cx ?? 0));
      if (sorted.length === 1) {
        targetX.set(sorted[0].id, t.cx);
      } else {
        const spread = Math.min(20, (t.width * 0.55) / (sorted.length - 1));
        sorted.forEach((e, idx) => targetX.set(e.id, t.cx + (idx - (sorted.length - 1) / 2) * spread));
      }
    }

    const sourceX = new Map();
    for (const [fid, list] of outgoing.entries()) {
      const f = boxes.get(fid);
      const sorted = [...list].sort((a, b) => (boxes.get(a.to)?.cx ?? 0) - (boxes.get(b.to)?.cx ?? 0));
      if (sorted.length === 1) {
        sourceX.set(sorted[0].id, f.cx);
      } else {
        const spread = Math.min(18, (f.width * 0.5) / (sorted.length - 1));
        sorted.forEach((e, idx) => sourceX.set(e.id, f.cx + (idx - (sorted.length - 1) / 2) * spread));
      }
    }

    const GAP = 4;
    activeEdges.forEach((e) => {
      const f = boxes.get(e.from);
      const t = boxes.get(e.to);
      const el = edgePaths.get(e.id);
      if (!f || !t) return;

      const sameRow = Math.abs(f.cy - t.cy) < Math.min(f.height, t.height) * 0.55;
      if (sameRow) {
        const l2r = f.cx <= t.cx;
        const sx = l2r ? f.right + GAP : f.left - GAP;
        const ex = l2r ? t.left - GAP : t.right + GAP;
        const y = (f.cy + t.cy) / 2;
        el.setAttribute('d', `M ${sx.toFixed(1)} ${y.toFixed(1)} L ${ex.toFixed(1)} ${y.toFixed(1)}`);
      } else if (!e.crossStage) {
        // Clean orthogonal rounded paths for intra-stage edges
        const sx = sourceX.get(e.id) ?? f.cx;
        const sy = f.bottom + GAP;
        const ex = targetX.get(e.id) ?? t.cx;
        const ey = t.top - GAP;
        if (Math.abs(ex - sx) < 3) {
          el.setAttribute('d', `M ${sx.toFixed(1)} ${sy.toFixed(1)} L ${sx.toFixed(1)} ${ey.toFixed(1)}`);
        } else {
          const midY = sy + (ey - sy) * 0.5;
          el.setAttribute(
            'd',
            buildRoundedOrthogonalPath(
              [
                { x: sx, y: sy },
                { x: sx, y: midY },
                { x: ex, y: midY },
                { x: ex, y: ey },
              ],
              6
            )
          );
        }
      } else {
        // Smooth cubic Bezier curves for cross-stage edges
        const sx = sourceX.get(e.id) ?? f.cx;
        const sy = f.bottom + GAP;
        const ex = targetX.get(e.id) ?? t.cx;
        const ey = t.top - GAP;
        const dy = Math.max(36, Math.abs(ey - sy));
        const ctrlOffset = Math.min(160, dy * 0.48);
        el.setAttribute(
          'd',
          `M ${sx.toFixed(1)} ${sy.toFixed(1)} C ${sx.toFixed(1)} ${(sy + ctrlOffset).toFixed(1)}, ${ex.toFixed(1)} ${(ey - ctrlOffset).toFixed(1)}, ${ex.toFixed(1)} ${ey.toFixed(1)}`
        );
      }
    });

    applySpotlight();
  }

  nodeEls.forEach((el) => {
    const id = el.dataset.gdagNode;
    el.addEventListener('mouseenter', () => {
      hoveredId = id;
      applySpotlight();
    });
    el.addEventListener('mouseleave', () => {
      hoveredId = null;
      applySpotlight();
    });
    el.addEventListener('click', () => navigateToNode(el.dataset.stageId, id));
  });

  const ro = new ResizeObserver(() => requestAnimationFrame(measure));
  ro.observe(stageEl);
  requestAnimationFrame(measure);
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
    const w = stageEl.scrollWidth || rect.width;
    const h = stageEl.scrollHeight || rect.height;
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
                              <button type="button" class="dag-card" data-jump-node="${n.id}">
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
                              </button>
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
  const papersDone = nodePapers.filter((p) => p.checked).length;
  const isIndex = file.path === node.indexPath;
  const mastery = node.mastery || computeClientMastery(node);
  const est = node.estTime || { l1Min: 20, l2Min: 90, l3Min: 45 };
  const containerClass =
    state.editorMode === 'split' ? 'page-container page-container--split' : 'page-container page-container--reading';

  const workspace = $('#workspace');
  workspace.innerHTML = `
    <div class="${containerClass}">
      <div class="node-topbar">
        <div class="breadcrumbs">
          <button type="button" id="back-to-global">◈ 全局双轨图</button>
          <span>/</span>
          <button type="button" id="back-to-stage">${escapeHtml(stage.shortLabel)} · ${escapeHtml(stage.title)}</button>
          <span>/</span>
          <span>${escapeHtml(node.indexLabel)} · ${escapeHtml(node.stage)}</span>
        </div>
        ${
          IS_PUBLIC_READER
            ? ''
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
              · 预计阅读：L1 ~${est.l1Min}m / L2 ~${Math.round((est.l2Min / 60) * 10) / 10}h / L3 ~${est.l3Min}m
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
                  <span class="m-pill">清单 ${mastery.breakdown.checklist.done}/${mastery.breakdown.checklist.total} (${mastery.breakdown.checklist.score}/35)</span>
                  <span class="m-pill">自检 ${mastery.breakdown.quiz.done}/${mastery.breakdown.quiz.total} (${mastery.breakdown.quiz.score}/25)</span>
                  <span class="m-pill ${mastery.breakdown.lab.verified ? 'm-pill--ok' : ''}">Lab (${mastery.breakdown.lab.score}/25)</span>
                  <span class="m-pill">笔记/论文 (${mastery.breakdown.output.score}/15)</span>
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
        nodeResources.length || nodePapers.length
          ? `<details class="node-fusion-card" id="node-fusion-drawer">
              <summary class="fusion-summary">
                <div class="fusion-summary__left">
                  <span class="fusion-summary__star">✦</span>
                  <span>本节已融通：${nodeResources.length} 项开源书 / 课 / 源码${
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
                <span class="tier-bar__label">阅读深度分层：</span>
                <div class="segmented" id="reading-tier-group">
                  <button type="button" data-reading-tier="L1" class="${state.readingTier === 'L1' ? 'is-active' : ''}">
                    L1 概念入门 (~${est.l1Min}m)
                  </button>
                  <button type="button" data-reading-tier="L2" class="${state.readingTier === 'L2' ? 'is-active' : ''}">
                    L2 工程实战 (~${Math.round((est.l2Min / 60) * 10) / 10}h)
                  </button>
                  <button type="button" data-reading-tier="L3" class="${state.readingTier === 'L3' ? 'is-active' : ''}">
                    L3 完整源码与研究
                  </button>
                </div>
              </div>
              <div class="tier-bar__jumps">
                ${[
                  ['1', '§1 痛点'],
                  ['2', '§2 原理'],
                  ['3', '§3 代码'],
                  ['4', '§4 融通'],
                  ['5', '§5 清单'],
                  ['6', '§6 Lab'],
                  ['7', '§7 自检'],
                ]
                  .map(([n, lbl]) => `<button type="button" class="tier-jump-btn" data-jump-sec="${n}">${lbl}</button>`)
                  .join('')}
              </div>
            </div>`
          : ''
      }

      ${renderDocumentBody(file, { hideH1: isIndex })}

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

  $('#back-to-global', workspace)?.addEventListener('click', () => {
    if (!confirmLeaveDirty()) return;
    navigateToUtility('global-dag');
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

  if (isIndex && state.editorMode === 'read') {
    const proseEl = $('#rendered-prose', workspace);
    if (proseEl) {
      enhanceLectureProse(proseEl, stage, node);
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
          secEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      });
    });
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
  const rank = { L1: 1, L2: 2, L3: 3 };
  const activeRank = rank[tier] || 2;
  $$('section.lecture-sec', proseEl).forEach((sec) => {
    const secTier = sec.dataset.tier || 'L2';
    const shouldShow = secTier === 'verify' || (rank[secTier] || 2) <= activeRank;
    sec.classList.toggle('is-tier-folded', !shouldShow);
  });
}

function enhanceLectureProse(proseEl, stage, node) {
  // 1. Add click-to-expand bars for collapsible L2/L3 sections
  $$('section.lecture-sec', proseEl).forEach((sec) => {
    const secTier = sec.dataset.tier || 'L2';
    if (secTier === 'L1' || secTier === 'verify') return;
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

  applyReadingTierToProse(proseEl, state.readingTier);

  // 2. Mount interactive teaching widget right after §1 (always visible in L1/L2/L3!)
  if (node.widget) {
    const sec1 = $('section.lecture-sec[data-sec="1"]', proseEl);
    const slot = document.createElement('div');
    slot.className = 'node-widget-slot';
    if (sec1) sec1.insertAdjacentElement('afterend', slot);
    else proseEl.prepend(slot);
    mountNodeWidget(slot, node.widget, node.id);
  }

  // 3. Inject Lab runner bar at top of §6
  const sec6 = $('section.lecture-sec[data-sec="6"]', proseEl);
  if (sec6) {
    const quickLabLinks = (node.labs || [])
      .slice(0, 4)
      .map(
        (l) =>
          `<button type="button" class="quick-chip quick-chip--sm" data-open-lab-file="${escapeHtml(l.path)}">${escapeHtml(l.name)}</button>`
      )
      .join('');
    if (!IS_PUBLIC_READER || quickLabLinks) {
      const labBar = document.createElement('div');
      labBar.className = 'lab-evidence-bar';
      const hasAuto = node.labStatus && node.labStatus.total > 0;
      labBar.innerHTML = IS_PUBLIC_READER
        ? `<div class="lab-evidence-bar__files"><strong>配套可运行实验代码：</strong>${quickLabLinks}</div>`
        : `
          <div class="lab-evidence-bar__top">
            <div>
              <strong>实验验证状态（占掌握度 25%）：</strong>
              ${
                hasAuto
                  ? `<span style="color:var(--mastered);font-weight:600">✓ 自动化测试 ${node.labStatus.passed}/${node.labStatus.total} 通过（${escapeHtml(node.labStatus.hardware)}）</span>`
                  : node.labManualVerified
                    ? `<span style="color:var(--mastered);font-weight:600">✓ 已手动确认完成本节动手实验</span>`
                    : `<span>本地运行 <code>python scripts/run-labs.py --node ${escapeHtml(node.id)}</code> 可自动写入验收记录，或完成实验后手动勾选：</span>`
              }
            </div>
            ${
              hasAuto
                ? ''
                : `<label class="quiz-pass-toggle">
                    <input type="checkbox" id="chk-lab-manual" ${node.labManualVerified ? 'checked' : ''} />
                    <span>我已完成本节实验验证</span>
                  </label>`
            }
          </div>
          ${quickLabLinks ? `<div class="lab-evidence-bar__files"><span>快捷打开实验模板：</span>${quickLabLinks}</div>` : ''}
        `;
      const h2 = sec6.querySelector('h2');
      if (h2) h2.insertAdjacentElement('afterend', labBar);
      else sec6.prepend(labBar);

      labBar.querySelectorAll('[data-open-lab-file]').forEach((btn) => {
        btn.addEventListener('click', () => {
          state.editorMode = 'read';
          loadAndRenderNodeFile(btn.dataset.openLabFile);
        });
      });

      labBar.querySelector('#chk-lab-manual')?.addEventListener('change', async (e) => {
        await toggleLabManualVerified(stage.id, node.id, e.target.checked);
      });
    }
  }

  // 4. Inject interactive self-check pass toggles inside §7 <details> (local study mode only)
  if (!IS_PUBLIC_READER) {
    const passedSet = new Set((node.quizPassed || []).map(Number));
    $$('section.lecture-sec[data-sec="7"] details[data-quiz-index]', proseEl).forEach((det) => {
      const qIdx = Number(det.dataset.quizIndex);
      const bar = document.createElement('div');
      bar.className = 'quiz-pass-bar';
      const checked = passedSet.has(qIdx);
      bar.innerHTML = `
        <label class="quiz-pass-toggle">
          <input type="checkbox" data-quiz-pass-idx="${qIdx}" ${checked ? 'checked' : ''} />
          <span>已独立闭卷口述 / 推导过关（计入掌握度 25%）</span>
        </label>
      `;
      det.appendChild(bar);
      bar.querySelector('input')?.addEventListener('change', async (e) => {
        await toggleQuizPassed(stage.id, node.id, qIdx, e.target.checked);
      });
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
        <span class="m-pill">清单 ${mastery.breakdown.checklist.done}/${mastery.breakdown.checklist.total} (${mastery.breakdown.checklist.score}/35)</span>
        <span class="m-pill">自检 ${mastery.breakdown.quiz.done}/${mastery.breakdown.quiz.total} (${mastery.breakdown.quiz.score}/25)</span>
        <span class="m-pill ${mastery.breakdown.lab.verified ? 'm-pill--ok' : ''}">Lab (${mastery.breakdown.lab.score}/25)</span>
        <span class="m-pill">笔记/论文 (${mastery.breakdown.output.score}/15)</span>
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
      schema: 'ai-infra-studio-progress-v2',
      exportedAt: new Date().toISOString(),
      source: 'github-pages-static',
      statuses: ov.statuses,
      checkboxes: ov.checkboxes,
      quizPassed: ov.quizPassed,
      labVerified: ov.labVerified,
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
    };
    writeStaticOverrides(merged);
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
    $('#sync-modal').hidden = true;
    renderSidebar();
    rerenderCurrentView();
    toast(`已同步到本地磁盘（更新 ${res.appliedStatuses} 个状态、${res.appliedCheckboxes} 项勾选）`);
  } catch (err) {
    toast(err.message);
  }
}

async function rerenderCurrentView() {
  if (state.view === 'global-dag') renderGlobalDagView();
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
      sub: '一处掌握 6 阶段 43 节点推进进度、全量路线拓扑与展示站单向蒸馏规范。',
    },
    roadmap: {
      kicker: 'CURRICULUM TOPOLOGY · ROADMAP.md',
      heading: 'AI × Agent Infra 双轨总路线图',
      sub: '6 阶段 43 个知识节点的宏观拓扑、前置依赖与核心实战目标总表。',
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

  if (!filteredPapers.length && !filteredResources.length) {
    return `<div class="content-surface content-surface--read"><div class="search-empty">当前筛选条件下无匹配资源，试试清空关键词或切换阶段筛选。</div></div>`;
  }

  let html = '';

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
          <h1 class="stage-title">融通总索引（书 · 课 · 源码 · 论文）</h1>
          <p class="stage-sub">所有开源书、公开课、标杆源码与 35 篇顶会论文均已拆解织入 43 个学习节点；点任意节点胶囊即可直达对应的 §4 融通精讲。</p>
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
    state.workspace = await fetchWorkspace();
    renderSidebar();
    await rerenderCurrentView();
    toast('已重新扫描本地文件');
  });

  $('#nav-global-dag')?.addEventListener('click', () => {
    if (!confirmLeaveDirty()) return;
    navigateToUtility('global-dag');
  });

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

  $('#open-search').addEventListener('click', openSearchModal);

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
    }, 120);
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

async function boot() {
  applyTheme(localStorage.getItem('studio-theme') || 'light');
  if (IS_PUBLIC_READER) {
    document.documentElement.dataset.readerMode = 'public';
    const foot = $('.sidebar__foot');
    if (foot) {
      foot.innerHTML = `
        <a class="text-btn" href="https://kanzaler123.github.io/" style="font-weight:600">← 返回 Kanzaler 主页</a>
        <a class="text-btn" href="https://github.com/kanzaler123/ai-infra-study" target="_blank" rel="noopener noreferrer">GitHub ↗</a>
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
  state.workspace = await fetchWorkspace();
  renderSidebar();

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
      ? ['global-dag', 'overview', 'library', 'papers', 'github', 'roadmap']
      : ['global-dag', 'overview', 'library', 'inbox', 'progress', 'papers', 'github', 'roadmap', 'publish'];
    if (allowed.includes(v)) {
      return navigateToUtility(v);
    }
  }
  navigateToStage('00-foundations');
}

boot().catch((err) => {
  $('#workspace').innerHTML = `<div class="loading-state">加载失败：${escapeHtml(err.message)}</div>`;
});
