import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  buildFilePayload,
  buildFsrsCardSeed,
  buildSearchCorpus,
  buildWorkspaceSnapshot,
  readGlossary,
  readRepoAbsorptions,
  resolveWorkspacePath,
} from './lib/workspace.mjs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const STUDIO_ROOT = __dirname;
const WORKSPACE_ROOT = path.resolve(STUDIO_ROOT, '..');
const PUBLIC_DIR = path.join(STUDIO_ROOT, 'public');
const NODE_MODULES_DIR = path.join(STUDIO_ROOT, 'node_modules');
const DIST_DIR = path.join(WORKSPACE_ROOT, 'dist');

function copyDirRecursive(src, dest) {
  fs.mkdirSync(dest, { recursive: true });
  for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
    const srcPath = path.join(src, entry.name);
    const destPath = path.join(dest, entry.name);
    if (entry.isDirectory()) {
      copyDirRecursive(srcPath, destPath);
    } else if (entry.isFile()) {
      fs.copyFileSync(srcPath, destPath);
    }
  }
}

function writeJson(filePath, data) {
  fs.mkdirSync(path.dirname(filePath), { recursive: true });
  fs.writeFileSync(filePath, JSON.stringify(data), 'utf8');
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

function main() {
  const t0 = Date.now();
  fs.rmSync(DIST_DIR, { recursive: true, force: true });
  fs.mkdirSync(DIST_DIR, { recursive: true });

  // 1. Copy public frontend assets & inject static-mode bootstrap into index.html
  copyDirRecursive(PUBLIC_DIR, DIST_DIR);
  const indexHtmlPath = path.join(DIST_DIR, 'index.html');
  let indexHtml = fs.readFileSync(indexHtmlPath, 'utf8');
  indexHtml = indexHtml.replace(
    '<script src="./vendor/mermaid/mermaid.min.js"></script>',
    '<script>window.__STUDIO_STATIC__ = true;</script>\n  <script src="./vendor/mermaid/mermaid.min.js"></script>'
  );
  fs.writeFileSync(indexHtmlPath, indexHtml, 'utf8');
  fs.writeFileSync(path.join(DIST_DIR, '.nojekyll'), '', 'utf8');

  // 2. Copy offline vendor bundles (KaTeX CSS + fonts, Highlight.js light/dark CSS, Mermaid)
  const katexDest = path.join(DIST_DIR, 'vendor', 'katex');
  fs.mkdirSync(katexDest, { recursive: true });
  fs.copyFileSync(
    path.join(NODE_MODULES_DIR, 'katex', 'dist', 'katex.min.css'),
    path.join(katexDest, 'katex.min.css')
  );
  copyDirRecursive(
    path.join(NODE_MODULES_DIR, 'katex', 'dist', 'fonts'),
    path.join(katexDest, 'fonts')
  );

  const hljsDest = path.join(DIST_DIR, 'vendor', 'hljs-styles');
  fs.mkdirSync(hljsDest, { recursive: true });
  for (const css of ['github.min.css', 'github-dark-dimmed.min.css']) {
    fs.copyFileSync(
      path.join(NODE_MODULES_DIR, 'highlight.js', 'styles', css),
      path.join(hljsDest, css)
    );
  }

  const mermaidDest = path.join(DIST_DIR, 'vendor', 'mermaid');
  fs.mkdirSync(mermaidDest, { recursive: true });
  fs.copyFileSync(
    path.join(NODE_MODULES_DIR, 'mermaid', 'dist', 'mermaid.min.js'),
    path.join(mermaidDest, 'mermaid.min.js')
  );

  // 3. Generate pre-rendered workspace JSON, every document JSON, and client search index
  const snapshot = buildWorkspaceSnapshot(WORKSPACE_ROOT);
  writeJson(path.join(DIST_DIR, 'data', 'workspace.json'), snapshot);

  const filePaths = collectExportPaths(snapshot);
  let exportedCount = 0;
  for (const relPath of filePaths) {
    const resolved = resolveWorkspacePath(WORKSPACE_ROOT, relPath, 'read');
    if (!resolved || !fs.existsSync(resolved.abs) || !fs.statSync(resolved.abs).isFile()) continue;
    const payload = buildFilePayload(WORKSPACE_ROOT, resolved.normalized, resolved.abs, { staticMode: true });
    writeJson(path.join(DIST_DIR, 'data', 'files', `${resolved.normalized}.json`), payload);
    exportedCount += 1;
  }

  const corpus = buildSearchCorpus(WORKSPACE_ROOT, snapshot);
  writeJson(path.join(DIST_DIR, 'data', 'search-index.json'), corpus);

  const glossary = readGlossary(WORKSPACE_ROOT);
  writeJson(path.join(DIST_DIR, 'data', 'glossary.json'), glossary);

  const repoAbsorptions = readRepoAbsorptions(WORKSPACE_ROOT);
  writeJson(path.join(DIST_DIR, 'data', 'repo-absorptions.json'), repoAbsorptions);

  const fsrsCards = buildFsrsCardSeed(WORKSPACE_ROOT, snapshot);
  writeJson(path.join(DIST_DIR, 'data', 'fsrs-cards.json'), { cards: fsrsCards });

  const elapsed = ((Date.now() - t0) / 1000).toFixed(2);
  console.log(`✓ 静态 GitHub Pages 站点构建完成 (${elapsed}s)`);
  console.log(`  输出目录: ${DIST_DIR}`);
  console.log(
    `  已预渲染: ${snapshot.stages.length} 个阶段 / ${snapshot.totals.nodes} 个节点 / ${exportedCount} 份文档 / ${corpus.length} 条全文检索索引`
  );
}

main();
