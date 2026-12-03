import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import crypto from 'node:crypto';
import {
  STAGES,
  STAGE_IDS,
  STUDIO_STATE_FILENAME,
  analyzeNodeIndexRaw,
  assembleWorkspaceSnapshot,
  buildFilePayload,
  buildNodeEntryFromDisk,
  buildStageFromBaseRecords,
  countPaperCheckboxes,
  extractCheckboxesMap,
  listDirFiles,
  normalizeRelPath,
  parseFrontmatterFast,
  parseGithubResources,
  parsePaperLibrary,
  readGlossary,
  readNodeLabStatus,
  readRepoAbsorptions,
  readStudioState,
  renderMarkdown,
  resolveWorkspacePath,
} from './workspace.mjs';

const STAGE_META_MAP = new Map(STAGES.map((s) => [s.id, s]));

const IGNORED_TOP_DIRS = new Set([
  '.git',
  'dist',
  'kanzaler123.github.io',
  'node_modules',
  '__pycache__',
  '.venv',
  'venv',
]);

function fastEtag(buf) {
  const hash = crypto.createHash('sha1').update(buf).digest('base64url').slice(0, 16);
  return `"${buf.length.toString(36)}-${hash}"`;
}

export function createWireEntry(data, { contentType = 'application/json; charset=utf-8', cacheControl = 'no-cache' } = {}) {
  const raw = Buffer.isBuffer(data) ? data : Buffer.from(JSON.stringify(data), 'utf8');
  return {
    data: Buffer.isBuffer(data) ? null : data,
    raw,
    gzip: null,
    br: null,
    etag: fastEtag(raw),
    contentType,
    cacheControl,
  };
}

export function getEncodedBuffer(wireEntry, acceptEncoding = '') {
  if (wireEntry.raw.length < 1024 || !acceptEncoding) {
    return { buf: wireEntry.raw, encoding: null };
  }
  const ae = String(acceptEncoding);
  if (ae.includes('br')) {
    if (!wireEntry.br) {
      wireEntry.br = zlib.brotliCompressSync(wireEntry.raw, {
        params: { [zlib.constants.BROTLI_PARAM_QUALITY]: 4 },
      });
    }
    return { buf: wireEntry.br, encoding: 'br' };
  }
  if (ae.includes('gzip')) {
    if (!wireEntry.gzip) {
      wireEntry.gzip = zlib.gzipSync(wireEntry.raw, { level: 6 });
    }
    return { buf: wireEntry.gzip, encoding: 'gzip' };
  }
  return { buf: wireEntry.raw, encoding: null };
}

class BigramSearchIndex {
  constructor() {
    this.docs = [];
    this.biMap = new Map();
    this.uniMap = new Map();
    this.queryCache = new Map();
    this.stampBuf = new Uint32Array(0);
    this.stampGen = 0;
  }

  build(corpus) {
    this.docs = new Array(corpus.length);
    const biMap = new Map();
    const uniMap = new Map();

    for (let i = 0; i < corpus.length; i += 1) {
      const item = corpus[i];
      const textLower = item.text.toLowerCase();
      const titleLower = item.title.toLowerCase();
      const nodeIdLower = item.nodeId || '';
      const hayLower = `${nodeIdLower} ${item.title} ${item.titleEn || ''} ${item.deliverable || ''} ${item.text}`.toLowerCase();

      this.docs[i] = {
        item,
        hayLower,
        textLower,
        titleLower,
        nodeIdLower,
      };

      const len = hayLower.length;
      if (len === 0) continue;
      let prev = hayLower.charCodeAt(0);
      let uArr = uniMap.get(prev);
      if (!uArr) {
        uniMap.set(prev, [i]);
      } else if (uArr[uArr.length - 1] !== i) {
        uArr.push(i);
      }

      for (let j = 1; j < len; j += 1) {
        const cur = hayLower.charCodeAt(j);
        uArr = uniMap.get(cur);
        if (!uArr) {
          uniMap.set(cur, [i]);
        } else if (uArr[uArr.length - 1] !== i) {
          uArr.push(i);
        }
        const bi = (prev << 16) | cur;
        let bArr = biMap.get(bi);
        if (!bArr) {
          biMap.set(bi, [i]);
        } else if (bArr[bArr.length - 1] !== i) {
          bArr.push(i);
        }
        prev = cur;
      }
    }

    this.uniMap = uniMap;
    this.biMap = biMap;
    this.stampBuf = new Uint32Array(corpus.length);
    this.stampGen = 0;
    this.queryCache.clear();
  }

