/* Zero-dependency Closed-Book Feynman / AI Socratic Examiner & Browser Pyodide WASM Kata Runner
 * for AI x Agent Infra Study Studio 3.0
 */

const AI_CONFIG_KEY = 'studio-examiner-ai-config';
const PYODIDE_CDN_JS = 'https://cdn.jsdelivr.net/pyodide/v0.27.5/full/pyodide.js';
const PYODIDE_INDEX_URL = 'https://cdn.jsdelivr.net/pyodide/v0.27.5/full/';

const EN_STOPWORDS = new Set([
  'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'were', 'been', 'being',
  'can', 'could', 'not', 'only', 'into', 'more', 'less', 'than', 'when', 'then', 'such', 'also',
  'each', 'both', 'very', 'just', 'will', 'would', 'should', 'have', 'has', 'had', 'but', 'use',
  'used', 'using', 'per', 'via', 'vs', 'eg', 'ie', 'etc', 'all', 'any', 'one', 'two', 'new',
  'same', 'other', 'its', 'their', 'they', 'them', 'you', 'your', 'our', 'about', 'after',
  'before', 'between', 'under', 'over', 'where', 'which', 'while', 'what', 'why', 'how',
  'because', 'since', 'through', 'without', 'within', 'true', 'false', 'none', 'null',
]);

const ZH_STOPWORDS = new Set([
  '参考思路', '定量要点', '参考答案', '工程问题', '具体问题', '核心要点', '基本概念', '主要原因',
  '因为', '所以', '如果', '那么', '但是', '而且', '不仅', '同时', '因此', '从而', '进而', '以及',
  '或者', '并且', '虽然', '然而', '不过', '还是', '就是', '其实', '比如', '例如', '一般', '通常',
  '往往', '主要', '核心', '关键', '重要', '基本', '具体', '实际', '真实', '当前', '现在', '最终',
  '直接', '完全', '必须', '需要', '可以', '能够', '应该', '不会', '不能', '没有', '不是', '只能',
  '通过', '采用', '使用', '利用', '基于', '根据', '按照', '针对', '对于', '关于', '由于', '为了',
  '导致', '造成', '引起', '带来', '产生', '出现', '发生', '实现', '完成', '执行', '进行', '处理',
  '解决', '避免', '防止', '保证', '确保', '严格保证', '提高', '提升', '降低', '减少', '增加',
  '上升', '下降', '场景', '情况', '条件', '方面', '部分', '过程', '阶段', '方式', '方法', '问题',
  '结果', '效果', '机制', '原理', '设计', '架构', '系统', '模型', '请求', '数据', '计算', '内存',
  '时间', '空间', '不同', '相同', '一样', '非常', '明显', '严重', '大幅', '显著', '容易', '可能',
  '所有', '每个', '任何', '其他', '另外', '首先', '其次', '最后', '然后', '接着', '之后', '之前',
  '以下', '以上', '前半段', '后半段', '半段相同', '半段不同', '完全一致', '完全不同', '强烈依赖',
  '看到', '经过', '叠加', '产生', '导致乱码', '才能', '才会', '就会', '都会', '也会', '就会撞',
]);

// High-signal AI & Agent Infra Chinese technical terms (prioritized if present in reference)
const DOMAIN_ZH_TERMS = [
  '合并访存', '访存效率', '带宽利用率', '显存带宽', '显存碎片', '内部碎片', '外部碎片', '预留浪费',
  '前缀缓存', '前缀复用', '缓存命中率', '命中率', '链式哈希', '哈希碰撞', '延迟淘汰', '惰性淘汰',
  '引用计数', '写时复制', '只读满块', '空闲块池', '物理块', '逻辑块', '块表', '页表', '间接寻址',
  '元数据', '调度延迟', '缓存抖动', '抢占', '换出', '重算', '调度器', '连续批处理', '迭代级调度',
  '分块预填充', '首字延迟', '吞吐', '尾延迟', '算术强度', '带宽受限', '算力受限', '拐点',
  '片上内存', '共享内存', '分块计算', '在线归一化', '因果注意力', '自回归', '位置编码', '旋转位置编码',
  '投机解码', '草稿模型', '接受率', '权重量化', '反量化', '激活值', '优化器状态', '梯度分片',
  '参数分片', '集合通信', '通信掩盖', '流水线气泡', '负载均衡', '专家并行', '张量并行', '数据并行',
  '上下文并行', '状态机', '断点续跑', '检查点', '预写日志', '幂等性', '工具网关', '结构化输出',
  '受限解码', '上下文编译', '混合记忆', '沙箱隔离', '暖池', '链路追踪', '评测门禁', '轨迹回放',
];

// Bilingual equivalence clusters so learners using either Chinese or English technical terminology get fair credit
const SYNONYM_CLUSTERS = [
  ['cow', 'copy-on-write', 'copy_on_write', '写时复制'],
  ['apc', 'prefix caching', 'prefix cache', '自动前缀缓存', '前缀缓存', '前缀复用'],
  ['kv cache', 'kv', '键值缓存'],
  ['pagedattention', 'paged attention', '分页注意力', '分页管理', '虚拟内存'],
  ['block_size', 'block size', '块大小', '页大小'],
  ['block_table', 'block table', '页表', '块表'],
  ['ref_count', 'refcount', '引用计数'],
  ['coalesced', '合并访存', '访存合并', '内存合并'],
  ['fragmentation', '内部碎片', '外部碎片', '显存碎片', '碎片'],
  ['preemption', '抢占', '换出', 'swap', 'recomputation', '重算'],
  ['roofline', '屋顶线', '算术强度', 'arithmetic intensity', '拐点', 'ridge'],
  ['memory-bound', 'memory bound', '访存受限', '带宽受限', '显存带宽瓶颈'],
  ['compute-bound', 'compute bound', '算力受限', '计算受限'],
  ['hbm', '显存带宽', '高带宽显存'],
  ['sram', 'shared memory', '共享内存', '片上内存', '片上缓存'],
  ['online softmax', '在线softmax', '分块softmax', 'tiling', '分块'],
  ['flashattention', 'flash attention', 'io感知', 'io-aware'],
  ['continuous batching', '连续批处理', '迭代级调度', 'iteration-level'],
  ['chunked prefill', '分块预填充', '分块prefill'],
  ['prefill', '预填充', '首字延迟', 'ttft'],
  ['decode', '解码', '吐字', 'tpot', 'itl'],
  ['speculative decoding', '投机解码', '草稿模型', 'draft', 'target'],
  ['quantization', '量化', 'w4a16', 'fp8', 'int4', 'int8', '反量化'],
  ['zero', 'zero-1', 'zero-2', 'zero-3', 'fsdp', '优化器状态', '梯度分片', '参数分片'],
  ['allreduce', 'ring-allreduce', 'reduce-scatter', 'all-gather', 'allgather', '集合通信'],
  ['moe', 'mixture of experts', '混合专家', '专家并行', 'all-to-all', '负载均衡'],
  ['fsm', '状态机', '有限状态机', '显式状态机'],
  ['durable', '断点续跑', 'checkpoint', '检查点', 'wal', '预写日志', '幂等', 'idempotent'],
  ['mcp', 'model context protocol', '工具协议', '工具网关'],
  ['sandbox', '沙箱', 'microvm', '容器隔离', 'cgroups', 'namespaces', 'seccomp'],
  ['otel', 'opentelemetry', 'trace', 'span', '可观测', '链路追踪'],
  ['causal attention', '因果注意力', '自回归', 'autoregressive'],
  ['rope', '旋转位置编码', '位置编码'],
  ['lru', '最近最少使用', '延迟淘汰', '惰性淘汰'],
  ['chained hash', '链式哈希', '前缀哈希', '哈希碰撞'],
  ['little', 'littles law', '排队论', '稳态并发'],
  ['pass^k', '连续成功率', '稳定性', 'eval', '评测门禁'],
];

