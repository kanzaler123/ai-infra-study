import fs from 'node:fs/promises';
import { parentPort, workerData } from 'node:worker_threads';
import { buildFilePayload } from './workspace.mjs';

const { workspaceRoot, tasks, staticMode = true } = workerData;

async function run() {
  const pendingWrites = [];
  let count = 0;

  for (const task of tasks) {
    const rawContent = await fs.readFile(task.abs, 'utf8');
    const payload = buildFilePayload(workspaceRoot, task.normalized, task.abs, {
      staticMode,
      rawContent,
      mtimeIso: task.mtimeIso,
    });
    const jsonStr = JSON.stringify(payload);
    pendingWrites.push(fs.writeFile(task.outPath, jsonStr, 'utf8'));
    count += 1;
    if (pendingWrites.length >= 16) {
      await Promise.all(pendingWrites);
      pendingWrites.length = 0;
    }
  }
  if (pendingWrites.length > 0) {
    await Promise.all(pendingWrites);
  }
  parentPort.postMessage({ ok: true, count });
}

run().catch((err) => {
  parentPort.postMessage({ ok: false, error: err?.stack || err?.message || String(err) });
});
