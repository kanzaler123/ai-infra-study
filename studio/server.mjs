import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import matter from 'gray-matter';
import {
  STAGE_IDS,
  VALID_STATUSES,
  buildFilePayload,
  buildSearchCorpus,
  buildWorkspaceSnapshot,
  canDeletePath,
  exportProgressSnapshot,
  readStudioState,
  renderMarkdown,
  resolveWorkspacePath,
  writeStudioState,
} from './lib/workspace.mjs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const STUDIO_ROOT = __dirname;
const WORKSPACE_ROOT = path.resolve(STUDIO_ROOT, '..');
const PUBLIC_DIR = path.join(STUDIO_ROOT, 'public');
const NODE_MODULES_DIR = path.join(STUDIO_ROOT, 'node_modules');

const PORT = Number(process.env.STUDIO_PORT || process.env.PORT || 4322);
const HOST = '127.0.0.1';

const MIME_TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.mjs': 'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
  '.ttf': 'font/ttf',
  '.md': 'text/markdown; charset=utf-8',
  '.txt': 'text/plain; charset=utf-8',
};

function sendJson(res, status, data) {
  const body = JSON.stringify(data);
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': 'no-store',
  });
  res.end(body);
}

function sendError(res, status, message) {
  sendJson(res, status, { error: message });
}

async function readBody(req) {
  const chunks = [];
  let total = 0;
  for await (const chunk of req) {
    total += chunk.length;
    if (total > 5 * 1024 * 1024) throw new Error('Payload too large');
    chunks.push(chunk);
  }
  const raw = Buffer.concat(chunks).toString('utf8');
  return raw ? JSON.parse(raw) : {};
}

function updateFrontmatterStatus(markdown, newStatus) {
  const fmMatch = markdown.match(/^(---\r?\n)([\s\S]*?)(\r?\n---)/);
  if (!fmMatch) throw new Error('缺少 YAML Frontmatter，无法更新 status');
  const [full, open, body, close] = fmMatch;
  const updatedBody = /^status:\s*.*$/m.test(body)
    ? body.replace(/^status:\s*.*$/m, `status: ${newStatus}`)
    : `${body}\nstatus: ${newStatus}`;
  return `${open}${updatedBody}${close}${markdown.slice(full.length)}`;
}

function syncProgressMdStatus(nodeId, newStatus) {
  const progressPath = path.join(WORKSPACE_ROOT, 'PROGRESS.md');
  if (!fs.existsSync(progressPath)) return;
  const content = fs.readFileSync(progressPath, 'utf8');
  const escapedId = nodeId.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const rowPattern = new RegExp(
    `(\\|\\s*\`${escapedId}\`\\s*\\|[^|]+\\|\\s*\`)(todo|learning|mastered)(\`\\s*\\|)`,
    'm'
  );
  if (rowPattern.test(content)) {
    const updated = content.replace(rowPattern, `$1${newStatus}$3`);
    if (updated !== content) fs.writeFileSync(progressPath, updated, 'utf8');
  }
}

function toggleCheckboxInFile(absPath, { index, checked, kind = 'task' }) {
  const raw = fs.readFileSync(absPath, 'utf8');
  const eol = raw.includes('\r\n') ? '\r\n' : '\n';
  const lines = raw.split(/\r?\n/);

  let seen = 0;
  let inFence = false;
  let changed = false;

  for (let i = 0; i < lines.length; i += 1) {
    const line = lines[i];
    if (/^\s*```/.test(line)) {
      inFence = !inFence;
      continue;
    }
    if (inFence) continue;

    if (kind === 'paper') {
      if (!line.trim().startsWith('|')) continue;
      if (/\|\s*`\[([ xX])\]`\s*\|\s*$/.test(line)) {
        if (seen === index) {
          lines[i] = line.replace(
            /\|\s*`\[([ xX])\]`\s*\|\s*$/,
            `| \`[${checked ? 'x' : ' '}]\` |`
          );
          changed = true;
          break;
        }
        seen += 1;
      }
    } else {
      const m = line.match(/^(\s*[-*]\s+\[)([ xX])(\]\s+.*)$/);
      if (m) {
        if (seen === index) {
          lines[i] = `${m[1]}${checked ? 'x' : ' '}${m[3]}`;
          changed = true;
          break;
        }
        seen += 1;
      }
    }
  }

  if (!changed) throw new Error(`未找到第 ${index} 个可勾选项`);
  fs.writeFileSync(absPath, lines.join(eol), 'utf8');
}

