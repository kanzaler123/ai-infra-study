import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { execFile } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import matter from 'gray-matter';
import {
  STAGE_IDS,
  VALID_STATUSES,
  buildFilePayload,
  buildFsrsCardSeed,
  buildSearchCorpus,
  buildWorkspaceSnapshot,
  canDeletePath,
  exportProgressSnapshot,
  readGlossary,
  readRepoAbsorptions,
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

    if (pathname === '/api/glossary' && req.method === 'GET') {
      return sendJson(res, 200, readGlossary(WORKSPACE_ROOT));
    }

    if (pathname === '/api/repos' && req.method === 'GET') {
      return sendJson(res, 200, readRepoAbsorptions(WORKSPACE_ROOT));
    }

    if (pathname === '/api/fsrs/cards' && req.method === 'GET') {
      const snapshot = buildWorkspaceSnapshot(WORKSPACE_ROOT);
      return sendJson(res, 200, {
        cards: buildFsrsCardSeed(WORKSPACE_ROOT, snapshot),
        fsrs: snapshot.fsrs,
      });
    }

    if (pathname === '/api/fsrs/state' && req.method === 'POST') {
      const body = await readBody(req);
      const studioState = readStudioState(WORKSPACE_ROOT);
      if (body.fsrs && typeof body.fsrs === 'object') {
        studioState.fsrs = {
          cards: body.fsrs.cards && typeof body.fsrs.cards === 'object' ? body.fsrs.cards : {},
          reviewedToday: Number(body.fsrs.reviewedToday || 0),
          lastDay: String(body.fsrs.lastDay || ''),
        };
        writeStudioState(WORKSPACE_ROOT, studioState);
      }
      return sendJson(res, 200, { ok: true, fsrs: studioState.fsrs });
    }

    if (pathname === '/api/drills/stats' && req.method === 'POST') {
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
      }
      return sendJson(res, 200, { ok: true, drillStats: studioState.drillStats });
    }

    if (pathname === '/api/examiner/grade' && req.method === 'POST') {
      const body = await readBody(req);
      const endpoint = String(body.endpoint || '').trim();
      const apiKey = String(body.apiKey || '').trim();
      const model = String(body.model || 'gpt-4o-mini').trim();
      const question = String(body.question || '');
      const reference = String(body.reference || '');
      const userAnswer = String(body.userAnswer || '');
      if (!endpoint || !/^https?:\/\//i.test(endpoint)) {
        return sendError(res, 400, '请先配置合法的 OpenAI 兼容 API Endpoint（如 Ollama http://127.0.0.1:11434/v1/chat/completions）');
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
        return sendError(res, 502, `上游模型返回 ${upstream.status}: ${errTxt.slice(0, 200)}`);
      }
      const data = await upstream.json();
      const content = data?.choices?.[0]?.message?.content || '';
      const jsonMatch = content.match(/\{[\s\S]*\}/);
      if (!jsonMatch) {
        return sendJson(res, 200, { score: 70, passed: true, summary: content.slice(0, 400), missedConcepts: [], followUps: [] });
      }
      const graded = JSON.parse(jsonMatch[0]);
      return sendJson(res, 200, {
        score: Math.max(0, Math.min(100, Number(graded.score || 0))),
        passed: Boolean(graded.passed ?? Number(graded.score || 0) >= 70),
        summary: String(graded.summary || ''),
        missedConcepts: Array.isArray(graded.missedConcepts) ? graded.missedConcepts : [],
        followUps: Array.isArray(graded.followUps) ? graded.followUps : [],
      });
    }

    if (pathname === '/api/lab/run' && req.method === 'POST') {
      const body = await readBody(req);
      const nodeId = String(body.nodeId || '').trim();
      const mode = ['exercise', 'solution', 'bugs'].includes(body.mode) ? body.mode : 'exercise';
      if (!/^[a-z0-9][a-z0-9-_]*$/.test(nodeId)) {
        return sendError(res, 400, '非法节点 ID');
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

      const single = runResult.parsed?.results?.[0] || null;
      return sendJson(res, 200, {
        ok: Boolean(runResult.parsed?.ok),
        mode,
        hardware: runResult.parsed?.hardware || 'cpu',
        status: single?.status || null,
        output: single?.output || runResult.parsed?.error || runResult.stderr || '',
        workspace: buildWorkspaceSnapshot(WORKSPACE_ROOT),
      });
    }

    if (pathname === '/api/lab/reset' && req.method === 'POST') {
      const body = await readBody(req);
      const stageId = String(body.stageId || '').trim();
      const nodeId = String(body.nodeId || '').trim();
      if (!STAGE_IDS.has(stageId) || !/^[a-z0-9][a-z0-9-_]*$/.test(nodeId)) {
        return sendError(res, 400, '非法阶段或节点参数');
      }
      const exTarget = resolveWorkspacePath(WORKSPACE_ROOT, `${stageId}/${nodeId}/labs/exercise.py`, 'write');
      const tplTarget = resolveWorkspacePath(WORKSPACE_ROOT, `${stageId}/${nodeId}/labs/.exercise.template.py`, 'read');
      if (!exTarget || !tplTarget || !fs.existsSync(tplTarget.abs)) {
        return sendError(res, 404, '未找到初始练习模板备份（可能尚未修改过 exercise.py）');
      }
      fs.copyFileSync(tplTarget.abs, exTarget.abs);
      const statusFile = path.join(path.dirname(exTarget.abs), '.lab-status.json');
      if (fs.existsSync(statusFile)) fs.unlinkSync(statusFile);
      return sendJson(res, 200, {
        ok: true,
        file: buildFilePayload(WORKSPACE_ROOT, exTarget.normalized, exTarget.abs),
        workspace: buildWorkspaceSnapshot(WORKSPACE_ROOT),
      });
    }

    if (pathname === '/api/placement/apply' && req.method === 'POST') {
      const body = await readBody(req);
      const skipStages = Array.isArray(body.skipStages) ? body.skipStages.filter((s) => STAGE_IDS.has(s)) : [];
      const resetStages = Array.isArray(body.resetStages) ? body.resetStages.filter((s) => STAGE_IDS.has(s)) : [];
      let updated = 0;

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
            syncProgressMdStatus(entry.name, nextStatus);
            updated += 1;
          }
        }
      };

      for (const s of skipStages) applyStageStatus(s, 'mastered');
      for (const s of resetStages) applyStageStatus(s, 'todo');

      return sendJson(res, 200, {
        ok: true,
        updated,
        workspace: buildWorkspaceSnapshot(WORKSPACE_ROOT),
      });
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
      // Auto-snapshot original untouched exercise.py before first edit so Reset works losslessly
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