const SYNONYM_INDEX = new Map();
for (const cluster of SYNONYM_CLUSTERS) {
  for (const term of cluster) {
    SYNONYM_INDEX.set(term.toLowerCase(), cluster);
  }
}

function esc(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function stripMarkdownNoise(text) {
  return String(text ?? '')
    .replace(/```[\s\S]*?```/g, ' ')
    .replace(/<[^>]+>/g, ' ')
    .replace(/\$\$([\s\S]*?)\$\$/g, ' $1 ')
    .replace(/\$([^$\n]+)\$/g, ' $1 ')
    .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
    .replace(/[>*#_~|]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

function normForMatch(text) {
  return String(text ?? '')
    .toLowerCase()
    .replace(/[“”"'`（）()【】\[\]《》<>，。、；：！？,.;:!?\-_/\\]+/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

function extractHanBigrams(text) {
  const hans = String(text ?? '').replace(/[^\u4e00-\u9fa5]/g, '');
  const set = new Set();
  for (let i = 0; i < hans.length - 1; i += 1) {
    set.add(hans.slice(i, i + 2));
  }
  return set;
}

function extractConceptsFromReference(referenceText, questionText = '') {
  const raw = String(referenceText ?? '');
  const cleanRef = stripMarkdownNoise(raw);
  const qNorm = normForMatch(stripMarkdownNoise(questionText));

  const scored = new Map(); // canonicalKey -> { label, score, isEn, priority }

  function addCandidate(label, weight, isEn = false) {
    const trimmed = String(label || '').trim();
    if (!trimmed) return;
    if (isEn) {
      if (trimmed.length < 2 || trimmed.length > 32) return;
      const lower = trimmed.toLowerCase();
      if (EN_STOPWORDS.has(lower)) return;
      if (/^\d+$/.test(lower)) return;
      const key = `en:${lower}`;
      const inQ = qNorm.includes(lower) ? 0.45 : 1;
      const prev = scored.get(key);
      const val = weight * inQ;
      if (!prev || val > prev.score) {
        scored.set(key, { label: trimmed, score: val, isEn: true });
      }
    } else {
      if (trimmed.length < 2 || trimmed.length > 8) return;
      if (ZH_STOPWORDS.has(trimmed)) return;
      const key = `zh:${trimmed}`;
      const inQ = qNorm.includes(trimmed) ? 0.4 : 1;
      const prev = scored.get(key);
      const val = weight * inQ;
      if (!prev || val > prev.score) {
        scored.set(key, { label: trimmed, score: val, isEn: false });
      }
    }
  }

  // 1. Harvest explicit markdown inline code and bold spans (high pedagogical signal!)
  for (const m of raw.matchAll(/`([^`\n]{2,32})`/g)) {
    const tok = m[1].trim();
    if (/^[A-Za-z0-9_.\-/+()=<> ]+$/.test(tok)) {
      addCandidate(tok, 3.2, true);
    } else if (/^[\u4e00-\u9fa5]{2,8}$/.test(tok)) {
      addCandidate(tok, 3.0, false);
    }
  }
  for (const m of raw.matchAll(/\*\*([^*\n]{2,24})\*\*/g)) {
    const span = m[1].trim();
    // Extract Chinese sub-concepts or English tokens inside bold
    const zhParts = span.match(/[\u4e00-\u9fa5]{2,6}/g) || [];
    for (const z of zhParts) {
      if (z.length <= 6 && !ZH_STOPWORDS.has(z)) addCandidate(z, 2.8, false);
    }
    const enParts = span.match(/[A-Za-z][A-Za-z0-9_\-/]{1,24}/g) || [];
    for (const e of enParts) addCandidate(e, 2.8, true);
  }

  // 2. Harvest known synonym-cluster terms & curated domain Chinese terms present in referenceText
  const refLower = cleanRef.toLowerCase();
  for (const cluster of SYNONYM_CLUSTERS) {
    for (const term of cluster) {
      if (refLower.includes(term.toLowerCase())) {
        const isEn = /^[a-z0-9_\-^ ]+$/i.test(term);
        addCandidate(term, 3.1, isEn);
      }
    }
  }
  for (const term of DOMAIN_ZH_TERMS) {
    if (cleanRef.includes(term)) {
      addCandidate(term, 3.0, false);
    }
  }

  // 3. Technical English identifiers & complexity/unit formulas (exclude stray 1-letter math indices like t-1, k_t)
  const enMatches = cleanRef.match(/\b(?:O\([^)]+\)|[A-Za-z][A-Za-z0-9_/-]{1,24})\b/g) || [];
  const enFreq = new Map();
  for (const tok of enMatches) {
    const lower = tok.toLowerCase();
    if (EN_STOPWORDS.has(lower)) continue;
    // Skip single-letter variable + punctuation like t-1, k_t, v_t, h_i, n-1
    if (/^[a-z][_\-/][a-z0-9]{1,2}$/i.test(tok)) continue;
    if (/^\d/.test(tok)) continue;
    // Skip plain short words unless known acronym / uppercase
    if (tok.length === 2 && tok === lower && !SYNONYM_INDEX.has(lower)) continue;
    enFreq.set(lower, (enFreq.get(lower) || 0) + 1);
    const hasUpperOrSym = /[A-Z0-9_\-/()]/.test(tok);
    addCandidate(tok, hasUpperOrSym ? 2.2 : 1.3, true);
  }

  const quantMatches =
    cleanRef.match(/\b\d+(?:\.\d+)?\s*(?:%|ms|us|ns|GB|GiB|MB|KB|TB|B|×|x|倍)\b/gi) || [];
  for (const qm of quantMatches) {
    addCandidate(qm.replace(/\s+/g, ''), 2.0, true);
  }

  // 4. Chinese technical phrase segmentation using ONLY unambiguous grammatical particles
  // (never split inside compound tech nouns like 前缀/向量/内存/上下文/复用)
  const zhDelimRe =
    /[的了在是和与或把被将对从为等就都也还只再又才但因故若如则即其该此这那每各很更最较太已正曾所之于由且而并以]+/g;
  const zhSpans = cleanRef.match(/[\u4e00-\u9fa5]{2,}/g) || [];
  const zhFreq = new Map();

  for (const span of zhSpans) {
    const pieces = span.split(zhDelimRe).filter((p) => p.length >= 2);
    for (const p of pieces) {
      if (ZH_STOPWORDS.has(p)) continue;
      if (p.length <= 4) {
        zhFreq.set(p, (zhFreq.get(p) || 0) + 1);
        addCandidate(p, p.length >= 3 ? 1.5 : 1.2, false);
      }
    }
  }

  // Boost repeated terms slightly
  for (const [k, item] of scored.entries()) {
    const freq = item.isEn
      ? enFreq.get(item.label.toLowerCase()) || 1
      : zhFreq.get(item.label) || 1;
    if (freq >= 2) item.score += Math.min(1.0, (freq - 1) * 0.35);
    scored.set(k, item);
  }

  // Sort by score descending and deduplicate substrings / same synonym cluster
  const ranked = [...scored.values()].sort((a, b) => b.score - a.score || b.label.length - a.label.length);
  const selected = [];
  const usedClusters = new Set();

  for (const cand of ranked) {
    if (selected.length >= 9) break;
    const low = cand.label.toLowerCase();
    const cluster = SYNONYM_INDEX.get(low);
    if (cluster && usedClusters.has(cluster)) continue;

    // Skip if already subsumed by or subsuming a chosen concept
    const redundant = selected.some((s) => {
      const sLow = s.label.toLowerCase();
      return sLow === low || sLow.includes(low) || low.includes(sLow);
    });
    if (redundant) continue;

    if (cluster) usedClusters.add(cluster);
    selected.push(cand);
  }

  return selected;
}

function matchConceptInAnswer(concept, answerRaw, answerNorm, answerBigrams) {
  const low = concept.label.toLowerCase();
  const compactAns = answerNorm.replace(/\s+/g, '');
  const compactConcept = normForMatch(concept.label).replace(/\s+/g, '');

  // 1. Direct normalized substring match
  if (compactConcept && compactAns.includes(compactConcept)) {
    return 1;
  }

  // 2. Bilingual synonym cluster match
  const cluster = SYNONYM_INDEX.get(low);
  if (cluster) {
    for (const syn of cluster) {
      const synCompact = normForMatch(syn).replace(/\s+/g, '');
      if (synCompact && compactAns.includes(synCompact)) {
        return 1;
      }
    }
  }

  // 3. Tokenized multi-word English match
  if (concept.isEn) {
    const parts = low.split(/[\s_\-/]+/).filter((w) => w.length >= 2 && !EN_STOPWORDS.has(w));
    if (parts.length >= 2 && parts.every((w) => answerRaw.toLowerCase().includes(w))) {
      return 0.9;
    }
    return 0;
  }

  // 4. Fuzzy Chinese bigram overlap for 3+ char technical phrases
  if (concept.label.length >= 3) {
    const cBigrams = extractHanBigrams(concept.label);
    if (cBigrams.size > 0) {
      let hit = 0;
      for (const bg of cBigrams) {
        if (answerBigrams.has(bg)) hit += 1;
      }
      const ratio = hit / cBigrams.size;
      if (ratio >= 0.65) return 0.8;
    }
  }

  return 0;
}

function generateSocraticFollowUps(missedConcepts, matchedConcepts, questionText) {
  const probes = [];
  if (missedConcepts.length >= 2) {
    probes.push(
      `你在回答中尚未展开「${missedConcepts[0]}」——请从底层硬件或系统机制出发补充：如果忽略了它，在真实生产负载下会触发怎样的性能退化或正确性事故？`
    );
    probes.push(
      `再补齐一环：请把「${missedConcepts[1]}」与你已经答出的要点串联起来，给出一个具体的边界条件或数量级估算。`
    );
  } else if (missedConcepts.length === 1) {
    probes.push(
      `你的主干逻辑已经很扎实，只漏掉了一个关键点「${missedConcepts[0]}」：它在这道题的系统权衡中扮演了什么角色？`
    );
    probes.push(
      `如果把负载规模放大 10×（或切换到多卡/高并发场景），你提到的机制中哪一个隐含前提会最先成为新瓶颈？`
    );
  } else if (matchedConcepts.length > 0) {
    probes.push(
      `核心要点已基本覆盖！再深挖一层：在真实线上集群中，你如何通过监控指标或 Profiler（如 nsys / ncu / OTel Trace）在 5 分钟内验证你刚才描述的现象？`
    );
    probes.push(
      `如果面试官进一步追问工程妥协：针对「${String(questionText || '本题').slice(0, 32)}…」，除了常规做法，还有哪些替代方案以及它们的代价边界？`
    );
  } else {
    probes.push(
      `先别急着看参考答案：试着从“数据流经过哪些存储/网络边界、谁是当前瓶颈”这两个维度拆解本题，写下你的第一性原理推断。`
    );
    probes.push(
      `如果给你一个极端的反例参数（如极小或极大值），系统行为会怎么崩坏？顺着反例往往能倒推出核心设计！`
    );
  }
  return probes;
}

/**
 * Deterministic zero-API closed-book Feynman rubric grader.
 */
export function gradeFeynmanOffline(questionText, referenceText, userAnswerText) {
  const qClean = stripMarkdownNoise(questionText);
  const refClean = stripMarkdownNoise(referenceText);
  const ansRaw = String(userAnswerText ?? '').trim();
  const ansClean = stripMarkdownNoise(ansRaw);

  const concepts = extractConceptsFromReference(referenceText, questionText);
  const allConceptLabels = concepts.map((c) => c.label);

  // Guard: empty or trivially short answer
  const meaningfulChars = ansClean.replace(/[\s\p{P}\p{S}]/gu, '');
  if (meaningfulChars.length < 6) {
    return {
      score: 0,
      passed: false,
      matchedConcepts: [],
      missedConcepts: allConceptLabels.slice(0, 8),
      followUps: generateSocraticFollowUps(allConceptLabels, [], qClean),
      summary: '作答内容过短，请先合上参考答案，用自己的话写出核心机制、公式或工程权衡后再评分。',
    };
  }

  const ansNorm = normForMatch(ansClean);
  const ansBigrams = extractHanBigrams(ansClean);
  const qBigrams = extractHanBigrams(qClean);
  const refBigrams = extractHanBigrams(refClean);

  // Check if learner mostly copy-pasted the question itself
  const ansEnTokens = new Set((ansNorm.match(/[a-z0-9_]{2,}/g) || []).filter((w) => !EN_STOPWORDS.has(w)));
  const qEnTokens = new Set((normForMatch(qClean).match(/[a-z0-9_]{2,}/g) || []).filter((w) => !EN_STOPWORDS.has(w)));
  let novelHanBigrams = 0;
  for (const bg of ansBigrams) {
    if (!qBigrams.has(bg)) novelHanBigrams += 1;
  }
  let novelEn = 0;
  for (const tok of ansEnTokens) {
    if (!qEnTokens.has(tok)) novelEn += 1;
  }
  const isQuestionEcho =
    qClean.length > 10 && novelHanBigrams < 4 && novelEn < 2;

  const matchedConcepts = [];
  const missedConcepts = [];
  let weightedHit = 0;
  let weightedTotal = 0;

  for (const c of concepts) {
    const w = Math.max(0.8, c.score);
    weightedTotal += w;
    const credit = matchConceptInAnswer(c, ansClean, ansNorm, ansBigrams);
    if (credit >= 0.75) {
      matchedConcepts.push(c.label);
      weightedHit += w * credit;
    } else {
      missedConcepts.push(c.label);
    }
  }

  const conceptRecall = weightedTotal > 0 ? weightedHit / weightedTotal : 0;

  // Novel reference bigram overlap (excluding question echo bigrams)
  let refNovelTotal = 0;
  let refNovelHit = 0;
  for (const bg of refBigrams) {
    if (qBigrams.has(bg)) continue;
    refNovelTotal += 1;
    if (ansBigrams.has(bg)) refNovelHit += 1;
  }
  const lexicalRecall = refNovelTotal > 0 ? Math.min(1, (refNovelHit / refNovelTotal) * 2.1) : conceptRecall;

  // Completeness bonus scaled strictly by concept recall so long off-topic answers cannot game the score
  const lengthRatio = Math.min(1, meaningfulChars.length / 45);
  const structureFactor = matchedConcepts.length >= 3 ? 1 : matchedConcepts.length / 3;
  const completenessScore = (0.5 * lengthRatio + 0.5 * structureFactor) * Math.min(1, conceptRecall * 1.4);

  let rawScore = conceptRecall * 76 + lexicalRecall * 14 + completenessScore * 10;
  if (isQuestionEcho) {
    rawScore = Math.min(rawScore, 15);
  }
  const score = Math.max(0, Math.min(100, Math.round(rawScore)));
  const passed = score >= 65;

  let summary;
  if (isQuestionEcho) {
    summary = '检测到回答几乎只是复述题干，尚未给出核心原理解释。请用自己的话说明底层机制与权衡。';
  } else if (score >= 85) {
    summary = `费曼输出非常出色（${score} 分）！你准确覆盖了 ${matchedConcepts.length}/${concepts.length} 个关键技术要点，逻辑完整且切中底层机制。`;
  } else if (passed) {
    summary = `闭卷过关（${score} 分）！已覆盖 ${matchedConcepts.length}/${concepts.length} 个核心要点；补强遗漏的 ${missedConcepts.length} 个细节即可达到面试满分水准。`;
  } else if (score >= 40) {
    summary = `已抓住部分直觉（${score} 分，覆盖 ${matchedConcepts.length}/${concepts.length} 个要点），但距离 65 分闭卷过关还缺少关键机制或定量依据。先看下方苏格拉底追问尝试补充！`;
  } else {
    summary = `当前回答与本题核心要点重合度较低（${score} 分，仅命中 ${matchedConcepts.length}/${concepts.length} 个要点）。建议先根据下方提示回想系统瓶颈，再核对参考要点。`;
  }

  return {
    score,
    passed,
    matchedConcepts,
    missedConcepts,
    followUps: generateSocraticFollowUps(missedConcepts, matchedConcepts, qClean),
    summary,
  };
}

export function buildSocraticPrompt(nodeTitle, questionText, referenceText, userAnswerText) {
  return [
    `你现在是一位严苛但循循善诱的资深 AI Infra / Agent Infra Staff Engineer 面试官，正在对我进行闭卷费曼检验。`,
    ``,
    `### 当前知识节点`,
    `${nodeTitle || 'AI x Agent Infra 节点'}`,
    ``,
    `### 闭卷考题`,
    `${stripMarkdownNoise(questionText)}`,
    ``,
    `### 课程参考要点（仅供你作为评分 Rubric，请勿一次性直接剧透全部答案）`,
    `${stripMarkdownNoise(referenceText)}`,
    ``,
    `### 我的闭卷口述/手写回答`,
    `${String(userAnswerText || '（我尚未作答，请先给我一个启发式引导问题）').trim()}`,
    ``,
    `### 请你按以下结构点评：`,
    `1. **百分制评分（0–100，≥65 过关）**与一句话结论；`,
    `2. **准确命中的底层直觉**（肯定我讲对的因果链）；`,
    `3. **概念误区或缺失环节**（精准指出漏掉的硬件/系统约束或定量数量级，不要直接替我背诵全文）；`,
    `4. **2 个尖锐的苏格拉底追问**（迫使我自己推导出缺失的那一环）。`,
  ].join('\n');
}

/* ============================================================================
 * AI Config Storage & OpenAI-Compatible Remote Grading Helper
 * ========================================================================== */

function readAiConfig() {
  if (typeof localStorage === 'undefined') return { baseUrl: '', apiKey: '', model: '' };
  try {
    const parsed = JSON.parse(localStorage.getItem(AI_CONFIG_KEY) || '{}');
    return {
      baseUrl: String(parsed.baseUrl || '').trim(),
      apiKey: String(parsed.apiKey || '').trim(),
      model: String(parsed.model || '').trim(),
    };
  } catch {
    return { baseUrl: '', apiKey: '', model: '' };
  }
}

function writeAiConfig(cfg) {
  if (typeof localStorage === 'undefined') return;
  localStorage.setItem(
    AI_CONFIG_KEY,
    JSON.stringify({
      baseUrl: String(cfg?.baseUrl || '').trim(),
      apiKey: String(cfg?.apiKey || '').trim(),
      model: String(cfg?.model || '').trim(),
    })
  );
}

async function callDirectOpenAiCompatible({ baseUrl, apiKey, model, nodeTitle, questionText, referenceText, userAnswerText }) {
  const endpoint = `${baseUrl.replace(/\/+$/, '')}/chat/completions`;
  const sysPrompt =
    '你是资深 AI Infra / Agent Infra 面试考官。请严格以 JSON 格式返回评分与苏格拉底追问，不要输出多余代码块外文字：{"score": 0-100整数, "passed": boolean, "summary": "简明中文点评", "matchedConcepts": ["命中点"], "missedConcepts": ["遗漏点"], "followUps": ["追问1", "追问2"]}';
  const userPrompt = buildSocraticPrompt(nodeTitle, questionText, referenceText, userAnswerText);

  const res = await fetch(endpoint, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${apiKey}`,
    },
    body: JSON.stringify({
      model: model || 'gpt-4o-mini',
      temperature: 0.2,
      messages: [
        { role: 'system', content: sysPrompt },
        { role: 'user', content: userPrompt },
      ],
    }),
  });

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data?.error?.message || data?.error || `AI 接口请求失败 (${res.status})`);
  }

  const content = String(data?.choices?.[0]?.message?.content || '').trim();
  // Try parsing structured JSON from model output
  const jsonMatch = content.match(/\{[\s\S]*\}/);
  if (jsonMatch) {
    try {
      const parsed = JSON.parse(jsonMatch[0]);
      const score = Math.max(0, Math.min(100, Math.round(Number(parsed.score) || 0)));
      return {
        score,
        passed: typeof parsed.passed === 'boolean' ? parsed.passed : score >= 65,
        summary: String(parsed.summary || content),
        matchedConcepts: Array.isArray(parsed.matchedConcepts) ? parsed.matchedConcepts.map(String) : [],
        missedConcepts: Array.isArray(parsed.missedConcepts) ? parsed.missedConcepts.map(String) : [],
        followUps: Array.isArray(parsed.followUps) ? parsed.followUps.map(String) : [],
        mode: 'ai',
      };
    } catch {
      // Fall through to plain text fallback
    }
  }

  const scoreMatch = content.match(/(\d{1,3})\s*(?:分|\/\s*100)/);
  const inferredScore = scoreMatch ? Math.min(100, Number(scoreMatch[1])) : 70;
  return {
    score: inferredScore,
    passed: inferredScore >= 65,
    summary: content || 'AI 考官已返回点评。',
    matchedConcepts: [],
    missedConcepts: [],
    followUps: [],
    mode: 'ai',
  };
}

/* ============================================================================
 * §7 Interactive Feynman Examiner Drawer Mount
 * ========================================================================== */

function ensureExaminerStyles() {
  if (typeof document === 'undefined') return;
  if (document.getElementById('studio-examiner-styles')) return;
  const style = document.createElement('style');
  style.id = 'studio-examiner-styles';
  style.textContent = `
    .feynman-drawer { margin: 10px 0 8px; border-radius: 12px; border: 1px solid var(--accent-border); background: var(--surface-subtle); overflow: hidden; box-shadow: var(--shadow-sm); }
    .feynman-head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px; padding: 9px 13px; background: var(--surface); border-bottom: 1px solid var(--border); }
    .feynman-head__left { display: flex; align-items: center; gap: 8px; cursor: pointer; user-select: none; }
    .feynman-title { font-size: 13px; font-weight: 700; color: var(--accent); }
    .feynman-badge { display: inline-flex; align-items: center; gap: 4px; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 650; }
    .feynman-badge--pass { background: var(--mastered-bg); border: 1px solid var(--mastered-border); color: var(--mastered); }
    .feynman-badge--todo { background: var(--accent-soft); border: 1px solid var(--accent-border); color: var(--accent); }

    .feynman-body { padding: 12px 14px; display: flex; flex-direction: column; gap: 10px; }
    .feynman-body[hidden] { display: none; }
    .feynman-textarea { width: 100%; min-height: 92px; resize: vertical; padding: 10px 12px; border-radius: 10px; border: 1px solid var(--border-strong); background: var(--surface); color: var(--ink); font-size: 13.5px; line-height: 1.65; }
    .feynman-textarea:focus { outline: 0; border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }

    .feynman-actions { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
    .feynman-config { padding: 11px 13px; border-radius: 10px; background: var(--surface); border: 1px solid var(--border); display: flex; flex-direction: column; gap: 8px; font-size: 12.5px; }
    .feynman-config[hidden] { display: none; }
    .feynman-config-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
    @media (max-width: 720px) { .feynman-config-grid { grid-template-columns: 1fr; } }
    .feynman-config input { width: 100%; padding: 6px 9px; border-radius: 8px; border: 1px solid var(--border); background: var(--surface-subtle); color: var(--ink); font-family: var(--mono); font-size: 12px; }

    .feynman-feedback { padding: 12px 14px; border-radius: 10px; border: 1px solid var(--border); background: var(--surface); display: flex; flex-direction: column; gap: 9px; font-size: 13px; }
    .feynman-feedback--pass { border-color: var(--mastered-border); background: var(--mastered-bg); }
    .feynman-feedback--warn { border-color: var(--learning-border); background: var(--learning-bg); }
    .feynman-score-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
    .feynman-score-num { font-family: var(--mono); font-size: 16px; font-weight: 700; }
    .feynman-chips { display: flex; flex-wrap: wrap; gap: 5px; }
    .feynman-chip { display: inline-flex; align-items: center; padding: 2px 8px; border-radius: 999px; font-size: 11.5px; font-family: var(--mono); }
    .feynman-chip--hit { background: var(--mastered-bg); border: 1px solid var(--mastered-border); color: var(--mastered); }
    .feynman-chip--miss { background: var(--surface); border: 1px solid var(--learning-border); color: var(--learning); }
    .feynman-probes { margin: 0; padding-left: 18px; display: flex; flex-direction: column; gap: 5px; color: var(--ink); }
  `;
  document.head.appendChild(style);
}

function extractQuestionStem(detailsEl) {
  let prev = detailsEl.previousElementSibling;
  while (prev && (prev.classList?.contains('feynman-drawer') || prev.tagName === 'DETAILS')) {
    prev = prev.previousElementSibling;
  }
  if (prev && prev.textContent?.trim()) {
    return prev.textContent.trim();
  }
  const parent = detailsEl.parentElement;
  if (parent) {
    const clone = parent.cloneNode(true);
    clone.querySelectorAll('details, .feynman-drawer').forEach((el) => el.remove());
    const txt = clone.textContent?.trim();
    if (txt) return txt;
  }
  return '请独立复述本题的核心机制与定量分析。';
}

function extractReferenceBody(detailsEl) {
  const clone = detailsEl.cloneNode(true);
  clone.querySelectorAll('summary, .quiz-pass-bar').forEach((el) => el.remove());
  return clone.textContent?.trim() || '';
}

async function copyTextToClipboard(text) {
  if (typeof navigator !== 'undefined' && navigator.clipboard?.writeText) {
    await navigator.clipboard.writeText(text);
    return true;
  }
  if (typeof document !== 'undefined') {
    const ta = document.createElement('textarea');
    ta.value = text;
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    const ok = document.execCommand('copy');
    ta.remove();
    return ok;
  }
  return false;
}

export function mountFeynmanExaminer(
  detailsEl,
  { nodeTitle = '', stageId = '', nodeId = '', quizIndex = 0, alreadyPassed = false, isStatic = false, onMarkPassed, onGradeRemote } = {}
) {
  if (!detailsEl || !detailsEl.parentNode || detailsEl.dataset.feynmanMounted === '1') return null;
  ensureExaminerStyles();
  detailsEl.dataset.feynmanMounted = '1';

  const questionText = extractQuestionStem(detailsEl);
  const referenceText = extractReferenceBody(detailsEl);

  const st = {
    open: false,
    showConfig: false,
    passed: Boolean(alreadyPassed),
    answer: '',
    busy: false,
    result: null,
    error: '',
    copied: false,
  };

  const drawer = document.createElement('div');
  drawer.className = 'feynman-drawer';
  drawer.dataset.quizIndex = String(quizIndex);
  detailsEl.parentNode.insertBefore(drawer, detailsEl);

  async function applyAutoPass(score, mode) {
    if (score < 65) return;
    st.passed = true;
    const cb = detailsEl.querySelector(`input[data-quiz-pass-idx="${quizIndex}"]`) || detailsEl.querySelector('input[type="checkbox"]');
    if (cb && !cb.checked) cb.checked = true;
    if (typeof onMarkPassed === 'function') {
      try {
        await onMarkPassed(quizIndex, true, { score, mode });
      } catch (err) {
        console.warn('onMarkPassed callback warning:', err);
      }
    }
  }

  function render() {
    const cfg = readAiConfig();
    const hasCustomAi = Boolean(cfg.baseUrl && cfg.apiKey);

    drawer.innerHTML = `
      <div class="feynman-head">
        <div class="feynman-head__left" data-feynman-toggle>
          <span class="feynman-title">🎓 闭卷费曼自测</span>
          <span class="feynman-badge ${st.passed ? 'feynman-badge--pass' : 'feynman-badge--todo'}">
            ${st.passed ? '✓ 已闭卷过关' : '先自己讲一遍再翻看参考要点'}
          </span>
        </div>
        <div style="display:flex;align-items:center;gap:6px;">
          <button type="button" class="btn btn--sm btn--ghost" data-feynman-cfg-btn title="配置自定义 OpenAI 兼容 API">
            ⚙ AI 考官${hasCustomAi ? ' (已配)' : ''}
          </button>
          <button type="button" class="btn btn--sm ${st.open ? '' : 'btn--primary'}" data-feynman-toggle>
            ${st.open ? '收起自测' : '开始闭卷作答'}
          </button>
        </div>
      </div>

      <div class="feynman-body" ${st.open ? '' : 'hidden'}>
        <div class="feynman-config" ${st.showConfig ? '' : 'hidden'}>
          <div style="font-weight:650;color:var(--ink);">自定义 OpenAI 兼容 AI 考官（仅保存在浏览器 localStorage，不上传第三方）</div>
          <div class="feynman-config-grid">
            <label>
              <div style="color:var(--ink-muted);margin-bottom:3px;">Base URL</div>
              <input type="text" data-cfg="baseUrl" value="${esc(cfg.baseUrl)}" placeholder="https://api.openai.com/v1" />
            </label>
            <label>
              <div style="color:var(--ink-muted);margin-bottom:3px;">API Key</div>
              <input type="password" data-cfg="apiKey" value="${esc(cfg.apiKey)}" placeholder="sk-..." />
            </label>
            <label>
              <div style="color:var(--ink-muted);margin-bottom:3px;">Model</div>
              <input type="text" data-cfg="model" value="${esc(cfg.model)}" placeholder="gpt-4o-mini / deepseek-chat" />
            </label>
          </div>
          <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;">
            <span style="font-size:11.5px;color:var(--ink-muted);">不配置 API 也可 100% 离线使用 Rubric 评分或一键复制追问 Prompt。</span>
            <div style="display:flex;gap:6px;">
              <button type="button" class="btn btn--sm btn--ghost" data-cfg-clear>清除</button>
              <button type="button" class="btn btn--sm btn--primary" data-cfg-save>保存配置</button>
            </div>
          </div>
        </div>

        <textarea
          class="feynman-textarea"
          data-feynman-input
          placeholder="合上参考要点，用自己的话讲清楚底层机制、关键公式与边界权衡（Ctrl+Enter 立即离线评分）..."
        >${esc(st.answer)}</textarea>

        <div class="feynman-actions">
          <button type="button" class="btn btn--sm btn--primary" data-feynman-offline ${st.busy ? 'disabled' : ''}>
            ⚡ 离线 Rubric 评分
          </button>
          <button type="button" class="btn btn--sm" data-feynman-ai ${st.busy ? 'disabled' : ''}>
            ${st.busy ? '⏳ AI 考官评阅中...' : '🤖 AI 苏格拉底深挖'}
          </button>
          <button type="button" class="btn btn--sm btn--ghost" data-feynman-copy>
            ${st.copied ? '✓ 已复制追问 Prompt' : '📋 复制追问 Prompt'}
          </button>
        </div>

        ${
          st.error
            ? `<div class="feynman-feedback" style="border-color:var(--danger);background:var(--danger-bg);color:var(--danger);">${esc(st.error)}</div>`
            : ''
        }

        ${
          st.result
            ? `
              <div class="feynman-feedback ${st.result.passed ? 'feynman-feedback--pass' : 'feynman-feedback--warn'}">
                <div class="feynman-score-row">
                  <strong>${st.result.mode === 'ai' ? '🤖 AI 苏格拉底考官点评' : '⚡ 离线 Rubric 概念覆盖评估'}</strong>
                  <span class="feynman-score-num" style="color:${st.result.passed ? 'var(--mastered)' : 'var(--learning)'};">
                    ${st.result.score} / 100 ${st.result.passed ? '· 过关 ✓' : '· 待补强'}
                  </span>
                </div>
                <div class="prog-bar"><div class="prog-bar__fill" style="width:${st.result.score}%"></div></div>
                <div style="color:var(--ink);white-space:pre-wrap;line-height:1.65;">${esc(st.result.summary)}</div>
                ${
                  st.result.matchedConcepts?.length
                    ? `
                      <div>
                        <div style="font-size:11.5px;color:var(--ink-muted);margin-bottom:4px;">已命中关键概念：</div>
                        <div class="feynman-chips">
                          ${st.result.matchedConcepts.map((c) => `<span class="feynman-chip feynman-chip--hit">✓ ${esc(c)}</span>`).join('')}
                        </div>
                      </div>
                    `
                    : ''
                }
                ${
                  st.result.missedConcepts?.length
                    ? `
                      <div>
                        <div style="font-size:11.5px;color:var(--ink-muted);margin-bottom:4px;">待补充要点：</div>
                        <div class="feynman-chips">
                          ${st.result.missedConcepts.map((c) => `<span class="feynman-chip feynman-chip--miss">○ ${esc(c)}</span>`).join('')}
                        </div>
                      </div>
                    `
                    : ''
                }
                ${
                  st.result.followUps?.length
                    ? `
                      <div>
                        <div style="font-size:11.5px;font-weight:700;color:var(--accent);margin-bottom:4px;">苏格拉底追问（试着继续在上方补充回答）：</div>
                        <ol class="feynman-probes">
                          ${st.result.followUps.map((q) => `<li>${esc(q)}</li>`).join('')}
                        </ol>
                      </div>
                    `
                    : ''
                }
              </div>
            `
            : ''
        }
      </div>
    `;

    // Event bindings
    drawer.querySelectorAll('[data-feynman-toggle]').forEach((el) => {
      el.addEventListener('click', () => {
        st.open = !st.open;
        render();
        if (st.open) drawer.querySelector('[data-feynman-input]')?.focus();
      });
    });

    drawer.querySelector('[data-feynman-cfg-btn]')?.addEventListener('click', () => {
      st.open = true;
      st.showConfig = !st.showConfig;
      render();
    });

    drawer.querySelector('[data-cfg-save]')?.addEventListener('click', () => {
      const baseUrl = drawer.querySelector('[data-cfg="baseUrl"]')?.value || '';
      const apiKey = drawer.querySelector('[data-cfg="apiKey"]')?.value || '';
      const model = drawer.querySelector('[data-cfg="model"]')?.value || '';
      writeAiConfig({ baseUrl, apiKey, model });
      st.showConfig = false;
      st.error = '';
      render();
    });

    drawer.querySelector('[data-cfg-clear]')?.addEventListener('click', () => {
      writeAiConfig({ baseUrl: '', apiKey: '', model: '' });
      render();
    });

    const ta = drawer.querySelector('[data-feynman-input]');
    ta?.addEventListener('input', (e) => {
      st.answer = e.target.value;
    });
    ta?.addEventListener('keydown', (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
        e.preventDefault();
        runOfflineGrade();
      }
    });

    drawer.querySelector('[data-feynman-offline]')?.addEventListener('click', runOfflineGrade);
    drawer.querySelector('[data-feynman-ai]')?.addEventListener('click', runAiGrade);
    drawer.querySelector('[data-feynman-copy]')?.addEventListener('click', async () => {
      const prompt = buildSocraticPrompt(nodeTitle, questionText, referenceText, st.answer);
      try {
        await copyTextToClipboard(prompt);
        st.copied = true;
        st.error = '';
        render();
        setTimeout(() => {
          st.copied = false;
          render();
        }, 2000);
      } catch {
        st.error = '复制失败，请手动复制或检查浏览器剪贴板权限。';
        render();
      }
    });
  }

  async function runOfflineGrade() {
    st.error = '';
    const res = gradeFeynmanOffline(questionText, referenceText, st.answer);
    st.result = { ...res, mode: 'offline' };
    if (res.passed) {
      await applyAutoPass(res.score, 'offline');
    }
    render();
  }

  async function runAiGrade() {
    st.error = '';
    if (!st.answer.trim()) {
      st.error = '请先输入你的闭卷回答，再让 AI 考官深度点评。';
      render();
      return;
    }

    const cfg = readAiConfig();
    const hasCustom = Boolean(cfg.baseUrl && cfg.apiKey);

    if (!hasCustom && (isStatic || typeof onGradeRemote !== 'function')) {
      st.showConfig = true;
      st.error = '尚未配置 AI 考官 API。请在上方填入 OpenAI 兼容接口（或先使用「⚡ 离线 Rubric 评分」/「📋 复制追问 Prompt」）。';
      render();
      return;
    }

    st.busy = true;
    render();
    try {
      let res;
      if (typeof onGradeRemote === 'function' && (!isStatic || !hasCustom)) {
        res = await onGradeRemote({
          nodeTitle,
          stageId,
          nodeId,
          quizIndex,
          questionText,
          referenceText,
          userAnswerText: st.answer,
          apiConfig: hasCustom ? cfg : null,
        });
      } else {
        res = await callDirectOpenAiCompatible({
          ...cfg,
          nodeTitle,
          questionText,
          referenceText,
          userAnswerText: st.answer,
        });
      }
      const score = Math.max(0, Math.min(100, Math.round(Number(res?.score) || 0)));
      const passed = typeof res?.passed === 'boolean' ? res.passed : score >= 65;
      st.result = {
        score,
        passed,
        summary: String(res?.summary || res?.feedback || '已完成 AI 苏格拉底评阅。'),
        matchedConcepts: Array.isArray(res?.matchedConcepts) ? res.matchedConcepts : [],
        missedConcepts: Array.isArray(res?.missedConcepts) ? res.missedConcepts : [],
        followUps: Array.isArray(res?.followUps) ? res.followUps : [],
        mode: 'ai',
      };
      if (passed) {
        await applyAutoPass(score, 'ai');
      }
    } catch (err) {
      st.error = `AI 考官调用失败：${err?.message || String(err)}（已保留你的回答，可随时改用离线 Rubric 评分）`;
    } finally {
      st.busy = false;
      render();
    }
  }

  render();
  return drawer;
}

/* ============================================================================
 * Browser Pyodide WASM Kata Runner (Lazy-loaded on demand)
 * ========================================================================== */

const GPU_OR_TORCH_IMPORT_RE =
  /(?:^|\n)\s*(?:import|from)\s+(?:torch|triton|cupy|cuda|vllm|flash_attn|flashinfer|bitsandbytes)\b/m;

function loadPyodideScriptOnce() {
  if (typeof window === 'undefined' || typeof document === 'undefined') {
    return Promise.reject(new Error('Pyodide 仅支持在浏览器环境中运行。'));
  }
  if (typeof window.loadPyodide === 'function') {
    return Promise.resolve();
  }
  return new Promise((resolve, reject) => {
    const existing = document.querySelector(`script[src="${PYODIDE_CDN_JS}"]`);
    if (existing) {
      existing.addEventListener('load', () => resolve(), { once: true });
      existing.addEventListener('error', () => reject(new Error('无法加载 Pyodide CDN 脚本')), { once: true });
      return;
    }
    const script = document.createElement('script');
    script.src = PYODIDE_CDN_JS;
    script.async = true;
    script.onload = () => resolve();
    script.onerror = () => reject(new Error('无法从 jsDelivr CDN 加载 Pyodide，请检查网络连接或使用本地 python scripts/run-labs.py'));
    document.head.appendChild(script);
  });
}

async function getStudioPyodide(onStatus) {
  if (typeof window === 'undefined') {
    throw new Error('Pyodide 仅支持在浏览器环境中运行。');
  }
  if (!window.__studioPyodide) {
    window.__studioPyodide = (async () => {
      onStatus?.('首次运行：正在加载浏览器 Pyodide WASM Python 运行时...');
      await loadPyodideScriptOnce();
      if (typeof window.loadPyodide !== 'function') {
        throw new Error('Pyodide 脚本已加载但未暴露 window.loadPyodide');
      }
      const pyodide = await window.loadPyodide({ indexURL: PYODIDE_INDEX_URL });
      onStatus?.('Pyodide WASM 运行时已就绪');
      return pyodide;
    })().catch((err) => {
      // Allow retry on transient network failure
      delete window.__studioPyodide;
      throw err;
    });
  }
  return window.__studioPyodide;
}

/**
 * Runs a pure-Python (or NumPy) exercise + unittest suite directly inside browser WASM via Pyodide.
 * Immediately short-circuits PyTorch/CUDA labs before downloading Pyodide.
 */
export async function runPyodideExercise({ exerciseCode = '', testCode = '', onStatus } = {}) {
  const combinedSource = `${exerciseCode}\n${testCode}`;
  if (GPU_OR_TORCH_IMPORT_RE.test(combinedSource)) {
    return {
      supported: false,
      reason: '该关卡依赖 PyTorch/CUDA，请在本地终端运行 python scripts/run-labs.py',
    };
  }

  if (typeof window === 'undefined' || typeof document === 'undefined') {
    return {
      supported: false,
      reason: '当前非浏览器环境，请在浏览器中点击运行或在本地终端运行 python scripts/run-labs.py',
    };
  }

  let pyodide;
  try {
    pyodide = await getStudioPyodide(onStatus);
  } catch (err) {
    return {
      supported: false,
      reason: `Pyodide WASM 加载失败：${err?.message || String(err)}`,
    };
  }

  // Load numpy lazily only if referenced by the lab
  if (/(?:^|\n)\s*(?:import|from)\s+numpy\b/m.test(combinedSource)) {
    onStatus?.('检测到 NumPy 依赖，正在加载 Pyodide numpy 包...');
    await pyodide.loadPackage('numpy');
  }

  onStatus?.('正在 WASM 沙箱中执行 unittest...');

  const sandboxDir = '/lab_sandbox';
  pyodide.FS.mkdirTree(sandboxDir);
  pyodide.FS.writeFile(`${sandboxDir}/exercise.py`, String(exerciseCode ?? ''), { encoding: 'utf8' });
  pyodide.FS.writeFile(`${sandboxDir}/test_correctness.py`, String(testCode ?? ''), { encoding: 'utf8' });

  const runnerPy = `
import contextlib
import io
import json
import os
import sys
import traceback
import unittest

sandbox_dir = "/lab_sandbox"
if sandbox_dir not in sys.path:
    sys.path.insert(0, sandbox_dir)

os.environ["LAB_TARGET"] = "exercise"

for mod_name in ("exercise", "test_correctness"):
    sys.modules.pop(mod_name, None)

buf = io.StringIO()
passed = 0
total = 0
failed = 0
ok = False

try:
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        loader = unittest.TestLoader()
        suite = loader.discover(sandbox_dir, pattern="test_correctness.py")
        runner = unittest.TextTestRunner(stream=buf, verbosity=2)
        result = runner.run(suite)
        total = result.testsRun
        failed = len(result.failures) + len(result.errors)
        skipped = len(result.skipped)
        passed = max(0, total - failed - skipped)
        ok = result.wasSuccessful() and total > 0
except Exception:
    traceback.print_exc(file=buf)
    total = max(1, total)
    failed = max(1, failed)
    passed = 0
    ok = False

output = buf.getvalue().strip()
todo_stub = "NotImplementedError" in output
if todo_stub:
    ok = False

json.dumps({
    "ok": bool(ok),
    "passed": int(passed),
    "total": int(total),
    "failed": int(failed),
    "todoStub": bool(todo_stub),
    "output": output,
})
`;

  const rawJson = await pyodide.runPythonAsync(runnerPy);
  const parsed = JSON.parse(String(rawJson || '{}'));
  onStatus?.(parsed.ok ? `✓ WASM 单测全部通过 (${parsed.passed}/${parsed.total})` : `测试结束 (${parsed.passed}/${parsed.total})`);

  return {
    supported: true,
    ok: Boolean(parsed.ok),
    passed: Number(parsed.passed) || 0,
    total: Number(parsed.total) || 0,
    failed: Number(parsed.failed) || 0,
    todoStub: Boolean(parsed.todoStub),
    output: String(parsed.output || ''),
  };
}