  _intersectLists(lists) {
    if (lists.length === 0) return [];
    lists.sort((a, b) => a.length - b.length);
    let candidates = lists[0];
    if (lists.length === 1) return candidates;

    const stamp = this.stampBuf;
    for (let l = 1; l < lists.length; l += 1) {
      const nextList = lists[l];
      this.stampGen += 1;
      if (this.stampGen >= 0x7fffffff) {
        stamp.fill(0);
        this.stampGen = 1;
      }
      const g = this.stampGen;
      for (let i = 0; i < nextList.length; i += 1) {
        stamp[nextList[i]] = g;
      }
      const filtered = [];
      for (let i = 0; i < candidates.length; i += 1) {
        const docId = candidates[i];
        if (stamp[docId] === g) filtered.push(docId);
      }
      candidates = filtered;
      if (candidates.length === 0) return candidates;
    }
    return candidates;
  }

  search(rawQuery) {
    const q = String(rawQuery || '').trim().toLowerCase();
    const cached = this.queryCache.get(q);
    if (cached) return cached;

    let results;
    if (!q) {
      results = [];
    } else {
      let candidates;
      if (q.length === 1) {
        candidates = this.uniMap.get(q.charCodeAt(0)) || [];
      } else {
        const lists = [];
        const maxBi = q.length - 1;
        const step = maxBi > 16 ? Math.floor(maxBi / 16) : 1;
        let missing = false;
        for (let i = 0; i < maxBi; i += step) {
          const bi = (q.charCodeAt(i) << 16) | q.charCodeAt(i + 1);
          const list = this.biMap.get(bi);
          if (!list) {
            missing = true;
            break;
          }
          lists.push(list);
        }
        if (!missing && step > 1) {
          const lastBi = (q.charCodeAt(q.length - 2) << 16) | q.charCodeAt(q.length - 1);
          const list = this.biMap.get(lastBi);
          if (!list) missing = true;
          else lists.push(list);
        }
        candidates = missing ? [] : this._intersectLists(lists);
      }

      const hits = [];
      for (let i = 0; i < candidates.length; i += 1) {
        const doc = this.docs[candidates[i]];
        if (!doc.hayLower.includes(q)) continue;
        const item = doc.item;
        const pos = doc.textLower.indexOf(q);
        const snippet =
          pos !== -1
            ? item.text.slice(Math.max(0, pos - 36), pos + q.length + 72).trim()
            : item.deliverable || item.path;
        const titleHit = doc.titleLower.includes(q) || doc.nodeIdLower.includes(q);
        hits.push({
          type: item.type,
          stageId: item.stageId,
          stageLabel: item.stageLabel,
          nodeId: item.nodeId,
          title: item.title,
          subtitle: item.subtitle,
          path: item.path,
          snippet,
          score: titleHit ? 10 : item.type === 'node' ? 5 : 3,
        });
      }
      hits.sort((a, b) => b.score - a.score);
      results = hits.length > 30 ? hits.slice(0, 30) : hits;
    }

    const wire = createWireEntry({ results });
    if (this.queryCache.size >= 512) {
      const oldest = this.queryCache.keys().next().value;
      this.queryCache.delete(oldest);
    }
    this.queryCache.set(q, wire);
    return wire;
  }
}

export class WorkspaceEngine {
  constructor(workspaceRoot, { publicDir = null, watch = true } = {}) {
    this.workspaceRoot = workspaceRoot;
    this.publicDir = publicDir;
    this.version = 0;

    // Stage -> Map(dirName -> nodeEntry from buildNodeEntryFromDisk)
    this.stageNodeMaps = new Map();
    this.stageObjects = new Map();

    // Cached side files
    this.studioState = null;
    this.papersRaw = '';
    this.papersChecklist = { total: 0, checked: 0 };
    this.papersCheckboxMap = {};
    this.papersParsed = null;
    this.papersNotes = [];
    this.githubRaw = '';
    this.resourcesParsed = null;
    this.inboxNotes = [];
    this.glossaryObj = null;
    this.reposObj = null;

    // Cached plain text for non-node search entries (note path -> cleaned text)
    this.noteTextCache = new Map();

    // Pre-serialized WireEntry caches
    this.snapshot = null;
    this.workspaceWire = null;
    this.glossaryWire = null;
    this.reposWire = null;
    this.fsrsCards = null;
    this.fsrsWire = null;
    this.exportWire = null;
    this.bootstrapWire = null;

    // Search engine
    this.searchIndex = new BigramSearchIndex();
    this.searchDirty = true;

    // File payload cache (normalizedPath -> { mtimeMs, size, payload, wire })
    this.fileCache = new Map();
    this.maxFileCache = 512;

    // /api/render LRU cache (key -> WireEntry)
    this.renderCache = new Map();
    this.maxRenderCache = 64;

    // Static asset cache (absPath -> WireEntry)
    this.staticCache = new Map();

    // Dirty tracking from fs.watch
    this.dirtyPaths = new Set();
    this.forceReloadFlag = false;
    this.watchers = [];
    this.initialized = false;

    if (watch) {
      this._setupWatchers();
    }
  }

