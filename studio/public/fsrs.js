/* Zero-dependency FSRS-4.5 Spaced Repetition Engine, Review Dashboard & Anki Exporter
 * for AI x Agent Infra Study Studio 3.0
 */

const DAY_MS = 86_400_000;
const RELEARN_DAYS = 10 / 1440; // 10 minutes expressed in days
const DEFAULT_RETENTION = 0.9;
const MAX_INTERVAL_DAYS = 36500;

// Standard FSRS-4.5 default parameter vector (w0..w18)
const W = Object.freeze([
  0.4872, 1.4003, 3.7145, 13.8206, // w0..w3: initial stability S0(1..4)
  5.1618, 1.2298, 0.8975, 0.031,   // w4..w7: initial difficulty, slope, delta, mean reversion
  1.6474, 0.1367, 1.0461,          // w8..w10: recall stability growth
  2.1072, 0.0793, 0.3246, 1.587,   // w11..w14: post-lapse stability
  0.2272, 2.8755,                  // w15: hard penalty, w16: easy bonus
  0.5425, 0.0912,                  // w17..w18: same-day short-term stability review factors
]);

export const FSRS_RATINGS = Object.freeze({
  1: Object.freeze({ value: 1, key: 'again', name: 'Again', label: '重来', shortcut: '1', tone: 'danger' }),
  2: Object.freeze({ value: 2, key: 'hard', name: 'Hard', label: '困难', shortcut: '2', tone: 'learning' }),
  3: Object.freeze({ value: 3, key: 'good', name: 'Good', label: '良好', shortcut: '3', tone: 'accent' }),
  4: Object.freeze({ value: 4, key: 'easy', name: 'Easy', label: '简单', shortcut: '4', tone: 'mastered' }),
});

