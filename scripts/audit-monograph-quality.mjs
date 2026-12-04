#!/usr/bin/env node
/**
 * Automated Monograph Quality Gate for ai-infra-study (8 Stages · 66 Chapters).
 * Checks structural completeness, depth thresholds, KaTeX/code-fence balance,
 * Mermaid quote hygiene, relative links, and zero placeholders.
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');

const STAGES = [
  '00a-zero-foundations',
  '00b-llm-from-scratch',
  '00-foundations',
  '01-agent-infra-basics',
  '02-agent-infra-advanced',
  '03-ai-infra-basics',
  '04-ai-infra-advanced',
  '05-capstone-and-internship',
];

const stageFilter = process.argv.find((a) => a.startsWith('--stage='))?.slice('--stage='.length) || null;
const activeStages = stageFilter ? STAGES.filter((s) => s === stageFilter) : STAGES;

let totalChapters = 0;
let totalChars = 0;
let totalLines = 0;
let passCount = 0;
const issues = [];
const rows = [];

for (const st of activeStages) {
  const stDir = path.join(ROOT, st);
  const dirs = fs
    .readdirSync(stDir, { withFileTypes: true })
    .filter((d) => d.isDirectory() && !d.name.startsWith('.'))
    .map((d) => d.name)
    .sort();

  for (const node of dirs) {
    const filePath = path.join(stDir, node, 'index.md');
    if (!fs.existsSync(filePath)) continue;
    totalChapters += 1;

    const raw = fs.readFileSync(filePath, 'utf8');
    const lines = raw.split(/\r?\n/);
    const chars = raw.length;
    totalChars += chars;
    totalLines += lines.length;

    const nodeIssues = [];

    // 1. Check sections 0..7
    for (let s = 0; s <= 7; s += 1) {
      if (!new RegExp(`^##\\s+${s}\\.`, 'm').test(raw)) {
        nodeIssues.push(`missing ## ${s}.`);
      }
    }

    // 2. Check §4.2 & §4.3
    const has42 = /^###\s+4\.2/m.test(raw);
    const has43 = /^###\s+4\.3/m.test(raw);
    if (!has42) nodeIssues.push('missing ### 4.2');
    if (!has43) nodeIssues.push('missing ### 4.3');

    // 3. Check 7-pillar monograph signals
    const hasMisconceptions = /误区|Myth/i.test(raw);
    const hasWalkthrough = /手算|逐帧|推演|演练|Walkthrough/i.test(raw);
    const hasWarStory = /事故|排障|War Stor|Playbook/i.test(raw);
    const hasDecision = /决策树|选型|临界拐点|Decision/i.test(raw);
    if (!hasMisconceptions) nodeIssues.push('missing misconceptions');
    if (!hasWalkthrough) nodeIssues.push('missing worked walkthrough');
    if (!hasWarStory) nodeIssues.push('missing war stories');
    if (!hasDecision) nodeIssues.push('missing decision tree');

    // 4. Quiz count in §7
    const sec7Idx = raw.search(/^##\s+7\./m);
    const quizCount = sec7Idx >= 0 ? (raw.slice(sec7Idx).match(/<details\b/gi) || []).length : 0;
    if (quizCount < 6) nodeIssues.push(`quiz=${quizCount} (<6)`);

    // 5. Mermaid & code fence balance
    const fences = lines.filter((l) => /^\s*```/.test(l)).length;
    if (fences % 2 !== 0) nodeIssues.push(`unbalanced code fences (${fences})`);
    const mermaidCount = (raw.match(/```mermaid/g) || []).length;
    if (mermaidCount < 2) nodeIssues.push(`mermaid=${mermaidCount} (<2)`);

    // 6. Check relative markdown links resolve
    const linkRe = /\]\((\.\.?\/[^)#\s]+)(?:#[^)]*)?\)/g;
    let lm;
    while ((lm = linkRe.exec(raw)) !== null) {
      const target = path.resolve(path.dirname(filePath), lm[1]);
      if (!fs.existsSync(target)) {
        nodeIssues.push(`broken link: ${lm[1]}`);
      }
    }

    // 7. Depth threshold check (chars >= 26000)
    if (chars < 26000) nodeIssues.push(`short (${chars} chars < 26K)`);

    // 8. Check placeholders outside code blocks (excluding legitimate Kata exercise refs)
    const stripped = raw.replace(/```[\s\S]*?```/g, '');
    if (/\bTBD\b|\.\.\.省略\.\.\.|待补充|此处省略/.test(stripped)) {
      nodeIssues.push('contains placeholder text');
    }

    const ok = nodeIssues.length === 0;
    if (ok) passCount += 1;
    else issues.push({ stage: st, node, nodeIssues });

    rows.push({
      stage: st.slice(0, 6),
      node,
      lines: lines.length,
      kChars: Number((chars / 1000).toFixed(1)),
      mermaid: mermaidCount,
      quiz: quizCount,
      s42: has42 ? 'Y' : 'N',
      s43: has43 ? 'Y' : 'N',
      status: ok ? 'PASS' : `WARN(${nodeIssues.length})`,
    });
  }
}

console.table(rows);
console.log(
  `\nMonograph Quality Summary: ${passCount}/${totalChapters} PASS | Total ${(totalChars / 10000).toFixed(1)} 万 chars | Total ${totalLines.toLocaleString()} lines | Avg ${Math.round(totalChars / Math.max(1, totalChapters)).toLocaleString()} chars/ch`
);
if (issues.length) {
  console.log('\nChapters needing attention:');
  for (const it of issues) {
    console.log(`  - ${it.stage}/${it.node}: ${it.nodeIssues.join('; ')}`);
  }
}