  _setupWatchers() {
    try {
      const rootWatcher = fs.watch(this.workspaceRoot, { recursive: true }, (_eventType, filename) => {
        if (!filename) {
          this.forceReloadFlag = true;
          return;
        }
        const rel = String(filename).replace(/\\/g, '/').replace(/^\/+/, '');
        const top = rel.split('/')[0];
        if (IGNORED_TOP_DIRS.has(top)) return;
        if (rel.startsWith('studio/node_modules') || rel.startsWith('studio/.cache')) return;
        if (rel.startsWith('studio/public/')) {
          if (this.publicDir) {
            const abs = path.join(this.workspaceRoot, rel);
            this.staticCache.delete(abs);
          }
          return;
        }
        if (rel.startsWith('studio/lib/') || rel === 'studio/server.mjs' || rel === 'studio/build-static.mjs') {
          return;
        }
        this.dirtyPaths.add(rel);
      });
      rootWatcher.on('error', () => {
        this.forceReloadFlag = true;
      });
      this.watchers.push(rootWatcher);
    } catch {
      // Fallback: platforms without recursive fs.watch rely on write-through + manual refresh
    }
  }

  close() {
    for (const w of this.watchers) {
      try {
        w.close();
      } catch {
        // ignore
      }
    }
    this.watchers = [];
  }

  _readOptionalText(absPath) {
    try {
      return fs.readFileSync(absPath, 'utf8');
    } catch {
      return '';
    }
  }

  _getValidNodeIds() {
    const ids = new Set();
    for (const nodeMap of this.stageNodeMaps.values()) {
      for (const entry of nodeMap.values()) {
        ids.add(entry.baseRecord.id);
      }
    }
    return ids;
  }

  _reloadStageFromDisk(stageMeta) {
    const stageDir = path.join(this.workspaceRoot, stageMeta.id);
    const nodeMap = new Map();
    let entries = [];
    try {
      entries = fs.readdirSync(stageDir, { withFileTypes: true });
    } catch {
      entries = [];
    }
    const nodeDirs = entries
      .filter((d) => d.isDirectory() && !d.name.startsWith('.') && !d.name.startsWith('_'))
      .sort((a, b) => a.name.localeCompare(b.name));

    for (const dirEntry of nodeDirs) {
      const entry = buildNodeEntryFromDisk(this.workspaceRoot, stageMeta, dirEntry.name);
      if (entry) nodeMap.set(dirEntry.name, entry);
    }
    this.stageNodeMaps.set(stageMeta.id, nodeMap);
    this._rebuildStageObject(stageMeta.id);
  }

  _rebuildStageObject(stageId) {
    const stageMeta = STAGE_META_MAP.get(stageId);
    const nodeMap = this.stageNodeMaps.get(stageId);
    const sortedDirs = [...nodeMap.keys()].sort((a, b) => a.localeCompare(b));
    const baseRecords = sortedDirs.map((d) => nodeMap.get(d).baseRecord);
    this.stageObjects.set(stageId, buildStageFromBaseRecords(stageMeta, baseRecords));
  }

  _reloadPapers() {
    const papersDir = path.join(this.workspaceRoot, 'papers');
    this.papersRaw = this._readOptionalText(path.join(papersDir, 'README.md'));
    this.papersChecklist = this.papersRaw ? countPaperCheckboxes(this.papersRaw) : { total: 0, checked: 0 };
    this.papersCheckboxMap = this.papersRaw ? extractCheckboxesMap(this.papersRaw, 'paper') : {};
    this.papersNotes = listDirFiles(this.workspaceRoot, papersDir, { onlyMarkdown: true, excludeNames: ['README.md'] });
    this.papersParsed = null; // recomputed with validNodeIds
  }

