import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { performance } from 'node:perf_hooks';
import { execFile } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import {
  STAGE_IDS,
  VALID_STATUSES,
  canDeletePath,
  parseFrontmatterFast,
  readStudioState,
  resolveWorkspacePath,
  writeStudioState,
} from './lib/workspace.mjs';
import { createWorkspaceEngine, getEncodedBuffer } from './lib/engine.mjs';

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

const VENDOR_MAPPINGS = [
  ['katex/', path.join(NODE_MODULES_DIR, 'katex', 'dist')],
  ['mermaid/', path.join(NODE_MODULES_DIR, 'mermaid', 'dist')],
  ['hljs-styles/', path.join(NODE_MODULES_DIR, 'highlight.js', 'styles')],
];

const engine = createWorkspaceEngine(WORKSPACE_ROOT, { publicDir: PUBLIC_DIR, watch: true });

function serverTimingHeader(t0) {
  const dur = Math.max(0, performance.now() - t0);
  return `app;dur=${dur.toFixed(3)}`;
}

function sendJson(res, status, data, t0 = null) {
  const body = Buffer.from(JSON.stringify(data), 'utf8');
  const headers = {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': body.length,
    'Cache-Control': 'no-store',
  };
  if (t0 !== null) headers['Server-Timing'] = serverTimingHeader(t0);
  res.writeHead(status, headers);
  res.end(body);
}

function sendWire(req, res, status, wireEntry, t0 = null) {
  const inm = req.headers['if-none-match'];
  if (inm && inm === wireEntry.etag) {
    const headers = {
      ETag: wireEntry.etag,
      'Cache-Control': wireEntry.cacheControl,
    };
    if (t0 !== null) headers['Server-Timing'] = serverTimingHeader(t0);
    res.writeHead(304, headers);
    res.end();
    return;
  }

  const { buf, encoding } = getEncodedBuffer(wireEntry, req.headers['accept-encoding']);
  const headers = {
    'Content-Type': wireEntry.contentType,
    'Content-Length': buf.length,
    'Cache-Control': wireEntry.cacheControl,
    ETag: wireEntry.etag,
  };
  if (encoding) {
    headers['Content-Encoding'] = encoding;
    headers.Vary = 'Accept-Encoding';
  }
  if (t0 !== null) headers['Server-Timing'] = serverTimingHeader(t0);
  res.writeHead(status, headers);
  res.end(buf);
}

function sendError(res, status, message, t0 = null) {
  sendJson(res, status, { error: message }, t0);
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

function syncProgressMdStatusBatch(updates) {
  if (!updates || updates.length === 0) return;
  const progressPath = path.join(WORKSPACE_ROOT, 'PROGRESS.md');
  if (!fs.existsSync(progressPath)) return;
  const original = fs.readFileSync(progressPath, 'utf8');
  let content = original;
  for (const [nodeId, newStatus] of updates) {
    const escapedId = nodeId.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const rowPattern = new RegExp(
      `(\\|\\s*\`${escapedId}\`\\s*\\|[^|]+\\|\\s*\`)(todo|learning|mastered)(\`\\s*\\|)`,
      'm'
    );
    if (rowPattern.test(content)) {
      content = content.replace(rowPattern, `$1${newStatus}$3`);
    }
  }
  if (content !== original) {
    fs.writeFileSync(progressPath, content, 'utf8');
    engine.fileCache.delete('PROGRESS.md');
  }
}

function syncProgressMdStatus(nodeId, newStatus) {
  syncProgressMdStatusBatch([[nodeId, newStatus]]);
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

function toggleCheckboxesBatchInFile(absPath, boxEntries, kind = 'task') {
  const targetMap = new Map();
  for (const [idx, val] of boxEntries) {
    targetMap.set(idx, Boolean(val));
  }
  if (targetMap.size === 0) return 0;

  const raw = fs.readFileSync(absPath, 'utf8');
  const eol = raw.includes('\r\n') ? '\r\n' : '\n';
  const lines = raw.split(/\r?\n/);

  let seen = 0;
  let inFence = false;
  let applied = 0;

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
        if (targetMap.has(seen)) {
          const checked = targetMap.get(seen);
          lines[i] = line.replace(
            /\|\s*`\[([ xX])\]`\s*\|\s*$/,
            `| \`[${checked ? 'x' : ' '}]\` |`
          );
          applied += 1;
        }
        seen += 1;
      }
    } else {
      const m = line.match(/^(\s*[-*]\s+\[)([ xX])(\]\s+.*)$/);
      if (m) {
        if (targetMap.has(seen)) {
          const checked = targetMap.get(seen);
          lines[i] = `${m[1]}${checked ? 'x' : ' '}${m[3]}`;
          applied += 1;
        }
        seen += 1;
      }
    }
  }

  if (applied > 0) {
    fs.writeFileSync(absPath, lines.join(eol), 'utf8');
  }
  return applied;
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