function sanitizeFilename(name) {
  const base = String(name || '')
    .trim()
    .replace(/\.md$/i, '')
    .replace(/[<>:"/\\|?*\x00-\x1f]/g, '-')
    .replace(/\s+/g, '-')
    .replace(/-+/g, '-')
    .replace(/^-|-$/g, '');
  return base || `note-${Date.now()}`;
}

function renderTemplate(templateKind, { title, stageId, nodeId }) {
  const today = new Date().toISOString().slice(0, 10);
  const templateMap = {
    concept: 'templates/concept-note.md',
    paper: 'templates/paper-note.md',
    lab: 'templates/lab-log.md',
  };

  if (templateKind === 'blank' || !templateMap[templateKind]) {
    return `# ${title || '新笔记'}\n\n- **日期**：\`${today}\`\n${
      stageId && nodeId ? `- **所属节点**：\`${stageId}/${nodeId}\`\n` : ''
    }\n---\n\n`;
  }

  const tplPath = path.join(WORKSPACE_ROOT, templateMap[templateKind]);
  if (!fs.existsSync(tplPath)) return `# ${title || '新笔记'}\n\n`;
  let tpl = fs.readFileSync(tplPath, 'utf8');
  tpl = tpl.replace(/YYYY-MM-DD/g, today);
  if (stageId && nodeId) tpl = tpl.replace(/<stage>\/<node-id>/g, `${stageId}/${nodeId}`);
  if (title) {
    tpl = tpl
      .replace(/<概念\/专题标题>/g, title)
      .replace(/<论文简称与标题>/g, title)
      .replace(/<Lab 名称>/g, title);
  }
  return tpl;
}

function runGlobalSearch(query) {
  const q = String(query || '').trim().toLowerCase();
  if (!q) return [];
  const snapshot = buildWorkspaceSnapshot(WORKSPACE_ROOT);
  const corpus = buildSearchCorpus(WORKSPACE_ROOT, snapshot);
  const hits = [];

  for (const item of corpus) {
    const hay = `${item.nodeId || ''} ${item.title} ${item.titleEn || ''} ${item.deliverable || ''} ${item.text}`.toLowerCase();
    if (!hay.includes(q)) continue;
    const pos = item.text.toLowerCase().indexOf(q);
    const snippet =
      pos !== -1
        ? item.text.slice(Math.max(0, pos - 36), pos + q.length + 72).trim()
        : item.deliverable || item.path;
    const titleHit = item.title.toLowerCase().includes(q) || (item.nodeId || '').includes(q);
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
  return hits.sort((a, b) => b.score - a.score).slice(0, 30);
}

function serveStaticFile(res, absPath) {
  if (!fs.existsSync(absPath) || !fs.statSync(absPath).isFile()) {
    res.writeHead(404);
    res.end('Not found');
    return;
  }
  const ext = path.extname(absPath).toLowerCase();
  res.writeHead(200, {
    'Content-Type': MIME_TYPES[ext] || 'application/octet-stream',
    'Cache-Control': absPath.includes('node_modules') ? 'public, max-age=86400' : 'no-store',
  });
  fs.createReadStream(absPath).pipe(res);
}

const server = http.createServer(async (req, res) => {
  try {
    const url = new URL(req.url || '/', `http://${HOST}:${PORT}`);
    const pathname = decodeURIComponent(url.pathname);

    if (pathname === '/api/workspace' && req.method === 'GET') {
      return sendJson(res, 200, buildWorkspaceSnapshot(WORKSPACE_ROOT));
    }

    if (pathname === '/api/render' && req.method === 'POST') {
      const body = await readBody(req);
      const raw = String(body.content || '');
      const filePath = String(body.path || '');
      let mdBody = raw;
      if (raw.startsWith('---')) {
        try {
          mdBody = matter(raw).content;
        } catch {
          mdBody = raw;
        }
      }
      const html = renderMarkdown(WORKSPACE_ROOT, mdBody, {
        filePath,
        isPaperTable: filePath === 'papers/README.md',
      });
      return sendJson(res, 200, { html });
    }

    if (pathname === '/api/file' && req.method === 'GET') {
      const target = resolveWorkspacePath(WORKSPACE_ROOT, url.searchParams.get('path'), 'read');
      if (!target || !fs.existsSync(target.abs) || !fs.statSync(target.abs).isFile()) {
        return sendError(res, 404, '文件不存在或路径不受允许');
      }
      return sendJson(res, 200, buildFilePayload(WORKSPACE_ROOT, target.normalized, target.abs));
    }

    if (pathname === '/api/file' && req.method === 'PUT') {
      const body = await readBody(req);
      const target = resolveWorkspacePath(WORKSPACE_ROOT, body.path, 'write');
      if (!target) return sendError(res, 403, '禁止写入该路径');
      if (typeof body.content !== 'string') return sendError(res, 400, '缺少 content');
      fs.mkdirSync(path.dirname(target.abs), { recursive: true });
      fs.writeFileSync(target.abs, body.content, 'utf8');

      const parts = target.normalized.split('/');
      if (STAGE_IDS.has(parts[0]) && parts.length === 3 && parts[2] === 'index.md') {
        try {
          const parsed = matter(body.content);
          if (parsed.data?.id && VALID_STATUSES.has(parsed.data?.status)) {
            syncProgressMdStatus(String(parsed.data.id), parsed.data.status);
          }
        } catch {
          // ignore malformed yaml while typing
        }
      }
      return sendJson(res, 200, {
        ok: true,
        file: buildFilePayload(WORKSPACE_ROOT, target.normalized, target.abs),
        workspace: buildWorkspaceSnapshot(WORKSPACE_ROOT),
      });
    }

    if (pathname === '/api/file' && req.method === 'DELETE') {
      const rel = url.searchParams.get('path');
      if (!canDeletePath(rel)) return sendError(res, 403, '仅允许删除节点笔记、论文精读或草稿箱文件');
      const target = resolveWorkspacePath(WORKSPACE_ROOT, rel, 'write');
      if (!target || !fs.existsSync(target.abs)) return sendError(res, 404, '文件不存在');
      fs.unlinkSync(target.abs);
      return sendJson(res, 200, { ok: true, workspace: buildWorkspaceSnapshot(WORKSPACE_ROOT) });
    }

    if (pathname === '/api/file/checkbox' && req.method === 'POST') {
      const body = await readBody(req);
      const target = resolveWorkspacePath(WORKSPACE_ROOT, body.path, 'write');
      if (!target || !fs.existsSync(target.abs)) return sendError(res, 404, '文件不存在');
      toggleCheckboxInFile(target.abs, {
        index: Number(body.index),
        checked: Boolean(body.checked),
        kind: body.kind === 'paper' ? 'paper' : 'task',
      });
      return sendJson(res, 200, {
        ok: true,
        file: buildFilePayload(WORKSPACE_ROOT, target.normalized, target.abs),
        workspace: buildWorkspaceSnapshot(WORKSPACE_ROOT),
      });
    }

    const statusMatch = pathname.match(/^\/api\/node\/([^/]+)\/([^/]+)\/status$/);
    if (statusMatch && req.method === 'POST') {
      const [, stageId, nodeId] = statusMatch;
      if (!STAGE_IDS.has(stageId)) return sendError(res, 400, '非法阶段 ID');
      const body = await readBody(req);
      if (!VALID_STATUSES.has(body.status)) {
        return sendError(res, 400, 'status 仅允许 todo | learning | mastered');
      }
      const rel = `${stageId}/${nodeId}/index.md`;
      const target = resolveWorkspacePath(WORKSPACE_ROOT, rel, 'write');
      if (!target || !fs.existsSync(target.abs)) return sendError(res, 404, '节点文件不存在');

      const raw = fs.readFileSync(target.abs, 'utf8');
      const next = updateFrontmatterStatus(raw, body.status);
      fs.writeFileSync(target.abs, next, 'utf8');
      syncProgressMdStatus(nodeId, body.status);
      return sendJson(res, 200, {
        ok: true,
        status: body.status,
        file: buildFilePayload(WORKSPACE_ROOT, target.normalized, target.abs),
        workspace: buildWorkspaceSnapshot(WORKSPACE_ROOT),
      });
    }

    const quizMatch = pathname.match(/^\/api\/node\/([^/]+)\/([^/]+)\/quiz$/);
    if (quizMatch && req.method === 'POST') {
      const [, stageId, nodeId] = quizMatch;
      if (!STAGE_IDS.has(stageId)) return sendError(res, 400, '非法阶段 ID');
      const body = await readBody(req);
      const qIdx = Number(body.quizIndex);
      if (!Number.isInteger(qIdx) || qIdx < 0) return sendError(res, 400, '非法自检题编号');
      const studioState = readStudioState(WORKSPACE_ROOT);
      const key = `${stageId}/${nodeId}`;
      const set = new Set(Array.isArray(studioState.quizPassed[key]) ? studioState.quizPassed[key].map(Number) : []);
      if (body.passed) set.add(qIdx);
      else set.delete(qIdx);
      studioState.quizPassed[key] = [...set].sort((a, b) => a - b);
      writeStudioState(WORKSPACE_ROOT, studioState);
      return sendJson(res, 200, { ok: true, workspace: buildWorkspaceSnapshot(WORKSPACE_ROOT) });
    }

    const labVerifyMatch = pathname.match(/^\/api\/node\/([^/]+)\/([^/]+)\/lab-verify$/);
    if (labVerifyMatch && req.method === 'POST') {
      const [, stageId, nodeId] = labVerifyMatch;
      if (!STAGE_IDS.has(stageId)) return sendError(res, 400, '非法阶段 ID');
      const body = await readBody(req);
      const studioState = readStudioState(WORKSPACE_ROOT);
      const key = `${stageId}/${nodeId}`;
      if (body.verified) studioState.labVerified[key] = true;
      else delete studioState.labVerified[key];
      writeStudioState(WORKSPACE_ROOT, studioState);
      return sendJson(res, 200, { ok: true, workspace: buildWorkspaceSnapshot(WORKSPACE_ROOT) });
    }

    if (pathname === '/api/sync/export' && req.method === 'GET') {
      return sendJson(res, 200, exportProgressSnapshot(WORKSPACE_ROOT));
    }

    if (pathname === '/api/sync/import' && req.method === 'POST') {
      const body = await readBody(req);
      let appliedStatuses = 0;
      let appliedCheckboxes = 0;

      if (body.statuses && typeof body.statuses === 'object') {
        for (const [key, nextStatus] of Object.entries(body.statuses)) {
          if (!VALID_STATUSES.has(nextStatus)) continue;
          const [stageId, nodeId] = String(key).split('/');
          if (!STAGE_IDS.has(stageId) || !nodeId) continue;
          const target = resolveWorkspacePath(WORKSPACE_ROOT, `${stageId}/${nodeId}/index.md`, 'write');
          if (!target || !fs.existsSync(target.abs)) continue;
          const raw = fs.readFileSync(target.abs, 'utf8');
          const next = updateFrontmatterStatus(raw, nextStatus);
          if (next !== raw) {
            fs.writeFileSync(target.abs, next, 'utf8');
            syncProgressMdStatus(nodeId, nextStatus);
            appliedStatuses += 1;
          }
        }
      }

      if (body.checkboxes && typeof body.checkboxes === 'object') {
        for (const [relPath, boxMap] of Object.entries(body.checkboxes)) {
          if (!boxMap || typeof boxMap !== 'object') continue;
          const target = resolveWorkspacePath(WORKSPACE_ROOT, relPath, 'write');
          if (!target || !fs.existsSync(target.abs)) continue;
          const kind = relPath === 'papers/README.md' ? 'paper' : 'task';
          for (const [idxStr, val] of Object.entries(boxMap)) {
            const idx = Number(idxStr);
            if (!Number.isInteger(idx) || idx < 0) continue;
            try {
              toggleCheckboxInFile(target.abs, { index: idx, checked: Boolean(val), kind });
              appliedCheckboxes += 1;
            } catch {
              // ignore out-of-range checkbox indices across versions
            }
          }
        }
      }

      const studioState = readStudioState(WORKSPACE_ROOT);
      if (body.quizPassed && typeof body.quizPassed === 'object') {
        for (const [k, arr] of Object.entries(body.quizPassed)) {
          if (Array.isArray(arr)) {
            studioState.quizPassed[k] = [...new Set(arr.map(Number).filter((x) => Number.isInteger(x) && x >= 0))].sort((a, b) => a - b);
          }
        }
      }
      if (body.labVerified && typeof body.labVerified === 'object') {
        for (const [k, v] of Object.entries(body.labVerified)) {
          if (v) studioState.labVerified[k] = true;
          else delete studioState.labVerified[k];
        }
      }
      writeStudioState(WORKSPACE_ROOT, studioState);

      return sendJson(res, 200, {
        ok: true,
        appliedStatuses,
        appliedCheckboxes,
        workspace: buildWorkspaceSnapshot(WORKSPACE_ROOT),
      });
    }

    if (pathname === '/api/notes/create' && req.method === 'POST') {
      const body = await readBody(req);
      const { scope, stageId, nodeId, filename, title, template } = body;
      const safeName = `${sanitizeFilename(filename || title)}.md`;
      let relPath = null;
      if (scope === 'node') {
        if (!STAGE_IDS.has(stageId) || !nodeId) return sendError(res, 400, '缺少阶段或节点参数');
        relPath = `${stageId}/${nodeId}/notes/${safeName}`;
      } else if (scope === 'paper') {
        relPath = `papers/${safeName}`;
      } else if (scope === 'inbox') {
        const prefix = new Date().toISOString().slice(0, 10);
        const finalName = safeName.startsWith(prefix) ? safeName : `${prefix}-${safeName}`;
        relPath = `inbox/${finalName}`;
      } else {
        return sendError(res, 400, '未知创建目录类型');
      }

      const target = resolveWorkspacePath(WORKSPACE_ROOT, relPath, 'write');
      if (!target) return sendError(res, 403, '路径不受允许');
      if (fs.existsSync(target.abs)) return sendError(res, 409, `文件已存在: ${relPath}`);

      const content = renderTemplate(template || 'blank', {
        title: title || safeName.replace(/\.md$/, ''),
        stageId,
        nodeId,
      });
      fs.mkdirSync(path.dirname(target.abs), { recursive: true });
      fs.writeFileSync(target.abs, content, 'utf8');
      return sendJson(res, 201, {
        ok: true,
        path: target.normalized,
        file: buildFilePayload(WORKSPACE_ROOT, target.normalized, target.abs),
        workspace: buildWorkspaceSnapshot(WORKSPACE_ROOT),
      });
    }

    if (pathname === '/api/progress/log' && req.method === 'POST') {
      const body = await readBody(req);
      const title = String(body.title || '').trim();
      const notes = String(body.body || '').trim();
      if (!title || !notes) return sendError(res, 400, '标题和内容不能为空');
      const progressPath = path.join(WORKSPACE_ROOT, 'PROGRESS.md');
      const raw = fs.readFileSync(progressPath, 'utf8');
      const today = new Date().toISOString().slice(0, 10);
      const bulletLines = notes
        .split(/\r?\n/)
        .map((l) => l.trim())
        .filter(Boolean)
        .map((l) => (l.startsWith('-') ? l : `- ${l}`))
        .join('\n');
      const entry = `\n### ${today} · ${title}\n${bulletLines}\n`;
      const marker = '## 二、学习日志（按时间倒序追加）';
      const idx = raw.indexOf(marker);
      let updated;
      if (idx !== -1) {
        const insertAt = raw.indexOf('\n### ', idx);
        updated = insertAt !== -1 ? `${raw.slice(0, insertAt)}${entry}${raw.slice(insertAt)}` : `${raw.trimEnd()}\n${entry}`;
      } else {
        updated = `${raw.trimEnd()}\n${entry}`;
      }
      fs.writeFileSync(progressPath, updated, 'utf8');
      return sendJson(res, 200, {
        ok: true,
        file: buildFilePayload(WORKSPACE_ROOT, 'PROGRESS.md', progressPath),
      });
    }

    if (pathname === '/api/search' && req.method === 'GET') {
      const q = url.searchParams.get('q') || '';
      return sendJson(res, 200, { results: runGlobalSearch(q) });
    }

    if (pathname.startsWith('/vendor/')) {
      const sub = pathname.slice('/vendor/'.length);
      if (sub.includes('..')) {
        res.writeHead(403);
        return res.end('Forbidden');
      }
      const vendorMappings = [
        ['katex/', path.join(NODE_MODULES_DIR, 'katex', 'dist')],
        ['mermaid/', path.join(NODE_MODULES_DIR, 'mermaid', 'dist')],
        ['hljs-styles/', path.join(NODE_MODULES_DIR, 'highlight.js', 'styles')],
      ];
      for (const [prefix, baseDir] of vendorMappings) {
        if (sub.startsWith(prefix)) {
          const candidate = path.resolve(baseDir, sub.slice(prefix.length));
          if (candidate.startsWith(baseDir)) return serveStaticFile(res, candidate);
        }
      }
      res.writeHead(404);
      return res.end('Vendor asset not found');
    }

    if (pathname === '/' || pathname === '/index.html') {
      return serveStaticFile(res, path.join(PUBLIC_DIR, 'index.html'));
    }
    const pubCandidate = path.resolve(PUBLIC_DIR, pathname.replace(/^\/+/, ''));
    if (pubCandidate.startsWith(PUBLIC_DIR) && fs.existsSync(pubCandidate) && fs.statSync(pubCandidate).isFile()) {
      return serveStaticFile(res, pubCandidate);
    }
    return serveStaticFile(res, path.join(PUBLIC_DIR, 'index.html'));
  } catch (err) {
    console.error('[Studio Error]', err);
    sendError(res, 500, err.message || 'Internal Server Error');
  }
});

server.listen(PORT, HOST, () => {
  console.log(`\n  AI Infra x Agent Infra Study Studio 已启动`);
  console.log(`  本地访问地址: http://${HOST}:${PORT}`);
  console.log(`  绑定工作区:   ${WORKSPACE_ROOT}\n`);
});