  _reloadGithubResources() {
    this.githubRaw = this._readOptionalText(path.join(this.workspaceRoot, 'GITHUB_RESOURCES.md'));
    this.resourcesParsed = null;
  }

  _reloadInbox() {
    const inboxDir = path.join(this.workspaceRoot, 'inbox');
    this.inboxNotes = listDirFiles(this.workspaceRoot, inboxDir, { onlyMarkdown: true, excludeNames: ['README.md'] });
  }

  _reloadGlossary() {
    this.glossaryObj = readGlossary(this.workspaceRoot);
    this.glossaryWire = createWireEntry(this.glossaryObj);
    this.fsrsCards = null;
    this.fsrsWire = null;
    this.bootstrapWire = null;
  }

  _reloadRepos() {
    this.reposObj = readRepoAbsorptions(this.workspaceRoot);
    this.reposWire = createWireEntry(this.reposObj);
    this.bootstrapWire = null;
  }

  _reassembleSnapshot({ invalidateSearch = true, invalidateFsrs = true } = {}) {
    const validNodeIds = this._getValidNodeIds();
    if (!this.papersParsed) {
      this.papersParsed = parsePaperLibrary(this.papersRaw, validNodeIds);
    }
    if (!this.resourcesParsed) {
      this.resourcesParsed = parseGithubResources(this.githubRaw, validNodeIds);
    }

    // Rebuild fresh stage containers from baseRecords (pure in-memory, ~0.1 ms total)
    const stages = STAGES.map((st) => {
      const nodeMap = this.stageNodeMaps.get(st.id);
      const sortedDirs = [...nodeMap.keys()].sort((a, b) => a.localeCompare(b));
      return buildStageFromBaseRecords(
        st,
        sortedDirs.map((d) => nodeMap.get(d).baseRecord)
      );
    });

    this.snapshot = assembleWorkspaceSnapshot(stages, {
      studioState: this.studioState,
      papersChecklist: this.papersChecklist,
      paperNotes: this.papersNotes,
      inboxNotes: this.inboxNotes,
      resources: this.resourcesParsed,
      papers: this.papersParsed,
    });

    this.version += 1;
    this.workspaceWire = createWireEntry(this.snapshot);
    this.exportWire = null;
    this.bootstrapWire = null;
    if (invalidateFsrs) {
      this.fsrsCards = null;
      this.fsrsWire = null;
    } else if (this.fsrsCards) {
      // fsrs state inside /api/fsrs/cards might have changed even if cards didn't
      this.fsrsWire = createWireEntry({ cards: this.fsrsCards, fsrs: this.snapshot.fsrs });
    }
    if (invalidateSearch) {
      this.searchDirty = true;
    }
  }

  fullReload() {
    this.dirtyPaths.clear();
    this.forceReloadFlag = false;
    this.fileCache.clear();
    this.noteTextCache.clear();
    this.studioState = readStudioState(this.workspaceRoot);

    for (const st of STAGES) {
      this._reloadStageFromDisk(st);
    }
    this._reloadPapers();
    this._reloadGithubResources();
    this._reloadInbox();
    this._reloadGlossary();
    this._reloadRepos();
    this._reassembleSnapshot({ invalidateSearch: true, invalidateFsrs: true });
    this.initialized = true;
  }

  ensureInitialized() {
    if (!this.initialized || this.forceReloadFlag) {
      this.fullReload();
      return;
    }
    if (this.dirtyPaths.size === 0) return;
    this._flushDirtyPaths();
  }