function serveStaticFile(req, res, absPath, t0) {
  const ext = path.extname(absPath).toLowerCase();
  const contentType = MIME_TYPES[ext] || 'application/octet-stream';
  const cacheControl = absPath.includes('node_modules') ? 'public, max-age=86400, immutable' : 'no-cache';
  const wire = engine.getStaticAssetWire(absPath, contentType, cacheControl);
  if (!wire) {
    res.writeHead(404);
    res.end('Not found');
    return;
  }
  sendWire(req, res, 200, wire, t0);
}

const server = http.createServer({ noDelay: true, keepAlive: true }, async (req, res) => {
  const t0 = performance.now();
  try {
    const rawUrl = req.url || '/';
    const qMark = rawUrl.indexOf('?');
    const rawPath = qMark === -1 ? rawUrl : rawUrl.slice(0, qMark);
    const pathname = rawPath.includes('%') ? decodeURIComponent(rawPath) : rawPath;
    const method = req.method;

    if (method === 'GET') {
      if (pathname === '/api/bootstrap') {
        return sendWire(req, res, 200, engine.getBootstrapWire(), t0);
      }

      if (pathname === '/api/workspace') {
        const forceRefresh = qMark !== -1 && rawUrl.slice(qMark + 1).includes('refresh=1');
        return sendWire(req, res, 200, engine.getWorkspaceWire({ forceRefresh }), t0);
      }

      if (pathname === '/api/glossary') {
        return sendWire(req, res, 200, engine.getGlossaryWire(), t0);
      }

      if (pathname === '/api/repos') {
        return sendWire(req, res, 200, engine.getReposWire(), t0);
      }

      if (pathname === '/api/fsrs/cards') {
        return sendWire(req, res, 200, engine.getFsrsWire(), t0);
      }

      if (pathname === '/api/sync/export') {
        return sendWire(req, res, 200, engine.getExportWire(), t0);
      }

      if (pathname === '/api/search') {
        const params = new URLSearchParams(qMark === -1 ? '' : rawUrl.slice(qMark + 1));
        const q = params.get('q') || '';
        return sendWire(req, res, 200, engine.searchWire(q), t0);
      }

      if (pathname === '/api/file') {
        const params = new URLSearchParams(qMark === -1 ? '' : rawUrl.slice(qMark + 1));
        const wire = engine.getFileWire(params.get('path'));
        if (!wire) {
          return sendError(res, 404, '文件不存在或路径不受允许', t0);
        }
        return sendWire(req, res, 200, wire, t0);
      }

      if (pathname.startsWith('/vendor/')) {
        const sub = pathname.slice('/vendor/'.length);
        if (sub.includes('..')) {
          res.writeHead(403);
          return res.end('Forbidden');
        }
        for (const [prefix, baseDir] of VENDOR_MAPPINGS) {
          if (sub.startsWith(prefix)) {
            const candidate = path.resolve(baseDir, sub.slice(prefix.length));
            if (candidate.startsWith(baseDir)) return serveStaticFile(req, res, candidate, t0);
          }
        }
        res.writeHead(404);
        return res.end('Vendor asset not found');
      }

      if (pathname === '/' || pathname === '/index.html') {
        return serveStaticFile(req, res, path.join(PUBLIC_DIR, 'index.html'), t0);
      }
      const pubCandidate = path.resolve(PUBLIC_DIR, pathname.replace(/^\/+/, ''));
      if (pubCandidate.startsWith(PUBLIC_DIR)) {
        const ext = path.extname(pubCandidate).toLowerCase();
        const wire = engine.getStaticAssetWire(
          pubCandidate,
          MIME_TYPES[ext] || 'application/octet-stream',
          'no-cache'
        );
        if (wire) return sendWire(req, res, 200, wire, t0);
      }
      return serveStaticFile(req, res, path.join(PUBLIC_DIR, 'index.html'), t0);
    }

    if (pathname === '/api/fsrs/state' && method === 'POST') {
      const body = await readBody(req);
      const studioState = readStudioState(WORKSPACE_ROOT);
      if (body.fsrs && typeof body.fsrs === 'object') {
        studioState.fsrs = {
          cards: body.fsrs.cards && typeof body.fsrs.cards === 'object' ? body.fsrs.cards : {},
          reviewedToday: Number(body.fsrs.reviewedToday || 0),
          lastDay: String(body.fsrs.lastDay || ''),
        };
        writeStudioState(WORKSPACE_ROOT, studioState);
        engine.notifyStudioStateMutated(studioState);
      }
      return sendJson(res, 200, { ok: true, fsrs: studioState.fsrs }, t0);
    }

    if (pathname === '/api/drills/stats' && method === 'POST') {
      const body = await readBody(req);
      const studioState = readStudioState(WORKSPACE_ROOT);
      if (body.stats && typeof body.stats === 'object') {
        studioState.drillStats = {
          total: Number(body.stats.total || 0),
          correct: Number(body.stats.correct || 0),
          streak: Number(body.stats.streak || 0),
          bestStreak: Number(body.stats.bestStreak || 0),
          byCategory: body.stats.byCategory && typeof body.stats.byCategory === 'object' ? body.stats.byCategory : {},
        };
        writeStudioState(WORKSPACE_ROOT, studioState);
        engine.notifyStudioStateMutated(studioState);
      }
      return sendJson(res, 200, { ok: true, drillStats: studioState.drillStats }, t0);
    }

    if (pathname === '/api/examiner/grade' && method === 'POST') {
      const body = await readBody(req);
      const endpoint = String(body.endpoint || '').trim();
      const apiKey = String(body.apiKey || '').trim();
      const model = String(body.model || 'gpt-4o-mini').trim();
      const question = String(body.question || '');
      const reference = String(body.reference || '');
      const userAnswer = String(body.userAnswer || '');
      if (!endpoint || !/^https?:\/\//i.test(endpoint)) {
        return sendError(res, 400, '请先配置合法的 OpenAI 兼容 API Endpoint（如 Ollama http://127.0.0.1:11434/v1/chat/completions）', t0);
      }
      const chatUrl = endpoint.endsWith('/chat/completions')
        ? endpoint
        : `${endpoint.replace(/\/+$/, '')}/chat/completions`;
      const headers = { 'Content-Type': 'application/json' };
      if (apiKey) headers.Authorization = `Bearer ${apiKey}`;
      const sysPrompt =
        '你是严格的 AI Infra & Agent Infra 费曼考官。对照参考要点批改学习者的闭卷作答，只输出合法 JSON：{"score":0-100整数,"passed":bool(>=70),"summary":"简明点评","missedConcepts":["遗漏要点"],"followUps":["2个深挖追问"]}。不要输出 JSON 以外的字符。';
      const userPrompt = `【问题】\n${question}\n\n【参考要点】\n${reference}\n\n【学习者闭卷回答】\n${userAnswer}`;
      const upstream = await fetch(chatUrl, {
        method: 'POST',
        headers,
        body: JSON.stringify({
          model,
          temperature: 0.2,
          messages: [
            { role: 'system', content: sysPrompt },
            { role: 'user', content: userPrompt },
          ],
        }),
      });
      if (!upstream.ok) {
        const errTxt = await upstream.text().catch(() => '');
        return sendError(res, 502, `上游模型返回 ${upstream.status}: ${errTxt.slice(0, 200)}`, t0);
      }
      const data = await upstream.json();
      const content = data?.choices?.[0]?.message?.content || '';
      const jsonMatch = content.match(/\{[\s\S]*\}/);
      if (!jsonMatch) {
        return sendJson(res, 200, { score: 70, passed: true, summary: content.slice(0, 400), missedConcepts: [], followUps: [] }, t0);
      }
      const graded = JSON.parse(jsonMatch[0]);
      return sendJson(res, 200, {
        score: Math.max(0, Math.min(100, Number(graded.score || 0))),
        passed: Boolean(graded.passed ?? Number(graded.score || 0) >= 70),
        summary: String(graded.summary || ''),
        missedConcepts: Array.isArray(graded.missedConcepts) ? graded.missedConcepts : [],
        followUps: Array.isArray(graded.followUps) ? graded.followUps : [],
      }, t0);
    }

    if (pathname === '/api/lab/run' && method === 'POST') {
      const body = await readBody(req);
      const nodeId = String(body.nodeId || '').trim();
      const mode = ['exercise', 'solution', 'bugs'].includes(body.mode) ? body.mode : 'exercise';
      if (!/^[a-z0-9][a-z0-9-_]*$/.test(nodeId)) {
        return sendError(res, 400, '非法节点 ID', t0);
      }
      const scriptPath = path.join(WORKSPACE_ROOT, 'scripts', 'run-labs.py');
      const pyBin = process.platform === 'win32' ? 'python' : 'python3';
      const args = [scriptPath, '--node', nodeId, '--mode', mode, '--json'];
      if (mode !== 'exercise') args.push('--no-record');

      const runResult = await new Promise((resolve) => {
        execFile(
          pyBin,
          args,
          { cwd: WORKSPACE_ROOT, timeout: 65000, maxBuffer: 4 * 1024 * 1024, env: { ...process.env, PYTHONUTF8: '1' } },
          (err, stdout, stderr) => {
            try {
              const parsed = JSON.parse(stdout || '{}');
              resolve({ parsed, stderr: stderr || '' });
            } catch {
              resolve({
                parsed: {
                  ok: false,
                  mode,
                  error: err?.message || 'Lab execution failed',
                  results: [{ status: { passed: 0, total: 1, failed: 1, mode }, output: `${stdout || ''}\n${stderr || ''}`.trim() }],
                },
                stderr: stderr || '',
              });
            }
          }
        );
      });

      if (mode === 'exercise') {
        engine.notifyNodeLabRun(nodeId);
      }
      const single = runResult.parsed?.results?.[0] || null;
      return sendJson(res, 200, {
        ok: Boolean(runResult.parsed?.ok),
        mode,
        hardware: runResult.parsed?.hardware || 'cpu',
        status: single?.status || null,
        output: single?.output || runResult.parsed?.error || runResult.stderr || '',
        workspace: engine.getWorkspaceSnapshot(),
      }, t0);
    }

    if (pathname === '/api/lab/reset' && method === 'POST') {
      const body = await readBody(req);
      const stageId = String(body.stageId || '').trim();
      const nodeId = String(body.nodeId || '').trim();
      if (!STAGE_IDS.has(stageId) || !/^[a-z0-9][a-z0-9-_]*$/.test(nodeId)) {
        return sendError(res, 400, '非法阶段或节点参数', t0);
      }
      const exTarget = resolveWorkspacePath(WORKSPACE_ROOT, `${stageId}/${nodeId}/labs/exercise.py`, 'write');
      const tplTarget = resolveWorkspacePath(WORKSPACE_ROOT, `${stageId}/${nodeId}/labs/.exercise.template.py`, 'read');
      if (!exTarget || !tplTarget || !fs.existsSync(tplTarget.abs)) {
        return sendError(res, 404, '未找到初始练习模板备份（可能尚未修改过 exercise.py）', t0);
      }
      fs.copyFileSync(tplTarget.abs, exTarget.abs);
      const statusFile = path.join(path.dirname(exTarget.abs), '.lab-status.json');
      if (fs.existsSync(statusFile)) fs.unlinkSync(statusFile);
      engine.notifyPathsMutated([exTarget.normalized, `${stageId}/${nodeId}/labs/.lab-status.json`]);
      return sendJson(res, 200, {
        ok: true,
        file: engine.getFilePayload(exTarget.normalized),
        workspace: engine.getWorkspaceSnapshot(),
      }, t0);
    }

    if (pathname === '/api/placement/apply' && method === 'POST') {
      const body = await readBody(req);
      const skipStages = Array.isArray(body.skipStages) ? body.skipStages.filter((s) => STAGE_IDS.has(s)) : [];
      const resetStages = Array.isArray(body.resetStages) ? body.resetStages.filter((s) => STAGE_IDS.has(s)) : [];
      let updated = 0;
      const progressUpdates = [];
      const mutatedPaths = [];

      const applyStageStatus = (stageId, nextStatus) => {
        const stageDir = path.join(WORKSPACE_ROOT, stageId);
        if (!fs.existsSync(stageDir)) return;
        for (const entry of fs.readdirSync(stageDir, { withFileTypes: true })) {
          if (!entry.isDirectory() || entry.name.startsWith('.')) continue;
          const idxPath = path.join(stageDir, entry.name, 'index.md');
          if (!fs.existsSync(idxPath)) continue;
          const raw = fs.readFileSync(idxPath, 'utf8');
          const next = updateFrontmatterStatus(raw, nextStatus);
          if (next !== raw) {
            fs.writeFileSync(idxPath, next, 'utf8');
            progressUpdates.push([entry.name, nextStatus]);
            mutatedPaths.push(`${stageId}/${entry.name}/index.md`);
            updated += 1;
          }
        }
      };

      for (const s of skipStages) applyStageStatus(s, 'mastered');
      for (const s of resetStages) applyStageStatus(s, 'todo');

      syncProgressMdStatusBatch(progressUpdates);
      if (mutatedPaths.length > 0) engine.notifyPathsMutated(mutatedPaths);

      return sendJson(res, 200, {
        ok: true,
        updated,
        workspace: engine.getWorkspaceSnapshot(),
      }, t0);
    }

    if (pathname === '/api/render' && method === 'POST') {
      const body = await readBody(req);
      const raw = String(body.content || '');
      const filePath = String(body.path || '');
      const wire = engine.renderMarkdownWire(filePath, raw);
      return sendWire(req, res, 200, wire, t0);
    }

    if (pathname === '/api/file' && method === 'PUT') {
      const body = await readBody(req);
      const target = resolveWorkspacePath(WORKSPACE_ROOT, body.path, 'write');
      if (!target) return sendError(res, 403, '禁止写入该路径', t0);
      if (typeof body.content !== 'string') return sendError(res, 400, '缺少 content', t0);
      fs.mkdirSync(path.dirname(target.abs), { recursive: true });
      if (target.normalized.endsWith('/labs/exercise.py') && fs.existsSync(target.abs)) {
        const tplPath = path.join(path.dirname(target.abs), '.exercise.template.py');
        if (!fs.existsSync(tplPath)) {
          fs.copyFileSync(target.abs, tplPath);
        }
      }
      fs.writeFileSync(target.abs, body.content, 'utf8');

      const parts = target.normalized.split('/');
      if (STAGE_IDS.has(parts[0]) && parts.length === 3 && parts[2] === 'index.md') {
        try {
          const parsed = parseFrontmatterFast(body.content);
          if (parsed.data?.id && VALID_STATUSES.has(parsed.data?.status)) {
            syncProgressMdStatus(String(parsed.data.id), parsed.data.status);
          }
        } catch {
          // ignore malformed yaml while typing
        }
      }
      engine.notifyFileMutated(target.normalized);
      return sendJson(res, 200, {
        ok: true,
        file: engine.getFilePayload(target.normalized),
        workspace: engine.getWorkspaceSnapshot(),
      }, t0);
    }

    if (pathname === '/api/file' && method === 'DELETE') {
      const params = new URLSearchParams(qMark === -1 ? '' : rawUrl.slice(qMark + 1));
      const rel = params.get('path');
      if (!canDeletePath(rel)) return sendError(res, 403, '仅允许删除节点笔记、论文精读或草稿箱文件', t0);
      const target = resolveWorkspacePath(WORKSPACE_ROOT, rel, 'write');
      if (!target || !fs.existsSync(target.abs)) return sendError(res, 404, '文件不存在', t0);
      fs.unlinkSync(target.abs);
      engine.notifyFileMutated(target.normalized);
      return sendJson(res, 200, { ok: true, workspace: engine.getWorkspaceSnapshot() }, t0);
    }

    if (pathname === '/api/file/checkbox' && method === 'POST') {
      const body = await readBody(req);
      const target = resolveWorkspacePath(WORKSPACE_ROOT, body.path, 'write');
      if (!target || !fs.existsSync(target.abs)) return sendError(res, 404, '文件不存在', t0);
      toggleCheckboxInFile(target.abs, {
        index: Number(body.index),
        checked: Boolean(body.checked),
        kind: body.kind === 'paper' ? 'paper' : 'task',
      });
      engine.notifyFileMutated(target.normalized);
      return sendJson(res, 200, {
        ok: true,
        file: engine.getFilePayload(target.normalized),
        workspace: engine.getWorkspaceSnapshot(),
      }, t0);
    }

    const statusMatch = pathname.match(/^\/api\/node\/([^/]+)\/([^/]+)\/status$/);
    if (statusMatch && method === 'POST') {
      const [, stageId, nodeId] = statusMatch;
      if (!STAGE_IDS.has(stageId)) return sendError(res, 400, '非法阶段 ID', t0);
      const body = await readBody(req);
      if (!VALID_STATUSES.has(body.status)) {
        return sendError(res, 400, 'status 仅允许 todo | learning | mastered', t0);
      }
      const rel = `${stageId}/${nodeId}/index.md`;
      const target = resolveWorkspacePath(WORKSPACE_ROOT, rel, 'write');
      if (!target || !fs.existsSync(target.abs)) return sendError(res, 404, '节点文件不存在', t0);

      const raw = fs.readFileSync(target.abs, 'utf8');
      const next = updateFrontmatterStatus(raw, body.status);
      fs.writeFileSync(target.abs, next, 'utf8');
      syncProgressMdStatus(nodeId, body.status);
      engine.notifyFileMutated(target.normalized);
      return sendJson(res, 200, {
        ok: true,
        status: body.status,
        file: engine.getFilePayload(target.normalized),
        workspace: engine.getWorkspaceSnapshot(),
      }, t0);
    }

    const quizMatch = pathname.match(/^\/api\/node\/([^/]+)\/([^/]+)\/quiz$/);
    if (quizMatch && method === 'POST') {
      const [, stageId, nodeId] = quizMatch;
      if (!STAGE_IDS.has(stageId)) return sendError(res, 400, '非法阶段 ID', t0);
      const body = await readBody(req);
      const qIdx = Number(body.quizIndex);
      if (!Number.isInteger(qIdx) || qIdx < 0) return sendError(res, 400, '非法自检题编号', t0);
      const studioState = readStudioState(WORKSPACE_ROOT);
      const key = `${stageId}/${nodeId}`;
      const set = new Set(Array.isArray(studioState.quizPassed[key]) ? studioState.quizPassed[key].map(Number) : []);
      if (body.passed) set.add(qIdx);
      else set.delete(qIdx);
      studioState.quizPassed[key] = [...set].sort((a, b) => a - b);
      writeStudioState(WORKSPACE_ROOT, studioState);
      engine.notifyStudioStateMutated(studioState);
      return sendJson(res, 200, { ok: true, workspace: engine.getWorkspaceSnapshot() }, t0);
    }

    const labVerifyMatch = pathname.match(/^\/api\/node\/([^/]+)\/([^/]+)\/lab-verify$/);
    if (labVerifyMatch && method === 'POST') {
      const [, stageId, nodeId] = labVerifyMatch;
      if (!STAGE_IDS.has(stageId)) return sendError(res, 400, '非法阶段 ID', t0);
      const body = await readBody(req);
      const studioState = readStudioState(WORKSPACE_ROOT);
      const key = `${stageId}/${nodeId}`;
      if (body.verified) studioState.labVerified[key] = true;
      else delete studioState.labVerified[key];
      writeStudioState(WORKSPACE_ROOT, studioState);
      engine.notifyStudioStateMutated(studioState);
      return sendJson(res, 200, { ok: true, workspace: engine.getWorkspaceSnapshot() }, t0);
    }

    if (pathname === '/api/sync/import' && method === 'POST') {
      const body = await readBody(req);
      let appliedStatuses = 0;
      let appliedCheckboxes = 0;
      const progressUpdates = [];
      const mutatedPaths = new Set();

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
            progressUpdates.push([nodeId, nextStatus]);
            mutatedPaths.add(target.normalized);
            appliedStatuses += 1;
          }
        }
      }
      syncProgressMdStatusBatch(progressUpdates);

      if (body.checkboxes && typeof body.checkboxes === 'object') {
        for (const [relPath, boxMap] of Object.entries(body.checkboxes)) {
          if (!boxMap || typeof boxMap !== 'object') continue;
          const target = resolveWorkspacePath(WORKSPACE_ROOT, relPath, 'write');
          if (!target || !fs.existsSync(target.abs)) continue;
          const kind = relPath === 'papers/README.md' ? 'paper' : 'task';
          const entries = [];
          for (const [idxStr, val] of Object.entries(boxMap)) {
            const idx = Number(idxStr);
            if (!Number.isInteger(idx) || idx < 0) continue;
            entries.push([idx, Boolean(val)]);
          }
          const applied = toggleCheckboxesBatchInFile(target.abs, entries, kind);
          if (applied > 0) {
            appliedCheckboxes += applied;
            mutatedPaths.add(target.normalized);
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
      if (body.fsrs && typeof body.fsrs === 'object') {
        studioState.fsrs = {
          cards: { ...(studioState.fsrs?.cards || {}), ...(body.fsrs.cards || {}) },
          reviewedToday: Number(body.fsrs.reviewedToday ?? studioState.fsrs?.reviewedToday ?? 0),
          lastDay: String(body.fsrs.lastDay || studioState.fsrs?.lastDay || ''),
        };
      }
      if (body.drillStats && typeof body.drillStats === 'object') {
        studioState.drillStats = {
          total: Number(body.drillStats.total || 0),
          correct: Number(body.drillStats.correct || 0),
          streak: Number(body.drillStats.streak || 0),
          bestStreak: Number(body.drillStats.bestStreak || 0),
        };
      }
      writeStudioState(WORKSPACE_ROOT, studioState);
      if (mutatedPaths.size > 0) engine.notifyPathsMutated([...mutatedPaths]);
      engine.notifyStudioStateMutated(studioState);

      return sendJson(res, 200, {
        ok: true,
        appliedStatuses,
        appliedCheckboxes,
        workspace: engine.getWorkspaceSnapshot(),
      }, t0);
    }

    if (pathname === '/api/notes/create' && method === 'POST') {
      const body = await readBody(req);
      const { scope, stageId, nodeId, filename, title, template } = body;
      const safeName = `${sanitizeFilename(filename || title)}.md`;
      let relPath = null;
      if (scope === 'node') {
        if (!STAGE_IDS.has(stageId) || !nodeId) return sendError(res, 400, '缺少阶段或节点参数', t0);
        relPath = `${stageId}/${nodeId}/notes/${safeName}`;
      } else if (scope === 'paper') {
        relPath = `papers/${safeName}`;
      } else if (scope === 'inbox') {
        const prefix = new Date().toISOString().slice(0, 10);
        const finalName = safeName.startsWith(prefix) ? safeName : `${prefix}-${safeName}`;
        relPath = `inbox/${finalName}`;
      } else {
        return sendError(res, 400, '未知创建目录类型', t0);
      }

      const target = resolveWorkspacePath(WORKSPACE_ROOT, relPath, 'write');
      if (!target) return sendError(res, 403, '路径不受允许', t0);
      if (fs.existsSync(target.abs)) return sendError(res, 409, `文件已存在: ${relPath}`, t0);

      const content = renderTemplate(template || 'blank', {
        title: title || safeName.replace(/\.md$/, ''),
        stageId,
        nodeId,
      });
      fs.mkdirSync(path.dirname(target.abs), { recursive: true });
      fs.writeFileSync(target.abs, content, 'utf8');
      engine.notifyFileMutated(target.normalized);
      return sendJson(res, 201, {
        ok: true,
        path: target.normalized,
        file: engine.getFilePayload(target.normalized),
        workspace: engine.getWorkspaceSnapshot(),
      }, t0);
    }

    if (pathname === '/api/progress/log' && method === 'POST') {
      const body = await readBody(req);
      const title = String(body.title || '').trim();
      const notes = String(body.body || '').trim();
      if (!title || !notes) return sendError(res, 400, '标题和内容不能为空', t0);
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
      engine.notifyFileMutated('PROGRESS.md');
      return sendJson(res, 200, {
        ok: true,
        file: engine.getFilePayload('PROGRESS.md'),
      }, t0);
    }

    return sendError(res, 404, 'Not Found', t0);
  } catch (err) {
    console.error('[Studio Error]', err);
    sendError(res, 500, err.message || 'Internal Server Error', t0);
  }
});

server.keepAliveTimeout = 65000;
server.headersTimeout = 66000;

server.listen(PORT, HOST, () => {
  console.log(`\n  AI Infra x Agent Infra Study Studio 已启动`);
  console.log(`  本地访问地址: http://${HOST}:${PORT}`);
  console.log(`  绑定工作区:   ${WORKSPACE_ROOT}\n`);
  // Non-blocking warmup so the very first request hits hot RAM caches
  setImmediate(() => {
    try {
      engine.warmup();
    } catch (err) {
      console.warn('[Studio Warmup Warning]', err.message);
    }
  });
});

for (const sig of ['SIGINT', 'SIGTERM']) {
  process.on(sig, () => {
    engine.close();
    server.close(() => process.exit(0));
  });
}
