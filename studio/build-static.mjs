import fs from 'node:fs';
import fsp from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import crypto from 'node:crypto';
import { performance } from 'node:perf_hooks';
import { Worker } from 'node:worker_threads';
import { fileURLToPath } from 'node:url';
import {
  STAGES,
  assembleWorkspaceSnapshot,
  buildFilePayload,
  buildNodeEntryFromDisk,
  buildStageFromBaseRecords,
  countPaperCheckboxes,
  listDirFiles,
  parseGithubResources,
  parsePaperLibrary,
  readGlossary,
  readRepoAbsorptions,
  readStudioState,
  resolveWorkspacePath,
} from './lib/workspace.mjs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const STUDIO_ROOT = __dirname;
const WORKSPACE_ROOT = path.resolve(STUDIO_ROOT, '..');
const PUBLIC_DIR = path.join(STUDIO_ROOT, 'public');
const NODE_MODULES_DIR = path.join(STUDIO_ROOT, 'node_modules');
const DIST_DIR = path.join(WORKSPACE_ROOT, 'dist');
const CACHE_DIR = path.join(STUDIO_ROOT, '.cache');
const CACHE_FILE = path.join(CACHE_DIR, 'build-cache.json');
const RENDER_WORKER_URL = new URL('./lib/render-worker.mjs', import.meta.url);
const CACHE_SCHEMA_VERSION = 3;

const CLEAN_BUILD = process.argv.includes('--clean');

function sha1(str) {
  return crypto.createHash('sha1').update(str).digest('hex');
}

function getCodeFingerprint() {
  const codeFiles = [
    path.join(STUDIO_ROOT, 'build-static.mjs'),
    path.join(STUDIO_ROOT, 'lib', 'workspace.mjs'),
    path.join(STUDIO_ROOT, 'lib', 'render-worker.mjs'),
  ];
  return codeFiles
    .map((f) => {
      try {
        const st = fs.statSync(f);
        return `${path.basename(f)}:${st.mtimeMs}:${st.size}`;
      } catch {
        return '';
      }
    })
    .join('|');
}

function loadCache(codeFingerprint) {
  if (CLEAN_BUILD) return null;
  try {
    const parsed = JSON.parse(fs.readFileSync(CACHE_FILE, 'utf8'));
    if (parsed.schemaVersion !== CACHE_SCHEMA_VERSION || parsed.codeFingerprint !== codeFingerprint) {
      return null;
    }
    if (!fs.existsSync(path.join(DIST_DIR, 'index.html')) || !fs.existsSync(path.join(DIST_DIR, 'data', 'workspace.json'))) {
      return null;
    }
    return parsed;
  } catch {
    return null;
  }
}

function collectFilesRecursive(srcDir, destRelPrefix, outList) {
  let entries;
  try {
    entries = fs.readdirSync(srcDir, { withFileTypes: true });
  } catch {
    return;
  }
  for (const entry of entries) {
    const srcPath = path.join(srcDir, entry.name);
    const destRel = destRelPrefix ? `${destRelPrefix}/${entry.name}` : entry.name;
    if (entry.isDirectory()) {
      collectFilesRecursive(srcPath, destRel, outList);
    } else if (entry.isFile()) {
      outList.push({ srcPath, destRel });
    }
  }
}

async function ensureDirs(filePaths) {
  const dirs = new Set();
  for (const fp of filePaths) {
    dirs.add(path.dirname(fp));
  }
  await Promise.all([...dirs].map((d) => fsp.mkdir(d, { recursive: true })));
}