  _flushDirtyPaths() {
    if (this.dirtyPaths.size > 40) {
      this.fullReload();
      return;
    }
    const paths = [...this.dirtyPaths];
    this.dirtyPaths.clear();

    let needReassemble = false;
    let invalidateSearch = false;
    let invalidateFsrs = false;
    let nodeIdsChanged = false;

    for (const rel of paths) {
      this.fileCache.delete(rel);
      this.noteTextCache.delete(rel);

      if (rel === STUDIO_STATE_FILENAME) {
        this.studioState = readStudioState(this.workspaceRoot);
        needReassemble = true;
        continue;
      }
      if (rel === 'studio/data/glossary.json') {
        this._reloadGlossary();
        continue;
      }
      if (rel === 'studio/data/repo-absorptions.json') {
        this._reloadRepos();
        continue;
      }
      if (rel === 'GITHUB_RESOURCES.md') {
        this._reloadGithubResources();
        needReassemble = true;
        invalidateSearch = true;
        continue;
      }
      if (rel === 'papers/README.md' || rel.startsWith('papers/')) {
        this._reloadPapers();
        needReassemble = true;
        invalidateSearch = true;
        continue;
      }
      if (rel.startsWith('inbox/')) {
        this._reloadInbox();
        needReassemble = true;
        invalidateSearch = true;
        continue;
      }

      const parts = rel.split('/');
      const stageId = parts[0];
      if (STAGE_IDS.has(stageId) && parts.length >= 2) {
        const dirName = parts[1];
        const stageMeta = STAGE_META_MAP.get(stageId);
        const nodeMap = this.stageNodeMaps.get(stageId);
        const prevEntry = nodeMap.get(dirName);
        const nextEntry = buildNodeEntryFromDisk(this.workspaceRoot, stageMeta, dirName);
        if (nextEntry) {
          if (!prevEntry || prevEntry.baseRecord.id !== nextEntry.baseRecord.id) {
            nodeIdsChanged = true;
          }
          nodeMap.set(dirName, nextEntry);
        } else {
          if (prevEntry) nodeIdsChanged = true;
          nodeMap.delete(dirName);
        }
        needReassemble = true;
        invalidateSearch = true;
        if (parts[2] === 'index.md' || !parts[2]) {
          invalidateFsrs = true;
        }
      }
    }

    if (nodeIdsChanged) {
      this.papersParsed = null;
      this.resourcesParsed = null;
    }
    if (needReassemble) {
      this._reassembleSnapshot({ invalidateSearch, invalidateFsrs });
    }
  }

  /* Targeted synchronous write-through updaters called by Studio mutation APIs */
  notifyFileMutated(normalizedPath) {
    if (!this.initialized || this.forceReloadFlag) {
      this.fullReload();
      return;
    }
    this.fileCache.delete(normalizedPath);
    this.noteTextCache.delete(normalizedPath);
    this.dirtyPaths.add(normalizedPath);
    this._flushDirtyPaths();
  }

  notifyPathsMutated(normalizedPaths) {
    if (!this.initialized || this.forceReloadFlag) {
      this.fullReload();
      return;
    }
    for (const p of normalizedPaths) {
      this.fileCache.delete(p);
      this.noteTextCache.delete(p);
      this.dirtyPaths.add(p);
    }
    this._flushDirtyPaths();
  }

  notifyStudioStateMutated(nextState) {
    this.ensureInitialized();
    this.dirtyPaths.delete(STUDIO_STATE_FILENAME);
    this.studioState = {
      quizPassed: nextState.quizPassed || {},
      labVerified: nextState.labVerified || {},
      fsrs: nextState.fsrs || { cards: {}, reviewedToday: 0, lastDay: '' },
      drillStats: nextState.drillStats || { total: 0, correct: 0, streak: 0, bestStreak: 0 },
    };
    this._reassembleSnapshot({ invalidateSearch: false, invalidateFsrs: false });
  }

  notifyNodeLabStatusMutated(stageId, dirName) {
    this.ensureInitialized();
    const stageMeta = STAGE_META_MAP.get(stageId);
    const nodeMap = this.stageNodeMaps.get(stageId);
    if (!stageMeta || !nodeMap) return;
    const existing = nodeMap.get(dirName);
    if (existing) {
      const nodeDir = path.join(this.workspaceRoot, stageId, dirName);
      existing.baseRecord.labStatus = readNodeLabStatus(nodeDir);
      this.dirtyPaths.delete(`${stageId}/${dirName}/labs/.lab-status.json`);
      this._reassembleSnapshot({ invalidateSearch: false, invalidateFsrs: false });
    } else {
      this.notifyFileMutated(`${stageId}/${dirName}/labs/.lab-status.json`);
    }
  }

  notifyNodeLabRun(nodeId) {
    this.ensureInitialized();
    for (const [stageId, nodeMap] of this.stageNodeMaps) {
      for (const [dirName, entry] of nodeMap) {
        if (entry.baseRecord.id === nodeId) {
          this.notifyNodeLabStatusMutated(stageId, dirName);
          return;
        }
      }
    }
  }