function esc(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function clamp(val, min, max) {
  return Math.min(max, Math.max(min, val));
}

function roundNum(val, digits = 4) {
  const f = 10 ** digits;
  return Math.round(val * f) / f;
}

function initDifficulty(rating) {
  return clamp(W[4] - (rating - 3) * W[5], 1, 10);
}

function nextDifficulty(d, rating) {
  const d0Good = W[4];
  const dPrime = d - W[6] * (rating - 3);
  return clamp(W[7] * d0Good + (1 - W[7]) * dPrime, 1, 10);
}

function computeRetrievability(elapsedDays, stability) {
  if (!Number.isFinite(stability) || stability <= 0) return 0;
  const t = Math.max(0, elapsedDays);
  return (1 + t / (9 * stability)) ** -1;
}

function recallStability(d, s, r, rating) {
  const hardPenalty = rating === 2 ? W[15] : 1;
  const easyBonus = rating === 4 ? W[16] : 1;
  const factor =
    Math.exp(W[8]) *
    (11 - d) *
    s ** -W[9] *
    (Math.exp(W[10] * (1 - r)) - 1) *
    hardPenalty *
    easyBonus;
  return Math.max(0.1, s * (1 + factor));
}

function sameDayStability(s, rating) {
  return Math.max(0.1, s * Math.exp(W[17] * (rating - 3 + W[18])));
}

function lapseStability(d, s, r) {
  const sForget =
    W[11] *
    d ** -W[12] *
    ((s + 1) ** W[13] - 1) *
    Math.exp(W[14] * (1 - r));
  return clamp(sForget, 0.1, Math.max(0.1, s));
}

function stabilityToIntervalDays(s, requestRetention = DEFAULT_RETENTION) {
  // Inverse of R = (1 + t / (9 * S))^-1  =>  t = 9 * S * (1 / R - 1)
  const raw = 9 * s * (1 / requestRetention - 1);
  return clamp(Math.round(raw), 1, MAX_INTERVAL_DAYS);
}

function formatIntervalLabel(intervalDays) {
  if (!Number.isFinite(intervalDays) || intervalDays <= RELEARN_DAYS + 1e-6) {
    return '< 10m';
  }
  if (intervalDays < 1) {
    const hrs = Math.max(1, Math.round(intervalDays * 24));
    return `${hrs} 小时`;
  }
  if (intervalDays < 30) {
    return `${Math.round(intervalDays)} 天`;
  }
  if (intervalDays < 365) {
    const months = (intervalDays / 30).toFixed(1).replace(/\.0$/, '');
    return `${months} 月`;
  }
  const years = (intervalDays / 365).toFixed(1).replace(/\.0$/, '');
  return `${years} 年`;
}

function normalizeCard(card, nowMs) {
  const base = card && typeof card === 'object' ? card : {};
  const stability = Number.isFinite(Number(base.stability)) ? Number(base.stability) : 0;
  const difficulty = Number.isFinite(Number(base.difficulty)) ? Number(base.difficulty) : 0;
  const reps = Number.isInteger(base.reps) && base.reps >= 0 ? base.reps : 0;
  const lapses = Number.isInteger(base.lapses) && base.lapses >= 0 ? base.lapses : 0;
  const lastReview = Number.isFinite(Number(base.lastReview)) ? Number(base.lastReview) : null;
  const dueAt = Number.isFinite(Number(base.dueAt)) ? Number(base.dueAt) : nowMs;
  const state =
    base.state === 'learning' || base.state === 'review' || base.state === 'new'
      ? base.state
      : reps > 0 && stability > 0
        ? 'review'
        : 'new';
  return {
    ...base,
    id: base.id ?? 'card',
    stability,
    difficulty,
    reps,
    lapses,
    lastReview,
    dueAt,
    state,
  };
}

function computeNextForRating(norm, rating, nowMs, requestRetention = DEFAULT_RETENTION) {
  const isNew = norm.state === 'new' || norm.reps === 0 || norm.stability <= 0;

  if (isNew) {
    const s = W[rating - 1];
    const d = initDifficulty(rating);
    const intervalDays =
      rating === 1
        ? RELEARN_DAYS
        : rating === 2
          ? Math.max(1, Math.round(s))
          : stabilityToIntervalDays(s, requestRetention);
    const nextState = rating === 1 || rating === 2 ? 'learning' : 'review';
    return {
      stability: roundNum(s, 4),
      difficulty: roundNum(d, 4),
      intervalDays,
      state: nextState,
      lapses: norm.lapses + (rating === 1 ? 1 : 0),
      retrievability: 1,
    };
  }

  const elapsedDays = norm.lastReview != null ? Math.max(0, (nowMs - norm.lastReview) / DAY_MS) : 0;
  const r = computeRetrievability(elapsedDays, norm.stability);
  const dNext = nextDifficulty(norm.difficulty > 0 ? norm.difficulty : W[4], rating);

  if (rating === 1) {
    const sNext = lapseStability(dNext, norm.stability, r);
    return {
      stability: roundNum(sNext, 4),
      difficulty: roundNum(dNext, 4),
      intervalDays: RELEARN_DAYS,
      state: 'learning',
      lapses: norm.lapses + 1,
      retrievability: roundNum(r, 4),
    };
  }

  // Recall success (Hard=2, Good=3, Easy=4)
  const sNext =
    elapsedDays < 1
      ? sameDayStability(norm.stability, rating)
      : recallStability(dNext, norm.stability, r, rating);

  const rawInterval =
    rating === 2 && norm.state === 'learning' && sNext < 1
      ? 0.5
      : stabilityToIntervalDays(sNext, requestRetention);

  return {
    stability: roundNum(sNext, 4),
    difficulty: roundNum(dNext, 4),
    intervalDays: rawInterval,
    state: 'review',
    lapses: norm.lapses,
    retrievability: roundNum(r, 4),
  };
}

/**
 * Genuine FSRS-4.5 scheduling step.
 * Ensures strict monotonic interval ordering (Again < Hard < Good < Easy).
 */
export function scheduleCard(card, rating, nowMs = Date.now()) {
  const g = Number(rating);
  if (![1, 2, 3, 4].includes(g)) {
    throw new RangeError(`Invalid FSRS rating: ${rating}. Expected 1 (Again), 2 (Hard), 3 (Good), or 4 (Easy).`);
  }
  const now = Number.isFinite(Number(nowMs)) ? Number(nowMs) : Date.now();
  const norm = normalizeCard(card, now);

  // Compute all 4 branches so monotonic separation (Again < Hard < Good < Easy) is guaranteed
  const c1 = computeNextForRating(norm, 1, now);
  const c2 = computeNextForRating(norm, 2, now);
  const c3 = computeNextForRating(norm, 3, now);
  const c4 = computeNextForRating(norm, 4, now);

  c1.intervalDays = RELEARN_DAYS;
  if (c2.intervalDays <= c1.intervalDays) c2.intervalDays = 0.5;
  if (c3.intervalDays <= c2.intervalDays) {
    c3.intervalDays = c2.intervalDays < 1 ? 1 : Math.round(c2.intervalDays) + 1;
  }
  if (c4.intervalDays <= c3.intervalDays) {
    c4.intervalDays = Math.round(c3.intervalDays) + 1;
  }

  const chosen = g === 1 ? c1 : g === 2 ? c2 : g === 3 ? c3 : c4;
  const dueAt = Math.round(now + chosen.intervalDays * DAY_MS);

  const nextCard = {
    ...norm,
    stability: chosen.stability,
    difficulty: chosen.difficulty,
    reps: norm.reps + 1,
    lapses: chosen.lapses,
    lastReview: now,
    dueAt,
    state: chosen.state,
  };

  return {
    card: nextCard,
    intervalDays: chosen.intervalDays,
    nextLabel: formatIntervalLabel(chosen.intervalDays),
    retrievability: chosen.retrievability,
  };
}

export function previewIntervals(card, nowMs = Date.now()) {
  return {
    1: scheduleCard(card, 1, nowMs).nextLabel,
    2: scheduleCard(card, 2, nowMs).nextLabel,
    3: scheduleCard(card, 3, nowMs).nextLabel,
    4: scheduleCard(card, 4, nowMs).nextLabel,
  };
}

function sanitizeAnkiField(text) {
  return String(text ?? '')
    .replace(/\t+/g, ' ')
    .replace(/\r\n/g, '\n')
    .replace(/\r/g, '\n')
    .trim()
    .replace(/\n/g, '<br>');
}

function sanitizeAnkiTags(card) {
  const rawList = Array.isArray(card?.tags)
    ? card.tags
    : typeof card?.tags === 'string'
      ? card.tags.split(/[\s,;]+/)
      : [card?.stageId, card?.nodeId, card?.kind];
  return rawList
    .filter(Boolean)
    .map((t) => String(t).trim().replace(/\s+/g, '_').replace(/[^\w\u4e00-\u9fa5\-:/]/g, ''))
    .filter(Boolean)
    .join(' ');
}

/**
 * Generates valid UTF-8 TSV (`Front\tBack\tTags`) compatible with Anki File->Import
 * and triggers a browser file download when running in a browser context.
 */
export function exportAnkiTsv(cards = [], options = {}) {
  const list = Array.isArray(cards) ? cards : [];
  const rows = list.map((c) => {
    const front = sanitizeAnkiField(c.front ?? c.question ?? c.term ?? c.title ?? '');
    const back = sanitizeAnkiField(c.back ?? c.answer ?? c.definition ?? c.summary ?? '');
    const tags = sanitizeAnkiTags(c);
    return `${front}\t${back}\t${tags}`;
  });
  const tsv = rows.join('\n');

  const shouldDownload = options.download !== false;
  if (
    shouldDownload &&
    typeof document !== 'undefined' &&
    typeof Blob !== 'undefined' &&
    typeof URL !== 'undefined' &&
    typeof URL.createObjectURL === 'function'
  ) {
    const filename = options.filename || `ai-infra-studio-anki-${new Date().toISOString().slice(0, 10)}.tsv`;
    const blob = new Blob(['\uFEFF', tsv], { type: 'text/tab-separated-values;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  return tsv;
}

/* ============================================================================
 * UI Styles & Helpers (Scoped once per document)
 * ========================================================================== */

function ensureFsrsStyles() {
  if (typeof document === 'undefined') return;
  if (document.getElementById('studio-fsrs-styles')) return;
  const style = document.createElement('style');
  style.id = 'studio-fsrs-styles';
  style.textContent = `
    .fsrs-shell { display: flex; flex-direction: column; gap: 16px; }
    .fsrs-header { display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 12px; }
    .fsrs-kicker { font-family: var(--mono); font-size: 11px; font-weight: 700; letter-spacing: 0.06em; color: var(--accent); text-transform: uppercase; }
    .fsrs-heading { margin: 2px 0 4px; font-size: 20px; font-weight: 700; color: var(--ink); line-height: 1.3; }
    .fsrs-sub { margin: 0; font-size: 13px; color: var(--ink-secondary); }
    .fsrs-actions { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }

    .fsrs-kpi-row { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; }
    @media (max-width: 760px) { .fsrs-kpi-row { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
    .fsrs-kpi { padding: 12px 14px; border-radius: 12px; background: var(--surface); border: 1px solid var(--border); box-shadow: var(--shadow-sm); display: flex; flex-direction: column; gap: 3px; }
    .fsrs-kpi__label { font-size: 11.5px; color: var(--ink-muted); }
    .fsrs-kpi__val { font-family: var(--mono); font-size: 21px; font-weight: 700; color: var(--ink); line-height: 1.2; }
    .fsrs-kpi__val--accent { color: var(--accent); }
    .fsrs-kpi__val--mastered { color: var(--mastered); }
    .fsrs-kpi__val--learning { color: var(--learning); }
    .fsrs-kpi__hint { font-size: 11px; color: var(--ink-muted); }

    .fsrs-toolbar { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px; padding: 10px 12px; border-radius: 12px; background: var(--surface-subtle); border: 1px solid var(--border); }
    .fsrs-filter-group { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
    .fsrs-select { padding: 5px 10px; border-radius: 8px; border: 1px solid var(--border); background: var(--surface); color: var(--ink); font-size: 12.5px; cursor: pointer; }

    .fsrs-card { padding: 22px 24px; border-radius: 16px; background: var(--surface); border: 1px solid var(--border); box-shadow: var(--shadow-md); display: flex; flex-direction: column; gap: 16px; }
    .fsrs-card__meta { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px; font-size: 12px; color: var(--ink-muted); padding-bottom: 10px; border-bottom: 1px solid var(--border); }
    .fsrs-pill { display: inline-flex; align-items: center; gap: 5px; padding: 2px 9px; border-radius: 999px; font-size: 11.5px; font-weight: 600; background: var(--surface-subtle); border: 1px solid var(--border); color: var(--ink-secondary); }
    .fsrs-pill--new { background: var(--accent-soft); border-color: var(--accent-border); color: var(--accent); }
    .fsrs-pill--learning { background: var(--learning-bg); border-color: var(--learning-border); color: var(--learning); }
    .fsrs-pill--review { background: var(--mastered-bg); border-color: var(--mastered-border); color: var(--mastered); }

    .fsrs-face-label { font-family: var(--mono); font-size: 11px; font-weight: 700; letter-spacing: 0.05em; color: var(--ink-muted); text-transform: uppercase; margin-bottom: 6px; }
    .fsrs-front { font-size: 16.5px; font-weight: 600; color: var(--ink); line-height: 1.65; white-space: pre-wrap; word-break: break-word; }
    .fsrs-front code, .fsrs-back code { font-family: var(--mono); font-size: 0.9em; padding: 1px 5px; border-radius: 5px; background: var(--surface-subtle); border: 1px solid var(--border); }

    .fsrs-reveal-box { display: flex; flex-direction: column; align-items: center; gap: 8px; padding: 22px 16px; border-radius: 12px; border: 1px dashed var(--border-strong); background: var(--surface-subtle); cursor: pointer; transition: border-color 140ms ease, background 140ms ease; }
    .fsrs-reveal-box:hover { border-color: var(--accent); background: var(--accent-soft); }
    .fsrs-reveal-hint { font-size: 12px; color: var(--ink-muted); }

    .fsrs-back { padding: 16px 18px; border-radius: 12px; background: var(--surface-subtle); border: 1px solid var(--accent-border); color: var(--ink); font-size: 14.5px; line-height: 1.7; white-space: pre-wrap; word-break: break-word; }

    .fsrs-rating-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; }
    @media (max-width: 640px) { .fsrs-rating-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
    .fsrs-rate-btn { display: flex; flex-direction: column; align-items: center; gap: 4px; padding: 11px 10px; border-radius: 11px; border: 1px solid var(--border); background: var(--surface); cursor: pointer; transition: transform 110ms ease, border-color 130ms ease, background 130ms ease; }
    .fsrs-rate-btn:hover { transform: translateY(-1px); }
    .fsrs-rate-btn__top { display: flex; align-items: center; gap: 6px; font-size: 13.5px; font-weight: 700; }
    .fsrs-rate-btn__kbd { font-family: var(--mono); font-size: 10.5px; padding: 1px 5px; border-radius: 4px; border: 1px solid var(--border); background: var(--surface-subtle); color: var(--ink-muted); }
    .fsrs-rate-btn__next { font-family: var(--mono); font-size: 12px; color: var(--ink-secondary); }

    .fsrs-rate-btn--danger { border-color: rgba(220, 38, 38, 0.35); color: var(--danger); }
    .fsrs-rate-btn--danger:hover { background: var(--danger-bg); border-color: var(--danger); }
    .fsrs-rate-btn--learning { border-color: var(--learning-border); color: var(--learning); }
    .fsrs-rate-btn--learning:hover { background: var(--learning-bg); border-color: var(--learning); }
    .fsrs-rate-btn--accent { border-color: var(--accent-border); color: var(--accent); }
    .fsrs-rate-btn--accent:hover { background: var(--accent-soft); border-color: var(--accent); }
    .fsrs-rate-btn--mastered { border-color: var(--mastered-border); color: var(--mastered); }
    .fsrs-rate-btn--mastered:hover { background: var(--mastered-bg); border-color: var(--mastered); }

    .fsrs-empty { padding: 36px 24px; border-radius: 16px; background: var(--surface); border: 1px dashed var(--border-strong); text-align: center; display: flex; flex-direction: column; align-items: center; gap: 10px; }
    .fsrs-empty__title { font-size: 16px; font-weight: 700; color: var(--ink); }
    .fsrs-empty__desc { font-size: 13px; color: var(--ink-secondary); max-width: 520px; }
  `;
  document.head.appendChild(style);
}

function formatRichText(text) {
  // Safely escape all HTML first, then render simple inline `code` and **bold** spans
  return esc(text)
    .replace(/`([^`\n]+)`/g, '<code>$1</code>')
    .replace(/\*\*([^*\n]+)\*\*/g, '<strong>$1</strong>');
}

function extractCardStateMap(fsrsState) {
  if (!fsrsState || typeof fsrsState !== 'object') return {};
  if (fsrsState.cards && typeof fsrsState.cards === 'object') return fsrsState.cards;
  return fsrsState;
}

function isSameLocalDay(tsMs, nowMs) {
  if (!Number.isFinite(Number(tsMs))) return false;
  const a = new Date(Number(tsMs));
  const b = new Date(nowMs);
  return a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate();
}

const activeKeyHandlers = new WeakMap();

/**
 * Interactive FSRS-4.5 Daily Review Dashboard & Flashcard Runner.
 */
export function renderFsrsReviewView(
  container,
  { cards = [], fsrsState = {}, onRate, onSyncDeck, onJumpNode } = {}
) {
  if (!container) return;
  ensureFsrsStyles();

  // Remove any previously registered keyboard shortcut listener for this container
  const prevHandler = activeKeyHandlers.get(container);
  if (prevHandler && typeof window !== 'undefined') {
    window.removeEventListener('keydown', prevHandler);
    activeKeyHandlers.delete(container);
  }

  const cardList = Array.isArray(cards) ? cards : [];
  const localStateMap = { ...extractCardStateMap(fsrsState) };

  const ui = {
    stageFilter: 'all',
    kindFilter: 'all',
    revealed: false,
    practiceAhead: false,
    practiceOffset: 0,
    sessionReviewed: 0,
    lastToast: '',
  };

  const stageOptions = [];
  const seenStages = new Set();
  for (const c of cardList) {
    const sid = c.stageId || 'general';
    if (!seenStages.has(sid)) {
      seenStages.add(sid);
      stageOptions.push({ id: sid, label: c.stageLabel || sid });
    }
  }

  function getMergedCard(card, nowMs) {
    const saved = localStateMap[card.id];
    return normalizeCard({ ...card, ...(saved && typeof saved === 'object' ? saved : {}) }, nowMs);
  }

  function getFilteredCards(nowMs) {
    return cardList
      .filter((c) => (ui.stageFilter === 'all' ? true : (c.stageId || 'general') === ui.stageFilter))
      .filter((c) => (ui.kindFilter === 'all' ? true : (c.kind || 'quiz') === ui.kindFilter))
      .map((c) => getMergedCard(c, nowMs));
  }

  function computeMetrics(allMerged, nowMs) {
    let dueCount = 0;
    let reviewedToday = 0;
    let matureCount = 0;
    let retSum = 0;
    let retCount = 0;

    for (const c of allMerged) {
      if (c.state === 'new' || c.dueAt <= nowMs) dueCount += 1;
      if (isSameLocalDay(c.lastReview, nowMs)) reviewedToday += 1;
      if (c.stability >= 21) matureCount += 1;
      if (c.reps > 0 && c.stability > 0 && c.lastReview != null) {
        const elapsed = Math.max(0, (nowMs - c.lastReview) / DAY_MS);
        retSum += computeRetrievability(elapsed, c.stability);
        retCount += 1;
      }
    }

    const baseToday = Number.isFinite(Number(fsrsState?.reviewedToday))
      ? Number(fsrsState.reviewedToday)
      : 0;

    return {
      total: allMerged.length,
      dueCount,
      reviewedToday: Math.max(reviewedToday, baseToday + ui.sessionReviewed),
      matureCount,
      avgRetentionPct: retCount > 0 ? Math.round((retSum / retCount) * 100) : null,
    };
  }

  function getDueQueue(filtered, nowMs) {
    return filtered
      .filter((c) => c.state === 'new' || c.dueAt <= nowMs)
      .sort((a, b) => {
        // Prioritize learning -> overdue review -> new
        const rank = (x) => (x.state === 'learning' ? 0 : x.state === 'review' ? 1 : 2);
        const diff = rank(a) - rank(b);
        if (diff !== 0) return diff;
        return (a.dueAt || 0) - (b.dueAt || 0);
      });
  }

  function handleRate(card, rating) {
    const nowMs = Date.now();
    const res = scheduleCard(card, rating, nowMs);
    localStateMap[card.id] = {
      id: card.id,
      stability: res.card.stability,
      difficulty: res.card.difficulty,
      reps: res.card.reps,
      lapses: res.card.lapses,
      lastReview: res.card.lastReview,
      dueAt: res.card.dueAt,
      state: res.card.state,
    };
    ui.revealed = false;
    ui.sessionReviewed += 1;
    if (ui.practiceAhead) ui.practiceOffset += 1;
    ui.lastToast = `已评分「${FSRS_RATINGS[rating].label}」· 下次复习：${res.nextLabel}`;

    if (typeof onRate === 'function') {
      onRate(card.id, rating, res);
    }
    render();
  }

  function render() {
    const nowMs = Date.now();
    const allMerged = cardList.map((c) => getMergedCard(c, nowMs));
    const filtered = getFilteredCards(nowMs);
    const metrics = computeMetrics(allMerged, nowMs);
    const dueQueue = getDueQueue(filtered, nowMs);

    let activeCard = null;
    if (dueQueue.length > 0) {
      ui.practiceAhead = false;
      activeCard = dueQueue[0];
    } else if (ui.practiceAhead && filtered.length > 0) {
      const sorted = [...filtered].sort((a, b) => (a.dueAt || 0) - (b.dueAt || 0));
      activeCard = sorted[ui.practiceOffset % sorted.length];
    }

    const donePct =
      metrics.dueCount + metrics.reviewedToday > 0
        ? Math.round((metrics.reviewedToday / (metrics.dueCount + metrics.reviewedToday)) * 100)
        : metrics.total > 0
          ? 100
          : 0;

    const kindLabels = {
      quiz: '闭卷自检',
      formula: '核心公式',
      glossary: '术语卡片',
      concept: '概念卡片',
    };

    let stageBodyHtml = '';

    if (cardList.length === 0) {
      stageBodyHtml = `
        <div class="fsrs-empty">
          <div class="fsrs-empty__title">FSRS 记忆卡组尚为空</div>
          <div class="fsrs-empty__desc">
            从你的课程节点（§7 闭卷自检题、核心公式与高频术语）一键生成 FSRS-4.5 间隔重复卡片，科学对抗艾宾浩斯遗忘曲线。
          </div>
          <div class="fsrs-actions">
            <button type="button" class="btn btn--primary" data-fsrs-sync="learned">导入已学节点卡片</button>
            <button type="button" class="btn" data-fsrs-sync="all">导入全部节点卡片</button>
          </div>
        </div>
      `;
    } else if (!activeCard) {
      const nextUpcoming = [...filtered].sort((a, b) => (a.dueAt || 0) - (b.dueAt || 0))[0];
      const nextDueIn = nextUpcoming
        ? formatIntervalLabel(Math.max(RELEARN_DAYS, (nextUpcoming.dueAt - nowMs) / DAY_MS))
        : '—';
      stageBodyHtml = `
        <div class="fsrs-empty">
          <div class="fsrs-empty__title">当前筛选范围内的到期卡片已全部复习完毕！</div>
          <div class="fsrs-empty__desc">
            ${
              filtered.length === 0
                ? '当前筛选条件下没有卡片，请切换阶段或题型筛选。'
                : `共 ${filtered.length} 张卡片已进入 FSRS 记忆调度，下一张卡片约 ${esc(nextDueIn)} 后到期。`
            }
          </div>
          <div class="fsrs-actions">
            ${
              filtered.length > 0
                ? '<button type="button" class="btn btn--primary" data-fsrs-ahead>提前自由刷卡</button>'
                : ''
            }
            <button type="button" class="btn" data-fsrs-export>↓ 导出 Anki 卡包 (.tsv)</button>
          </div>
        </div>
      `;
    } else {
      const previews = previewIntervals(activeCard, nowMs);
      const stateLabel =
        activeCard.state === 'new'
          ? '新卡片'
          : activeCard.state === 'learning'
            ? `学习中 · 复习 ${activeCard.reps} 次`
            : `复习中 · S=${activeCard.stability.toFixed(1)}d · D=${activeCard.difficulty.toFixed(1)}`;
      const stateClass =
        activeCard.state === 'new'
          ? 'fsrs-pill--new'
          : activeCard.state === 'learning'
            ? 'fsrs-pill--learning'
            : 'fsrs-pill--review';
      const curRet =
        activeCard.reps > 0 && activeCard.stability > 0 && activeCard.lastReview != null
          ? `${Math.round(computeRetrievability(Math.max(0, (nowMs - activeCard.lastReview) / DAY_MS), activeCard.stability) * 100)}%`
          : null;

      stageBodyHtml = `
        <div class="fsrs-card" data-fsrs-card-id="${esc(activeCard.id)}">
          <div class="fsrs-card__meta">
            <div class="fsrs-filter-group">
              <span class="fsrs-pill ${stateClass}">${esc(stateLabel)}</span>
              ${curRet ? `<span class="fsrs-pill">当前预测保持率 ${esc(curRet)}</span>` : ''}
              <span class="fsrs-pill">${esc(kindLabels[activeCard.kind] || activeCard.kind || '复习卡')}</span>
              ${
                activeCard.nodeTitle || activeCard.stageLabel
                  ? `<span class="fsrs-pill">${esc(
                      [activeCard.stageLabel, activeCard.nodeTitle].filter(Boolean).join(' · ')
                    )}</span>`
                  : ''
              }
            </div>
            <div class="fsrs-filter-group">
              <span>${
                dueQueue.length > 0
                  ? `待复习队列：剩余 ${dueQueue.length} 张`
                  : `提前练习模式 · ${filtered.length} 张`
              }</span>
              ${
                activeCard.nodeId
                  ? `<button type="button" class="btn btn--sm btn--ghost" data-fsrs-jump data-stage-id="${esc(
                      activeCard.stageId || ''
                    )}" data-node-id="${esc(activeCard.nodeId)}">跳回原节点复习 →</button>`
                  : ''
              }
            </div>
          </div>

          <div>
            <div class="fsrs-face-label">正面 · 主动提取（Question / Formula / Term）</div>
            <div class="fsrs-front">${formatRichText(activeCard.front || activeCard.question || activeCard.title || '')}</div>
          </div>

          ${
            !ui.revealed
              ? `
                <div class="fsrs-reveal-box" data-fsrs-reveal role="button" tabindex="0">
                  <button type="button" class="btn btn--primary">显示参考答案与评分</button>
                  <span class="fsrs-reveal-hint">先在脑中完整复述一遍，再点击卡片或按 <kbd>Space</kbd> 核对</span>
                </div>
              `
              : `
                <div>
                  <div class="fsrs-face-label">背面 · 参考要点（Answer / Derivation）</div>
                  <div class="fsrs-back">${formatRichText(activeCard.back || activeCard.answer || '（暂无背面说明）')}</div>
                </div>
                <div class="fsrs-rating-grid">
                  ${[1, 2, 3, 4]
                    .map((r) => {
                      const info = FSRS_RATINGS[r];
                      return `
                        <button type="button" class="fsrs-rate-btn fsrs-rate-btn--${info.tone}" data-fsrs-rate="${r}">
                          <span class="fsrs-rate-btn__top">
                            <span class="fsrs-rate-btn__kbd">${info.shortcut}</span>
                            <span>${esc(info.label)} (${esc(info.name)})</span>
                          </span>
                          <span class="fsrs-rate-btn__next">${esc(previews[r])}</span>
                        </button>
                      `;
                    })
                    .join('')}
                </div>
              `
          }
        </div>
      `;
    }

    container.innerHTML = `
      <div class="fsrs-shell">
        <div class="widget-card">
          <div class="fsrs-header">
            <div>
              <span class="fsrs-kicker">FSRS-4.5 · SPACED REPETITION ENGINE</span>
              <h2 class="fsrs-heading">科学间隔复习中心</h2>
              <p class="fsrs-sub">基于三要素记忆模型（稳定性 S · 难度 D · 保持率 R）动态安排最优复习间隔，支持一键导出 Anki 卡包。</p>
            </div>
            <div class="fsrs-actions">
              <button type="button" class="btn btn--sm" data-fsrs-sync="learned">导入已学节点卡片</button>
              <button type="button" class="btn btn--sm" data-fsrs-sync="all">导入全部节点卡片</button>
              <button type="button" class="btn btn--sm btn--emerald" data-fsrs-export ${cardList.length === 0 ? 'disabled' : ''}>↓ 导出 Anki 卡包 (.tsv)</button>
            </div>
          </div>

          <div class="fsrs-kpi-row" style="margin-top:14px;">
            <div class="fsrs-kpi">
              <span class="fsrs-kpi__label">今日待复习 (Due)</span>
              <strong class="fsrs-kpi__val ${metrics.dueCount > 0 ? 'fsrs-kpi__val--accent' : 'fsrs-kpi__val--mastered'}">${metrics.dueCount}</strong>
              <span class="fsrs-kpi__hint">总卡组 ${metrics.total} 张</span>
            </div>
            <div class="fsrs-kpi">
              <span class="fsrs-kpi__label">今日已复习</span>
              <strong class="fsrs-kpi__val fsrs-kpi__val--mastered">${metrics.reviewedToday}</strong>
              <span class="fsrs-kpi__hint">目标保持率 90%</span>
            </div>
            <div class="fsrs-kpi">
              <span class="fsrs-kpi__label">平均记忆保持率 R</span>
              <strong class="fsrs-kpi__val fsrs-kpi__val--learning">${metrics.avgRetentionPct != null ? `${metrics.avgRetentionPct}%` : '—'}</strong>
              <span class="fsrs-kpi__hint">已掌握成熟卡 ${metrics.matureCount} 张</span>
            </div>
            <div class="fsrs-kpi">
              <span class="fsrs-kpi__label">今日进度</span>
              <strong class="fsrs-kpi__val">${donePct}%</strong>
              <div class="prog-bar" style="margin-top:4px;"><div class="prog-bar__fill" style="width:${donePct}%"></div></div>
            </div>
          </div>
        </div>

        <div class="fsrs-toolbar">
          <div class="fsrs-filter-group">
            <label style="font-size:12px;color:var(--ink-muted);">阶段筛选：</label>
            <select class="fsrs-select" data-fsrs-stage-filter>
              <option value="all" ${ui.stageFilter === 'all' ? 'selected' : ''}>全部阶段 (${cardList.length})</option>
              ${stageOptions
                .map(
                  (s) =>
                    `<option value="${esc(s.id)}" ${ui.stageFilter === s.id ? 'selected' : ''}>${esc(s.label)}</option>`
                )
                .join('')}
            </select>
            <select class="fsrs-select" data-fsrs-kind-filter>
              <option value="all" ${ui.kindFilter === 'all' ? 'selected' : ''}>全部题型</option>
              <option value="quiz" ${ui.kindFilter === 'quiz' ? 'selected' : ''}>闭卷自检题</option>
              <option value="formula" ${ui.kindFilter === 'formula' ? 'selected' : ''}>核心公式</option>
              <option value="glossary" ${ui.kindFilter === 'glossary' ? 'selected' : ''}>高频术语</option>
            </select>
          </div>
          <div style="font-size:12px;color:var(--ink-muted);">
            ${ui.lastToast ? esc(ui.lastToast) : '快捷键：Space 翻面 · 1~4 评分'}
          </div>
        </div>

        ${stageBodyHtml}
      </div>
    `;

    // Bind events
    container.querySelectorAll('[data-fsrs-sync]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const scope = btn.getAttribute('data-fsrs-sync') || 'learned';
        onSyncDeck?.(scope);
      });
    });

    container.querySelectorAll('[data-fsrs-export]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const targetCards = filtered.length > 0 ? filtered : cardList;
        if (!targetCards.length) return;
        exportAnkiTsv(targetCards);
        ui.lastToast = `已导出 ${targetCards.length} 张卡片到 Anki TSV 文件`;
        render();
      });
    });

    const stageSel = container.querySelector('[data-fsrs-stage-filter]');
    stageSel?.addEventListener('change', (e) => {
      ui.stageFilter = e.target.value;
      ui.revealed = false;
      ui.practiceOffset = 0;
      render();
    });

    const kindSel = container.querySelector('[data-fsrs-kind-filter]');
    kindSel?.addEventListener('change', (e) => {
      ui.kindFilter = e.target.value;
      ui.revealed = false;
      ui.practiceOffset = 0;
      render();
    });

    container.querySelector('[data-fsrs-ahead]')?.addEventListener('click', () => {
      ui.practiceAhead = true;
      ui.practiceOffset = 0;
      ui.revealed = false;
      render();
    });

    const revealEl = container.querySelector('[data-fsrs-reveal]');
    revealEl?.addEventListener('click', () => {
      ui.revealed = true;
      render();
    });

    container.querySelectorAll('[data-fsrs-rate]').forEach((btn) => {
      btn.addEventListener('click', () => {
        if (!activeCard) return;
        const r = Number(btn.getAttribute('data-fsrs-rate'));
        handleRate(activeCard, r);
      });
    });

    container.querySelector('[data-fsrs-jump]')?.addEventListener('click', (e) => {
      const el = e.currentTarget;
      const stId = el.getAttribute('data-stage-id');
      const ndId = el.getAttribute('data-node-id');
      if (ndId) onJumpNode?.(stId, ndId);
    });
  }

  // Keyboard shortcuts (Space to reveal, 1..4 to rate)
  if (typeof window !== 'undefined') {
    const onKeyDown = (e) => {
      if (!container.isConnected) {
        window.removeEventListener('keydown', onKeyDown);
        activeKeyHandlers.delete(container);
        return;
      }
      const tag = (e.target?.tagName || '').toLowerCase();
      if (tag === 'input' || tag === 'textarea' || tag === 'select' || e.target?.isContentEditable) {
        return;
      }
      if (e.metaKey || e.ctrlKey || e.altKey) return;

      const nowMs = Date.now();
      const filtered = getFilteredCards(nowMs);
      const dueQueue = getDueQueue(filtered, nowMs);
      let activeCard = dueQueue[0] || null;
      if (!activeCard && ui.practiceAhead && filtered.length > 0) {
        const sorted = [...filtered].sort((a, b) => (a.dueAt || 0) - (b.dueAt || 0));
        activeCard = sorted[ui.practiceOffset % sorted.length];
      }
      if (!activeCard) return;

      if (e.code === 'Space' && !ui.revealed) {
        e.preventDefault();
        ui.revealed = true;
        render();
        return;
      }
      if (ui.revealed && ['1', '2', '3', '4'].includes(e.key)) {
        e.preventDefault();
        handleRate(activeCard, Number(e.key));
      }
    };
    window.addEventListener('keydown', onKeyDown);
    activeKeyHandlers.set(container, onKeyDown);
  }

  render();
}