function readCachedPlainText(absPath, relPath, metaCache) {
  let stat;
  try {
    stat = fs.statSync(absPath);
  } catch {
    return '';
  }
  const key = `plain:${relPath}`;
  const cached = metaCache[key];
  if (cached && cached.mtimeMs === stat.mtimeMs && cached.size === stat.size) {
    return cached.text;
  }
  const raw = fs.readFileSync(absPath, 'utf8');
  const text = raw.replace(/[#>*`|]/g, ' ').replace(/\s+/g, ' ').trim();
  metaCache[key] = { mtimeMs: stat.mtimeMs, size: stat.size, text };
  return text;
}

function buildWorkspaceSinglePass(metaCache) {
  const stageNodeEntries = new Map();
  const stages = [];

  for (const stageMeta of STAGES) {
    const stageDir = path.join(WORKSPACE_ROOT, stageMeta.id);
    const nodeEntries = new Map();
    let dirEntries = [];
    try {
      dirEntries = fs.readdirSync(stageDir, { withFileTypes: true });
    } catch {
      dirEntries = [];
    }
    const nodeDirs = dirEntries
      .filter((d) => d.isDirectory() && !d.name.startsWith('.') && !d.name.startsWith('_'))
      .sort((a, b) => a.name.localeCompare(b.name));

    const baseRecords = [];
    for (const dirEntry of nodeDirs) {
      const entry = buildNodeEntryFromDisk(WORKSPACE_ROOT, stageMeta, dirEntry.name, { metaCache });
      if (entry) {
        nodeEntries.set(dirEntry.name, entry);
        baseRecords.push(entry.baseRecord);
      }
    }
    stageNodeEntries.set(stageMeta.id, nodeEntries);
    stages.push(buildStageFromBaseRecords(stageMeta, baseRecords));
  }

  const studioState = readStudioState(WORKSPACE_ROOT);
  const papersDir = path.join(WORKSPACE_ROOT, 'papers');
  const inboxDir = path.join(WORKSPACE_ROOT, 'inbox');
  const papersReadmePath = path.join(papersDir, 'README.md');
  const githubResourcesPath = path.join(WORKSPACE_ROOT, 'GITHUB_RESOURCES.md');

  let papersRaw = '';
  let papersChecklist = { total: 0, checked: 0 };
  let papersPlainText = '';
  let papersCachedObj = null;
  try {
    const pStat = fs.statSync(papersReadmePath);
    const pKey = 'meta:papers/README.md';
    const pc = metaCache[pKey];
    if (pc && pc.mtimeMs === pStat.mtimeMs && pc.size === pStat.size) {
      papersChecklist = pc.checklist;
      papersPlainText = pc.plainText;
      papersCachedObj = pc.parsed;
    } else {
      papersRaw = fs.readFileSync(papersReadmePath, 'utf8');
      papersChecklist = papersRaw ? countPaperCheckboxes(papersRaw) : { total: 0, checked: 0 };
      papersPlainText = papersRaw.replace(/[#>*`|]/g, ' ').replace(/\s+/g, ' ').trim();
      metaCache[pKey] = { mtimeMs: pStat.mtimeMs, size: pStat.size, checklist: papersChecklist, plainText: papersPlainText, parsed: null };
    }
  } catch {
    // optional
  }

  let githubRaw = '';
  let githubPlainText = '';
  let resourcesCachedObj = null;
  try {
    const gStat = fs.statSync(githubResourcesPath);
    const gKey = 'meta:GITHUB_RESOURCES.md';
    const gc = metaCache[gKey];
    if (gc && gc.mtimeMs === gStat.mtimeMs && gc.size === gStat.size) {
      githubPlainText = gc.plainText;
      resourcesCachedObj = gc.parsed;
    } else {
      githubRaw = fs.readFileSync(githubResourcesPath, 'utf8');
      githubPlainText = githubRaw.replace(/[#>*`|]/g, ' ').replace(/\s+/g, ' ').trim();
      metaCache[gKey] = { mtimeMs: gStat.mtimeMs, size: gStat.size, plainText: githubPlainText, parsed: null };
    }
  } catch {
    // optional
  }

  const paperNotes = listDirFiles(WORKSPACE_ROOT, papersDir, { onlyMarkdown: true, excludeNames: ['README.md'], metaCache });
  const inboxNotes = listDirFiles(WORKSPACE_ROOT, inboxDir, { onlyMarkdown: true, excludeNames: ['README.md'], metaCache });

  const validNodeIds = new Set();
  for (const st of stages) {
    for (const n of st.nodes) validNodeIds.add(n.id);
  }
  const nodeIdsSig = [...validNodeIds].sort().join(',');
  let resources;
  if (resourcesCachedObj && resourcesCachedObj.sig === nodeIdsSig) {
    resources = resourcesCachedObj.items;
  } else {
    if (!githubRaw && fs.existsSync(githubResourcesPath)) githubRaw = fs.readFileSync(githubResourcesPath, 'utf8');
    resources = parseGithubResources(githubRaw, validNodeIds);
    if (metaCache['meta:GITHUB_RESOURCES.md']) {
      metaCache['meta:GITHUB_RESOURCES.md'].parsed = { sig: nodeIdsSig, items: resources };
    }
  }
  let papers;
  if (papersCachedObj && papersCachedObj.sig === nodeIdsSig) {
    papers = papersCachedObj.items;
  } else {
    if (!papersRaw && fs.existsSync(papersReadmePath)) papersRaw = fs.readFileSync(papersReadmePath, 'utf8');
    papers = parsePaperLibrary(papersRaw, validNodeIds);
    if (metaCache['meta:papers/README.md']) {
      metaCache['meta:papers/README.md'].parsed = { sig: nodeIdsSig, items: papers };
    }
  }

  const snapshot = assembleWorkspaceSnapshot(stages, {
    studioState,
    papersChecklist,
    paperNotes,
    inboxNotes,
    resources,
    papers,
  });

  // Build search corpus from already-analyzed single-pass records (zero re-reads of 66 index.md)
  const corpus = [];
  const fsrsCards = [];

  for (const stage of snapshot.stages) {
    const nodeEntries = stageNodeEntries.get(stage.id);
    for (const node of stage.nodes) {
      const entry = nodeEntries.get(node.dirName);
      corpus.push({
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

      if (entry) {
        for (const q of entry.quizCardsRaw) {
          fsrsCards.push({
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

      for (const note of node.notes) {
        corpus.push({
          type: 'note',
          stageId: stage.id,
          stageLabel: `${stage.shortLabel} · ${node.title}`,
          nodeId: node.id,
          title: note.title,
          subtitle: `笔记 · ${note.name}`,
          path: note.path,
          text: readCachedPlainText(path.join(WORKSPACE_ROOT, note.path), note.path, metaCache),
        });
      }
    }
  }

  for (const [bucket, items, label] of [
    ['paper', snapshot.papers.notes, '论文精读'],
    ['inbox', snapshot.inbox.notes, '草稿箱'],
  ]) {
    for (const item of items) {
      corpus.push({
        type: bucket,
        title: item.title,
        subtitle: `${label} · ${item.name}`,
        path: item.path,
        text: readCachedPlainText(path.join(WORKSPACE_ROOT, item.path), item.path, metaCache),
      });
    }
  }

  if (papersPlainText) {
    corpus.push({
      type: 'doc',
      title: '必读与前沿论文总目',
      subtitle: '论文精读与复现',
      path: 'papers/README.md',
      text: papersPlainText,
    });
  }
  if (githubPlainText) {
    corpus.push({
      type: 'doc',
      title: 'GitHub 开源学习与复现资源总库',
      subtitle: 'GitHub 资源库',
      path: 'GITHUB_RESOURCES.md',
      text: githubPlainText,
    });
  }

  const glossary = readGlossary(WORKSPACE_ROOT);
  for (const t of glossary.terms || []) {
    fsrsCards.push({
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

  const repoAbsorptions = readRepoAbsorptions(WORKSPACE_ROOT);
  return { snapshot, corpus, fsrsCards, glossary, repoAbsorptions };
}

function collectExportPaths(snapshot) {
  const paths = new Set([
    'README.md',
    'ROADMAP.md',
    'PROGRESS.md',
    'GITHUB_RESOURCES.md',
    'papers/README.md',
    'inbox/README.md',
    'templates/publish-to-site.md',
  ]);

  for (const stage of snapshot.stages) {
    paths.add(stage.readmePath);
    for (const node of stage.nodes) {
      paths.add(node.indexPath);
      for (const note of node.notes) paths.add(note.path);
      for (const lab of node.labs) paths.add(lab.path);
    }
  }
  for (const p of snapshot.papers.notes) paths.add(p.path);
  for (const i of snapshot.inbox.notes) paths.add(i.path);
  return [...paths];
}

function runWorker(tasks) {
  return new Promise((resolve, reject) => {
    const worker = new Worker(RENDER_WORKER_URL, {
      workerData: { workspaceRoot: WORKSPACE_ROOT, tasks, staticMode: true },
    });
    worker.on('message', (msg) => {
      if (msg.ok) resolve(msg.count);
      else reject(new Error(msg.error || 'Worker failed'));
    });
    worker.on('error', reject);
    worker.on('exit', (code) => {
      if (code !== 0) reject(new Error(`Render worker exited with code ${code}`));
    });
  });
}

async function renderDocuments(dirtyTasks) {
  if (dirtyTasks.length === 0) return;

  await ensureDirs(dirtyTasks.map((t) => t.outPath));

  // Small incremental batches run inline with zero worker-spawn overhead
  if (dirtyTasks.length < 16) {
    await Promise.all(
      dirtyTasks.map(async (task) => {
        const rawContent = await fsp.readFile(task.abs, 'utf8');
        const payload = buildFilePayload(WORKSPACE_ROOT, task.normalized, task.abs, {
          staticMode: true,
          rawContent,
          mtimeIso: task.mtimeIso,
        });
        await fsp.writeFile(task.outPath, JSON.stringify(payload), 'utf8');
      })
    );
    return;
  }

  // LPT scheduling: sort largest markdown/code files first and distribute round-robin across CPU workers
  const sorted = [...dirtyTasks].sort((a, b) => {
    const aWeight = a.normalized.endsWith('.md') ? a.size * 6 : a.size;
    const bWeight = b.normalized.endsWith('.md') ? b.size * 6 : b.size;
    return bWeight - aWeight;
  });

  const cpuCount = os.cpus().length || 4;
  const workerCount = Math.min(cpuCount, 8, Math.max(2, Math.ceil(sorted.length / 24)));
  const buckets = Array.from({ length: workerCount }, () => []);
  for (let i = 0; i < sorted.length; i += 1) {
    buckets[i % workerCount].push(sorted[i]);
  }
  await Promise.all(buckets.filter((b) => b.length > 0).map((b) => runWorker(b)));
}

function minifyCss(css) {
  let out = '';
  const n = css.length;
  let i = 0;
  let pendingSpace = false;

  while (i < n) {
    const ch = css[i];
    // Preserve string literals verbatim
    if (ch === '"' || ch === "'") {
      if (pendingSpace) {
        out += ' ';
        pendingSpace = false;
      }
      const quote = ch;
      let j = i + 1;
      while (j < n) {
        if (css[j] === '\\') {
          j += 2;
          continue;
        }
        if (css[j] === quote) {
          j += 1;
          break;
        }
        j += 1;
      }
      out += css.slice(i, j);
      i = j;
      continue;
    }
    // Strip CSS block comments
    if (ch === '/' && css[i + 1] === '*') {
      const end = css.indexOf('*/', i + 2);
      i = end === -1 ? n : end + 2;
      continue;
    }
    // Collapse whitespace
    if (ch === ' ' || ch === '\t' || ch === '\r' || ch === '\n' || ch === '\f') {
      pendingSpace = out.length > 0;
      i += 1;
      continue;
    }
    // Drop space before structural punctuation (keep space before ':' to preserve descendant pseudo-selectors!)
    if (ch === '{' || ch === '}' || ch === ';' || ch === ',' || ch === '>') {
      pendingSpace = false;
      if (ch === '}' && out.endsWith(';')) {
        out = out.slice(0, -1);
      }
      out += ch;
      i += 1;
      while (i < n && (css[i] === ' ' || css[i] === '\t' || css[i] === '\r' || css[i] === '\n' || css[i] === '\f')) {
        i += 1;
      }
      continue;
    }
    if (pendingSpace) {
      out += ' ';
      pendingSpace = false;
    }
    out += ch;
    i += 1;
  }
  return out.trim();
}

function injectStaticBootstrap(indexHtml, buildVersion) {
  const headPayload = `<link rel="preload" href="./data/workspace.json" as="fetch" crossorigin />\n  <script>window.__STUDIO_STATIC__=true;window.__STUDIO_BUILD__=${JSON.stringify(
    buildVersion
  )};window.__STUDIO_WS_PROMISE__=fetch("./data/workspace.json").then(function(r){return r.ok?r.json():null}).catch(function(){return null});</script>`;

  let out = indexHtml
    .replaceAll('"./styles.css"', `"./styles.css?v=${buildVersion}"`)
    .replaceAll('"./widgets-extra.css"', `"./widgets-extra.css?v=${buildVersion}"`)
    .replaceAll('"./app.js"', `"./app.js?v=${buildVersion}"`);

  if (out.includes('<script id="studio-head-bootstrap"></script>')) {
    return out.replace('<script id="studio-head-bootstrap"></script>', headPayload);
  }
  if (out.includes('<script id="studio-bootstrap"></script>')) {
    return out.replace('<script id="studio-bootstrap"></script>', headPayload);
  }
  return out.replace(
    `<script type="module" src="./app.js?v=${buildVersion}"></script>`,
    `${headPayload}\n  <script type="module" src="./app.js?v=${buildVersion}"></script>`
  );
}

async function main() {
  const t0 = performance.now();
  const codeFingerprint = getCodeFingerprint();
  const prevCache = loadCache(codeFingerprint);
  const isIncremental = Boolean(prevCache);

  if (CLEAN_BUILD) {
    fs.rmSync(DIST_DIR, { recursive: true, force: true });
  }
  fs.mkdirSync(DIST_DIR, { recursive: true });

  const metaCache = prevCache?.metaCache ? { ...prevCache.metaCache } : {};
  const prevCopyManifest = prevCache?.copyManifest || {};
  const prevFileManifest = prevCache?.fileManifest || {};
  const prevJsonHashes = prevCache?.jsonHashes || {};

  // 1. Collect all public & vendor static copy jobs
  const copyJobs = [];
  collectFilesRecursive(PUBLIC_DIR, '', copyJobs);
  copyJobs.push({
    srcPath: path.join(NODE_MODULES_DIR, 'katex', 'dist', 'katex.min.css'),
    destRel: 'vendor/katex/katex.min.css',
  });
  collectFilesRecursive(path.join(NODE_MODULES_DIR, 'katex', 'dist', 'fonts'), 'vendor/katex/fonts', copyJobs);
  for (const css of ['github.min.css', 'github-dark-dimmed.min.css']) {
    copyJobs.push({
      srcPath: path.join(NODE_MODULES_DIR, 'highlight.js', 'styles', css),
      destRel: `vendor/hljs-styles/${css}`,
    });
  }
  copyJobs.push({
    srcPath: path.join(NODE_MODULES_DIR, 'mermaid', 'dist', 'mermaid.min.js'),
    destRel: 'vendor/mermaid/mermaid.min.js',
  });

  const nextCopyManifest = {};
  const copyToRun = [];
  let indexJob = null;
  let swJob = null;
  for (const job of copyJobs) {
    const st = fs.statSync(job.srcPath);
    const prev = prevCopyManifest[job.destRel];
    const destAbs = path.join(DIST_DIR, job.destRel);
    nextCopyManifest[job.destRel] = { mtimeMs: st.mtimeMs, size: st.size };
    if (job.destRel === 'index.html') {
      indexJob = { ...job, destAbs, changed: !(isIncremental && prev && prev.mtimeMs === st.mtimeMs && prev.size === st.size && fs.existsSync(destAbs)) };
      continue;
    }
    if (job.destRel === 'sw.js') {
      swJob = { ...job, destAbs, changed: !(isIncremental && prev && prev.mtimeMs === st.mtimeMs && prev.size === st.size && fs.existsSync(destAbs)) };
      continue;
    }
    if (isIncremental && prev && prev.mtimeMs === st.mtimeMs && prev.size === st.size && fs.existsSync(destAbs)) {
      continue;
    }
    copyToRun.push({ ...job, destAbs });
  }

  // 2. Single-pass workspace metadata, search corpus, FSRS cards, glossary, repos
  const { snapshot, corpus, fsrsCards, glossary, repoAbsorptions } = buildWorkspaceSinglePass(metaCache);

  // 3. Diff all exportable document payloads against previous manifest
  const filePaths = collectExportPaths(snapshot);
  const nextFileManifest = {};
  const dirtyDocs = [];
  let exportedCount = 0;

  for (const relPath of filePaths) {
    const resolved = resolveWorkspacePath(WORKSPACE_ROOT, relPath, 'read');
    if (!resolved) continue;
    let stat;
    try {
      stat = fs.statSync(resolved.abs);
      if (!stat.isFile()) continue;
    } catch {
      continue;
    }
    exportedCount += 1;
    const outPath = path.join(DIST_DIR, 'data', 'files', `${resolved.normalized}.json`);
    const prev = prevFileManifest[resolved.normalized];
    nextFileManifest[resolved.normalized] = { mtimeMs: stat.mtimeMs, size: stat.size };
    if (isIncremental && prev && prev.mtimeMs === stat.mtimeMs && prev.size === stat.size && fs.existsSync(outPath)) {
      continue;
    }
    dirtyDocs.push({
      normalized: resolved.normalized,
      abs: resolved.abs,
      outPath,
      size: stat.size,
      mtimeIso: stat.mtime.toISOString(),
    });
  }

  // 4. Write aggregate JSON files only when changed (canonical hash check)
  const nextJsonHashes = {};
  const dataDir = path.join(DIST_DIR, 'data');
  fs.mkdirSync(dataDir, { recursive: true });

  const wsForHash = { ...snapshot, generatedAt: '' };
  const aggregateSpecs = [
    ['workspace.json', snapshot, sha1(JSON.stringify(wsForHash))],
    ['search-index.json', corpus, null],
    ['glossary.json', glossary, null],
    ['repo-absorptions.json', repoAbsorptions, null],
    ['fsrs-cards.json', { cards: fsrsCards }, null],
  ];

  const jsonWrites = [];
  let jsonWrittenCount = 0;
  for (const [name, data, preHash] of aggregateSpecs) {
    const outPath = path.join(dataDir, name);
    const serialized = preHash ? null : JSON.stringify(data);
    const hash = preHash || sha1(serialized);
    nextJsonHashes[name] = hash;
    if (isIncremental && prevJsonHashes[name] === hash && fs.existsSync(outPath)) {
      continue;
    }
    jsonWrittenCount += 1;
    jsonWrites.push(fsp.writeFile(outPath, serialized || JSON.stringify(data), 'utf8'));
  }

  // Deterministic content version for Service Worker cache invalidation on GitHub Pages
  const buildVersion = sha1(
    JSON.stringify({
      copy: nextCopyManifest,
      files: nextFileManifest,
      json: nextJsonHashes,
    })
  ).slice(0, 12);
  const versionChanged = !isIncremental || prevCache?.buildVersion !== buildVersion;

  if (indexJob && (indexJob.changed || versionChanged)) {
    copyToRun.push(indexJob);
  }
  if (swJob && (swJob.changed || versionChanged)) {
    copyToRun.push(swJob);
  }

  // Execute changed copies + CSS minification + SW/HTML version stamping in parallel
  const copyPromise = (async () => {
    if (copyToRun.length > 0) {
      await ensureDirs(copyToRun.map((c) => c.destAbs));
      await Promise.all(
        copyToRun.map(async (c) => {
          if (c.destRel === 'index.html') {
            const html = await fsp.readFile(c.srcPath, 'utf8');
            await fsp.writeFile(c.destAbs, injectStaticBootstrap(html, buildVersion), 'utf8');
          } else if (c.destRel === 'sw.js') {
            const sw = await fsp.readFile(c.srcPath, 'utf8');
            await fsp.writeFile(c.destAbs, sw.replace(/__STUDIO_BUILD_VERSION__/g, buildVersion), 'utf8');
          } else if (c.destRel === 'styles.css' || c.destRel === 'widgets-extra.css') {
            const css = await fsp.readFile(c.srcPath, 'utf8');
            await fsp.writeFile(c.destAbs, minifyCss(css), 'utf8');
          } else {
            await fsp.copyFile(c.srcPath, c.destAbs);
          }
        })
      );
    }
    const nojekyllPath = path.join(DIST_DIR, '.nojekyll');
    if (!fs.existsSync(nojekyllPath)) {
      await fsp.writeFile(nojekyllPath, '', 'utf8');
    }
  })();

  // 5. Remove orphaned files from previous incremental manifest
  const orphanDeletes = [];
  if (isIncremental) {
    for (const oldRel of Object.keys(prevFileManifest)) {
      if (!(oldRel in nextFileManifest)) {
        const p = path.join(DIST_DIR, 'data', 'files', `${oldRel}.json`);
        orphanDeletes.push(fsp.rm(p, { force: true }));
      }
    }
    for (const oldCopy of Object.keys(prevCopyManifest)) {
      if (!(oldCopy in nextCopyManifest)) {
        orphanDeletes.push(fsp.rm(path.join(DIST_DIR, oldCopy), { force: true }));
      }
    }
  }

  await Promise.all([copyPromise, renderDocuments(dirtyDocs), ...jsonWrites, ...orphanDeletes]);

  // 6. Save persistent build cache outside dist/ only when anything changed
  const anythingChanged =
    !isIncremental ||
    copyToRun.length > 0 ||
    dirtyDocs.length > 0 ||
    jsonWrittenCount > 0 ||
    orphanDeletes.length > 0 ||
    versionChanged;
  if (anythingChanged) {
    await fsp.mkdir(CACHE_DIR, { recursive: true });
    await fsp.writeFile(
      CACHE_FILE,
      JSON.stringify({
        schemaVersion: CACHE_SCHEMA_VERSION,
        codeFingerprint,
        buildVersion,
        metaCache,
        copyManifest: nextCopyManifest,
        fileManifest: nextFileManifest,
        jsonHashes: nextJsonHashes,
      }),
      'utf8'
    );
  }

  const elapsedMs = performance.now() - t0;
  const elapsedLabel = elapsedMs < 1000 ? `${elapsedMs.toFixed(1)}ms` : `${(elapsedMs / 1000).toFixed(2)}s`;
  const modeTag = isIncremental
    ? `增量构建 · 重渲染 ${dirtyDocs.length}/${exportedCount} 份 · 复制 ${copyToRun.length} 静态 · 更新 ${jsonWrittenCount} 索引`
    : `全量并行构建 (${Math.min(os.cpus().length || 4, 8)} 线程)`;
  console.log(`✓ 静态 GitHub Pages 站点构建完成 (${elapsedLabel} · ${modeTag})`);
  console.log(`  输出目录: ${DIST_DIR}`);
  console.log(
    `  已预渲染: ${snapshot.stages.length} 个阶段 / ${snapshot.totals.nodes} 个节点 / ${exportedCount} 份文档 / ${corpus.length} 条全文检索索引`
  );
}

main().catch((err) => {
  console.error('[build-static error]', err);
  process.exit(1);
});