  /* Fast Read APIs (return WireEntry with pre-serialized Buffer & ETag) */
  getWorkspaceWire({ forceRefresh = false } = {}) {
    if (forceRefresh) this.fullReload();
    else this.ensureInitialized();
    return this.workspaceWire;
  }

  getWorkspaceSnapshot({ forceRefresh = false } = {}) {
    return this.getWorkspaceWire({ forceRefresh }).data;
  }

  getGlossaryWire() {
    this.ensureInitialized();
    return this.glossaryWire;
  }

  getReposWire() {
    this.ensureInitialized();
    return this.reposWire;
  }

  _ensureFsrsCards() {
    if (this.fsrsCards && this.fsrsWire) return;
    const cards = [];
    for (const stage of this.snapshot.stages) {
      const nodeMap = this.stageNodeMaps.get(stage.id);
      for (const node of stage.nodes) {
        const entry = nodeMap.get(node.dirName);
        if (!entry) continue;
        for (const q of entry.quizCardsRaw) {
          cards.push({
            id: `quiz:${node.id}:${q.idx}`,
            kind: 'quiz',
            stageId: stage.id,
            stageLabel: `${stage.shortLabel} · ${stage.title}`,
            nodeId: node.id,
            nodeTitle: node.title,
            front: q.front,
            back: q.back,
            tags: [stage.id, node.id, 'self-check'],
          });
        }
      }
    }
    for (const t of this.glossaryObj?.terms || []) {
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
    this.fsrsCards = cards;
    this.fsrsWire = createWireEntry({ cards, fsrs: this.snapshot.fsrs });
  }

  getFsrsWire() {
    this.ensureInitialized();
    this._ensureFsrsCards();
    return this.fsrsWire;
  }

  getBootstrapWire() {
    this.ensureInitialized();
    this._ensureFsrsCards();
    if (!this.bootstrapWire) {
      this.bootstrapWire = createWireEntry({
        workspace: this.snapshot,
        glossary: this.glossaryObj,
        repos: this.reposObj,
        fsrsCards: this.fsrsCards,
        fsrs: this.snapshot.fsrs,
      });
    }
    return this.bootstrapWire;
  }

  getExportWire() {
    this.ensureInitialized();
    if (!this.exportWire) {
      const statuses = {};
      const checkboxes = {};
      for (const st of this.snapshot.stages) {
        const nodeMap = this.stageNodeMaps.get(st.id);
        for (const n of st.nodes) {
          statuses[`${st.id}/${n.id}`] = n.rawStatus;
          const entry = nodeMap.get(n.dirName);
          if (entry) {
            checkboxes[n.indexPath] = entry.checkboxMap;
          }
        }
      }
      if (this.papersRaw) {
        checkboxes['papers/README.md'] = this.papersCheckboxMap;
      }
      this.exportWire = createWireEntry({
        schema: 'ai-infra-studio-progress-v3',
        exportedAt: new Date().toISOString(),
        source: 'local-workspace',
        statuses,
        checkboxes,
        quizPassed: this.studioState.quizPassed || {},
        labVerified: this.studioState.labVerified || {},
        fsrs: this.studioState.fsrs || { cards: {}, reviewedToday: 0, lastDay: '' },
        drillStats: this.studioState.drillStats || { total: 0, correct: 0, streak: 0, bestStreak: 0 },
      });
    }
    return this.exportWire;
  }

  _readNotePlainText(relPath) {
    let text = this.noteTextCache.get(relPath);
    if (text !== undefined) return text;
    const raw = this._readOptionalText(path.join(this.workspaceRoot, relPath));
    text = raw.replace(/[#>*`|]/g, ' ').replace(/\s+/g, ' ').trim();
    this.noteTextCache.set(relPath, text);
    return text;
  }

  _ensureSearchIndex() {
    if (!this.searchDirty) return;
    const entries = [];
    for (const stage of this.snapshot.stages) {
      const nodeMap = this.stageNodeMaps.get(stage.id);
      for (const node of stage.nodes) {
        const entry = nodeMap.get(node.dirName);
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
          text: entry ? entry.plainText : '',
        });

        for (const note of node.notes) {
          entries.push({
            type: 'note',
            stageId: stage.id,
            stageLabel: `${stage.shortLabel} · ${node.title}`,
            nodeId: node.id,
            title: note.title,
            subtitle: `笔记 · ${note.name}`,
            path: note.path,
            text: this._readNotePlainText(note.path),
          });
        }
      }
    }

    for (const [bucket, items, label] of [
      ['paper', this.snapshot.papers.notes, '论文精读'],
      ['inbox', this.snapshot.inbox.notes, '草稿箱'],
    ]) {
      for (const item of items) {
        entries.push({
          type: bucket,
          title: item.title,
          subtitle: `${label} · ${item.name}`,
          path: item.path,
          text: this._readNotePlainText(item.path),
        });
      }
    }

    if (this.papersRaw) {
      entries.push({
        type: 'doc',
        title: '必读与前沿论文总目',
        subtitle: '论文精读与复现',
        path: 'papers/README.md',
        text: this.papersRaw.replace(/[#>*`|]/g, ' ').replace(/\s+/g, ' ').trim(),
      });
    }
    if (this.githubRaw) {
      entries.push({
        type: 'doc',
        title: 'GitHub 开源学习与复现资源总库',
        subtitle: 'GitHub 资源库',
        path: 'GITHUB_RESOURCES.md',
        text: this.githubRaw.replace(/[#>*`|]/g, ' ').replace(/\s+/g, ' ').trim(),
      });
    }

    this.searchIndex.build(entries);
    this.searchDirty = false;
  }

  searchWire(query) {
    this.ensureInitialized();
    this._ensureSearchIndex();
    return this.searchIndex.search(query);
  }

  getFileWire(relPath) {
    this.ensureInitialized();
    const target = resolveWorkspacePath(this.workspaceRoot, relPath, 'read');
    if (!target) return null;

    const cached = this.fileCache.get(target.normalized);
    if (cached) {
      // Refresh LRU order
      this.fileCache.delete(target.normalized);
      this.fileCache.set(target.normalized, cached);
      return cached.wire;
    }

    let stat;
    try {
      stat = fs.statSync(target.abs);
      if (!stat.isFile()) return null;
    } catch {
      return null;
    }

    const rawContent = fs.readFileSync(target.abs, 'utf8');
    const payload = buildFilePayload(this.workspaceRoot, target.normalized, target.abs, {
      rawContent,
      mtimeIso: stat.mtime.toISOString(),
    });
    const wire = createWireEntry(payload);

    if (this.fileCache.size >= this.maxFileCache) {
      const oldest = this.fileCache.keys().next().value;
      this.fileCache.delete(oldest);
    }
    this.fileCache.set(target.normalized, { mtimeMs: stat.mtimeMs, size: stat.size, payload, wire });
    return wire;
  }

  getFilePayload(relPath) {
    const wire = this.getFileWire(relPath);
    return wire ? wire.data : null;
  }

  renderMarkdownWire(filePath, rawMarkdown) {
    const key = `${filePath}\0${rawMarkdown}`;
    const cached = this.renderCache.get(key);
    if (cached) {
      this.renderCache.delete(key);
      this.renderCache.set(key, cached);
      return cached;
    }

    let mdBody = rawMarkdown;
    if (rawMarkdown.startsWith('---')) {
      mdBody = parseFrontmatterFast(rawMarkdown).content;
    }

    const html = renderMarkdown(this.workspaceRoot, mdBody, {
      filePath,
      isPaperTable: filePath === 'papers/README.md',
    });
    const wire = createWireEntry({ html });

    if (this.renderCache.size >= this.maxRenderCache) {
      const oldest = this.renderCache.keys().next().value;
      this.renderCache.delete(oldest);
    }
    this.renderCache.set(key, wire);
    return wire;
  }

  getStaticAssetWire(absPath, contentType, cacheControl) {
    const cached = this.staticCache.get(absPath);
    if (cached) return cached;

    let stat;
    try {
      stat = fs.statSync(absPath);
      if (!stat.isFile()) return null;
    } catch {
      return null;
    }

    const raw = fs.readFileSync(absPath);
    const wire = createWireEntry(raw, { contentType, cacheControl });
    this.staticCache.set(absPath, wire);
    return wire;
  }

  /**
   * Staged non-blocking warmup so workspace/bootstrap is hot immediately and search index warms cleanly afterward.
   */
  warmup() {
    this.ensureInitialized();
    this._ensureFsrsCards();
    this.getBootstrapWire();
    const timer = setTimeout(() => {
      try {
        this._ensureSearchIndex();
      } catch {
        // lazy fallback on first search
      }
    }, 20);
    if (timer.unref) timer.unref();
  }
}

export function createWorkspaceEngine(workspaceRoot, options) {
  return new WorkspaceEngine(workspaceRoot, options);
}
