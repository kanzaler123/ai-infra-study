/* Zero-dependency 18-Category Randomized Back-of-the-Envelope Quantitative Drill Machine
 * for AI x Agent Infra Study Studio 3.0
 */

function esc(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function pick(arr) {
  return arr[Math.floor(Math.random() * arr.length)];
}

function randFloat(min, max, decimals = 1) {
  const factor = 10 ** decimals;
  return Math.round((min + Math.random() * (max - min)) * factor) / factor;
}

function roundTo(val, digits = 2) {
  const f = 10 ** digits;
  return Math.round(val * f) / f;
}

function fmtNum(val) {
  if (!Number.isFinite(val)) return '—';
  if (Math.abs(val) >= 100 || Number.isInteger(val)) {
    return Number(val.toFixed(2)).toString();
  }
  return Number(val.toFixed(3)).toString();
}

function makeDrillId(categoryId) {
  return `drill-${categoryId}-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 6)}`;
}

export const DRILL_CATEGORIES = Object.freeze([
  Object.freeze({
    id: 'kv-memory',
    title: 'KV Cache 显存与并发上限',
    stageHint: '阶段 3 · KV Cache',
    stageId: '03-ai-infra-basics',
    nodeId: 'kv-cache-phases',
    unit: '条序列',
  }),
  Object.freeze({
    id: 'roofline-ridge',
    title: 'Roofline 算术强度拐点 AI*',
    stageHint: '阶段 3 · Roofline',
    stageId: '03-ai-infra-basics',
    nodeId: 'roofline-arithmetic',
    unit: 'FLOPs/Byte',
  }),
  Object.freeze({
    id: 'decode-speed-ceiling',
    title: '单流 Decode 带宽速度上限',
    stageHint: '阶段 3 · Decode 瓶颈',
    stageId: '03-ai-infra-basics',
    nodeId: 'kv-cache-phases',
    unit: 'tok/s',
  }),
  Object.freeze({
    id: 'littles-law',
    title: 'Little’s Law 稳态并发',
    stageHint: '阶段 3 · 连续批处理',
    stageId: '03-ai-infra-basics',
    nodeId: 'continuous-batching',
    unit: '条并发',
  }),
  Object.freeze({
    id: 'paged-waste',
    title: 'PagedAttention 内部碎片率',
    stageHint: '阶段 3 · PagedAttention',
    stageId: '03-ai-infra-basics',
    nodeId: 'paged-attention',
    unit: '%',
  }),
  Object.freeze({
    id: 'zero-memory',
    title: 'ZeRO 训练单卡静态显存',
    stageHint: '阶段 4 · 分布式显存',
    stageId: '04-ai-infra-advanced',
    nodeId: 'train-memory-zero',
    unit: 'GB',
  }),
  Object.freeze({
    id: 'ring-allreduce',
    title: 'Ring-AllReduce 通信耗时',
    stageHint: '阶段 4 · NCCL 集合通信',
    stageId: '04-ai-infra-advanced',
    nodeId: 'nccl-3d-parallel',
    unit: 'ms',
  }),
  Object.freeze({
    id: 'spec-decode-speedup',
    title: '投机解码期望加速比',
    stageHint: '阶段 4 · 投机解码',
    stageId: '04-ai-infra-advanced',
    nodeId: 'quant-spec-decode',
    unit: '×',
  }),
  Object.freeze({
    id: 'moe-expert-batch',
    title: 'MoE 单专家期望批量',
    stageHint: '阶段 4 · MoE 并行',
    stageId: '04-ai-infra-advanced',
    nodeId: 'moe-cp-scaling',
    unit: 'tokens/expert',
  }),
  Object.freeze({
    id: 'w4a16-crossover',
    title: 'W4A16 算力拐点 Batch',
    stageHint: '阶段 4 · 量化 Roofline',
    stageId: '04-ai-infra-advanced',
    nodeId: 'quant-spec-decode',
    unit: 'tokens',
  }),
  Object.freeze({
    id: 'agent-pass-k',
    title: 'Agent 连续稳定性 pass^k',
    stageHint: '阶段 2 · Agent Eval',
    stageId: '02-agent-infra-advanced',
    nodeId: 'eval-harness-ci',
    unit: '%',
  }),
  Object.freeze({
    id: 'prefix-cache-saving',
    title: 'Prefix Cache Prefill 节省率',
    stageHint: '阶段 5 · Agentic KV',
    stageId: '05-capstone-and-internship',
    nodeId: 'agentic-prefix-kv',
    unit: '%',
  }),
  Object.freeze({
    id: 'nvfp4-mxfp4-bpw',
    title: 'NVFP4 / MXFP4 微缩放权重显存与有效位宽',
    stageHint: '阶段 4 · Blackwell FP4',
    stageId: '04-ai-infra-advanced',
    nodeId: 'blackwell-cute-fp4',
    unit: 'GB',
  }),
  Object.freeze({
    id: 'fused-ce-vram',
    title: '大词表输出头 Fused Linear CE 峰值显存压缩',
    stageHint: '阶段 4 · Fused Linear CE',
    stageId: '04-ai-infra-advanced',
    nodeId: 'blackwell-cute-fp4',
    unit: 'GiB',
  }),
  Object.freeze({
    id: 'seq-packing-util',
    title: 'Sequence Packing 有效算力提升倍数',
    stageHint: '阶段 4 · 数据管线与 Packing',
    stageId: '04-ai-infra-advanced',
    nodeId: 'data-pipeline-stability',
    unit: '倍',
  }),
  Object.freeze({
    id: 'dualpipe-bubble',
    title: '1F1B vs DualPipe 流水线气泡率对比',
    stageHint: '阶段 4 · DualPipe 流水线',
    stageId: '04-ai-infra-advanced',
    nodeId: 'moe-cp-scaling',
    unit: '%',
  }),
  Object.freeze({
    id: 'warmpool-capacity',
    title: 'Agent 沙箱预热暖池稳态容量规划',
    stageHint: '阶段 2 · MicroVM 暖池',
    stageId: '02-agent-infra-advanced',
    nodeId: 'microvm-warmpool',
    unit: '个实例',
  }),
  Object.freeze({
    id: 'agent-quad-cost',
    title: '多轮 Agent 二次方 Token 消耗与 Prefix Cache 账单节省',
    stageHint: '阶段 1 · Agent 循环成本',
    stageId: '01-agent-infra-basics',
    nodeId: 'agent-loop-fsm',
    unit: '美元',
  }),
]);

const CATEGORY_MAP = new Map(DRILL_CATEGORIES.map((c) => [c.id, c]));

const GENERATORS = {
  'kv-memory': (meta) => {
    const layers = pick([28, 32, 40, 64, 80]);
    const nKv = pick([4, 8, 16]);
    const dHead = 128;
    const dtype = pick([
      { name: 'BF16', bytes: 2 },
      { name: 'FP8', bytes: 1 },
    ]);
    const seqLen = pick([2048, 4096, 8192, 16384, 32768]);
    const bytesPerToken = 2 * layers * nKv * dHead * dtype.bytes;
    const gbPerSeq = (bytesPerToken * seqLen) / 1e9;

    // Pick a realistic KV pool size that comfortably holds at least 3 sequences
    const candidatePools = [16, 24, 32, 40, 48, 60, 80, 120, 160].filter((p) => p / gbPerSeq >= 3);
    const kvPoolGB = candidatePools.length ? pick(candidatePools) : Math.ceil(gbPerSeq * 6);
    const exactMax = kvPoolGB / gbPerSeq;
    const expected = Math.floor(exactMax);

    return {
      id: makeDrillId(meta.id),
      categoryId: meta.id,
      title: meta.title,
      stageId: meta.stageId,
      nodeId: meta.nodeId,
      unit: meta.unit,
      tolerancePct: 5,
      expected,
      prompt: `某 GQA 大模型有 L = ${layers} 层，n_kv = ${nKv} 个 KV Head，d_head = ${dHead}，KV Cache 采用 ${dtype.name}（${dtype.bytes} Bytes/元素）存储。若当前可用于 KV Cache 的显存池为 ${kvPoolGB} GB（按 1 GB = 10⁹ Bytes 估算），每条请求固定长度 seq_len = ${seqLen} tokens，最多可同时容纳多少条并发序列（向下取整）？`,
      formulaHint:
        '单 Token KV 字节数 = 2 (K+V) × L × n_kv × d_head × dtype_bytes；单序列 KV (GB) = Bytes/Token × seq_len / 10⁹；最大并发 = floor(KV_Pool / 单序列 KV)。',
      stepsMarkdown: [
        `1. **单 Token KV 字节数**：$2 \\times ${layers} \\times ${nKv} \\times ${dHead} \\times ${dtype.bytes} = ${bytesPerToken.toLocaleString()}\\text{ Bytes/token}$ (${roundTo(bytesPerToken / 1024, 1)} KB)`,
        `2. **单条序列（${seqLen} tokens）KV 占用**：$${bytesPerToken.toLocaleString()} \\times ${seqLen} / 10^9 = ${roundTo(gbPerSeq, 4)}\\text{ GB}$`,
        `3. **最大并发序列数**：$\\lfloor ${kvPoolGB} / ${roundTo(gbPerSeq, 4)} \\rfloor = \\lfloor ${roundTo(exactMax, 2)} \\rfloor = \\mathbf{${expected}}$ 条序列`,
      ].join('\n'),
    };
  },

  'roofline-ridge': (meta) => {
    const profile = pick([
      { name: '消费级加速卡', peak: pick([165, 210, 330]), bw: pick([0.9, 1.01, 1.2]) },
      { name: 'A100 级别数据中心卡', peak: pick([312, 624]), bw: pick([1.56, 2.04]) },
      { name: 'H100 / H200 级别加速卡', peak: pick([989, 1979]), bw: pick([3.35, 4.8]) },
      { name: 'B200 级别加速卡', peak: pick([2250, 4500]), bw: pick([8.0]) },
    ]);
    const expected = roundTo(profile.peak / profile.bw, 2);

    return {
      id: makeDrillId(meta.id),
      categoryId: meta.id,
      title: meta.title,
      stageId: meta.stageId,
      nodeId: meta.nodeId,
      unit: meta.unit,
      tolerancePct: 5,
      expected,
      prompt: `某 ${profile.name} 在目标精度下的峰值 Tensor Core 算力为 π = ${profile.peak} TFLOPS，HBM 显存峰值带宽为 β = ${profile.bw} TB/s。计算该硬件的 Roofline 算术强度拐点 AI*（单位：FLOPs/Byte）。`,
      formulaHint: 'AI* = 峰值算力 π (TFLOPS) / 显存带宽 β (TB/s)（分子分母同为 10¹² 量级直接相除）。',
      stepsMarkdown: [
        `1. **统一量级**：$1\\text{ TFLOPS} = 10^{12}\\text{ FLOPs/s}$，$1\\text{ TB/s} = 10^{12}\\text{ Bytes/s}$，数量级刚好消去。`,
        `2. **计算拐点**：$AI^* = \\frac{${profile.peak}}{${profile.bw}} \\approx \\mathbf{${expected}}\\text{ FLOPs/Byte}$`,
        `3. **工程解读**：算子实际算术强度低于 ${expected} 时处于 Memory-bound（优化访存融合/量化/增大 Batch），高于 ${expected} 时进入 Compute-bound。`,
      ].join('\n'),
    };
  },

  'decode-speed-ceiling': (meta) => {
    const paramsB = pick([7, 14, 32, 70]);
    const quant = pick([
      { name: 'BF16', bytes: 2 },
      { name: 'FP8', bytes: 1 },
      { name: 'INT4 (W4A16)', bytes: 0.5 },
    ]);
    const weightGB = roundTo(paramsB * quant.bytes, 2);
    // Ensure realistic GPU(s) HBM bandwidth that fits the model
    const bwChoices = weightGB > 70 ? [4.8, 6.7, 8.0, 13.4] : [0.9, 1.01, 2.04, 3.35, 4.8];
    const hbmTBps = pick(bwChoices);
    const expected = roundTo((hbmTBps * 1000) / weightGB, 2);

    return {
      id: makeDrillId(meta.id),
      categoryId: meta.id,
      title: meta.title,
      stageId: meta.stageId,
      nodeId: meta.nodeId,
      unit: meta.unit,
      tolerancePct: 5,
      expected,
      prompt: `部署一个 ${paramsB}B Dense LLM，权重以 ${quant.name}（${quant.bytes} Bytes/参数）量化加载，运行在总聚合 HBM 带宽为 ${hbmTBps} TB/s 的 GPU 环境上。忽略短上下文 KV Cache 读取与通信开销，Batch=1 单流 Decode 的理论吞吐上限是多少（单位：tok/s）？`,
      formulaHint: '权重体积 M (GB) = 参数量 (B) × 每参数字节数；单流 Decode 速度上限 = (HBM_BW_TB/s × 1000) / M (GB)。',
      stepsMarkdown: [
        `1. **模型权重总字节数**：$${paramsB}\\text{B} \\times ${quant.bytes}\\text{ B/param} = ${weightGB}\\text{ GB}$`,
        `2. **HBM 带宽换算**：$${hbmTBps}\\text{ TB/s} = ${roundTo(hbmTBps * 1000, 1)}\\text{ GB/s}$`,
        `3. **单流理论吐字上限**：每生成 1 个 Token 必须从 HBM 完整读取 1 遍权重，$\\text{TPS}_{\\max} = \\frac{${roundTo(hbmTBps * 1000, 1)}}{${weightGB}} \\approx \\mathbf{${expected}}\\text{ tok/s}$`,
      ].join('\n'),
    };
  },

  'littles-law': (meta) => {
    const lambda = pick([4, 6, 8, 10, 12, 15, 20, 25, 30, 40]);
    const latencyW = randFloat(1.5, 12.0, 1);
    const expected = roundTo(lambda * latencyW, 2);

    return {
      id: makeDrillId(meta.id),
      categoryId: meta.id,
      title: meta.title,
      stageId: meta.stageId,
      nodeId: meta.nodeId,
      unit: meta.unit,
      tolerancePct: 5,
      expected,
      prompt: `某线上 LLM / Agent 推理网关的平均请求到达率为 λ = ${lambda} req/s，每条请求从入队到生成完最后一个 Token（含多步工具调用）的平均端到端驻留耗时为 W = ${latencyW} s。根据 Little’s Law，系统稳态时的平均在途并发请求数 L 是多少？`,
      formulaHint: 'Little’s Law：稳态平均并发数 L = 到达率 λ (req/s) × 平均系统驻留时间 W (s)。',
      stepsMarkdown: [
        `1. **套用 Little’s Law**：$L = \\lambda \\times W$`,
        `2. **代入计算**：$L = ${lambda}\\text{ req/s} \\times ${latencyW}\\text{ s} = \\mathbf{${expected}}$ 条并发请求`,
        `3. **容量规划意义**：KV Cache 显存池和调度器槽位至少需按稳态并发 ${expected} 的 1.5×–2× 预留突发缓冲。`,
      ].join('\n'),
    };
  },

  'paged-waste': (meta) => {
    const blockSize = pick([8, 16, 32, 64]);
    const meanSeqLen = pick([128, 192, 256, 384, 512, 768, 1024, 2048]);
    const expected = roundTo(((blockSize - 1) / (2 * meanSeqLen)) * 100, 2);

    return {
      id: makeDrillId(meta.id),
      categoryId: meta.id,
      title: meta.title,
      stageId: meta.stageId,
      nodeId: meta.nodeId,
      unit: meta.unit,
      tolerancePct: 5,
      expected,
      prompt: `在 PagedAttention 引擎中，配置物理块大小 block_size = ${blockSize} tokens，线上请求的平均序列长度为 S̄ = ${meanSeqLen} tokens（假设末块剩余空槽在 0 ~ block_size-1 间均匀分布）。估算期望的 KV 内部碎片浪费百分比（单位：%，仅填百分数数值）。`,
      formulaHint: '每条序列仅最后一个物理块存在未填满浪费，平均浪费 (B - 1) / 2 个槽位；碎片率 = (B - 1) / (2 × S̄) × 100%。',
      stepsMarkdown: [
        `1. **单序列期望浪费槽位**：$\\frac{B - 1}{2} = \\frac{${blockSize} - 1}{2} = ${(blockSize - 1) / 2}\\text{ tokens}$`,
        `2. **内部碎片占比**：$\\frac{${(blockSize - 1) / 2}}{${meanSeqLen}} \\times 100\\% \\approx \\mathbf{${expected}\\%}$`,
        `3. **对比直觉**：相比连续预分配动辄 50%–75% 的浪费，分页将碎片压低到个位数甚至 < 1%。`,
      ].join('\n'),
    };
  },

  'zero-memory': (meta) => {
    const psiB = pick([7, 13, 30, 70]);
    const zeroStage = pick([0, 1, 2, 3]);
    const dpN = pick([4, 8, 16, 64]);

    let bytesPerParam;
    let formulaDesc;
    if (zeroStage === 0) {
      bytesPerParam = 16;
      formulaDesc = '16Ψ（无分片：2Ψ 权重 + 2Ψ 梯度 + 12Ψ 优化器）';
    } else if (zeroStage === 1) {
      bytesPerParam = 4 + 12 / dpN;
      formulaDesc = `(2 + 2 + 12/${dpN})Ψ（仅分片 12Ψ 优化器状态）`;
    } else if (zeroStage === 2) {
      bytesPerParam = 2 + 14 / dpN;
      formulaDesc = `(2 + 14/${dpN})Ψ（分片 2Ψ 梯度 + 12Ψ 优化器状态）`;
    } else {
      bytesPerParam = 16 / dpN;
      formulaDesc = `(16/${dpN})Ψ（全分片权重 + 梯度 + 优化器状态）`;
    }

    const expected = roundTo(bytesPerParam * psiB, 2);

    return {
      id: makeDrillId(meta.id),
      categoryId: meta.id,
      title: meta.title,
      stageId: meta.stageId,
      nodeId: meta.nodeId,
      unit: meta.unit,
      tolerancePct: 5,
      expected,
      prompt: `使用混合精度（BF16 权重 2Ψ + BF16 梯度 2Ψ + FP32 AdamW 优化器主权重/一阶矩/二阶矩共 12Ψ = 16Ψ Bytes，按 1B × 1B = 1 GB 估算）训练一个 Ψ = ${psiB}B 参数模型。在数据并行度 DP = ${dpN} 路、启用 ZeRO-${zeroStage} 的条件下，单张 GPU 的静态显存占用是多少 GB（不含激活值）？`,
      formulaHint:
        'ZeRO-0: 16Ψ；ZeRO-1: (4 + 12/N)Ψ；ZeRO-2: (2 + 14/N)Ψ；ZeRO-3: (16/N)Ψ。',
      stepsMarkdown: [
        `1. **ZeRO-${zeroStage} 每参数单卡字节数**：${formulaDesc} $= ${roundTo(bytesPerParam, 4)}\\text{ B/param}$`,
        `2. **乘以参数量 Ψ = ${psiB}B**：$${roundTo(bytesPerParam, 4)} \\times ${psiB} = \\mathbf{${expected}}\\text{ GB}$`,
        `3. **工程提示**：实际训练总显存还需加上前向激活值（可用 Activation Checkpointing 压低）与临时通信 Buffer。`,
      ].join('\n'),
    };
  },

  'ring-allreduce': (meta) => {
    const sizeSpec = pick([
      { label: '250 MB', gb: 0.25 },
      { label: '500 MB', gb: 0.5 },
      { label: '1 GB', gb: 1.0 },
      { label: '2 GB', gb: 2.0 },
      { label: '4 GB', gb: 4.0 },
      { label: '8 GB', gb: 8.0 },
    ]);
    const worldSize = pick([4, 8, 16, 32, 64]);
    const bwGBps = pick([25, 50, 100, 200, 450]);
    const sec = (2 * ((worldSize - 1) / worldSize) * sizeSpec.gb) / bwGBps;
    const expected = roundTo(sec * 1000, 2);

    return {
      id: makeDrillId(meta.id),
      categoryId: meta.id,
      title: meta.title,
      stageId: meta.stageId,
      nodeId: meta.nodeId,
      unit: meta.unit,
      tolerancePct: 5,
      expected,
      prompt: `在 N = ${worldSize} 卡集群上执行一次张量大小为 M = ${sizeSpec.label}（按 1 GB = 1000 MB）的 Ring-AllReduce（Reduce-Scatter + All-Gather）。若单向环链路有效带宽为 BW = ${bwGBps} GB/s，忽略首包延迟 α，纯带宽项通信耗时是多少（单位：ms）？`,
      formulaHint: 'Ring-AllReduce 带宽项耗时 T = 2 × ((N - 1) / N) × (M / BW) × 1000 ms。',
      stepsMarkdown: [
        `1. **单卡总发送数据量（AlgoBW 因子）**：$2 \\times \\frac{N - 1}{N} \\times M = 2 \\times \\frac{${worldSize - 1}}{${worldSize}} \\times ${sizeSpec.gb}\\text{ GB} = ${roundTo(2 * ((worldSize - 1) / worldSize) * sizeSpec.gb, 4)}\\text{ GB}$`,
        `2. **除以单向链路带宽并转毫秒**：$T = \\frac{${roundTo(2 * ((worldSize - 1) / worldSize) * sizeSpec.gb, 4)}}{${bwGBps}} \\times 1000 \\approx \\mathbf{${expected}}\\text{ ms}$`,
        `3. **直觉洞察**：当 N 变大时 $\\frac{N-1}{N} \\to 1$，Ring-AllReduce 带宽耗时与卡数基本无关（但延迟项随 N 线性增长，超大集群会改用 Tree/NVLS）。`,
      ].join('\n'),
    };
  },

  'spec-decode-speedup': (meta) => {
    const alpha = pick([0.65, 0.7, 0.75, 0.8, 0.85, 0.9]);
    const gamma = pick([3, 4, 5, 6]);
    const costRatio = pick([0.03, 0.05, 0.08, 0.1, 0.12]);

    const expectedTokens = (1 - alpha ** (gamma + 1)) / (1 - alpha);
    const roundCost = gamma * costRatio + 1;
    const expected = roundTo(expectedTokens / roundCost, 2);

    return {
      id: makeDrillId(meta.id),
      categoryId: meta.id,
      title: meta.title,
      stageId: meta.stageId,
      nodeId: meta.nodeId,
      unit: meta.unit,
      tolerancePct: 5,
      expected,
      prompt: `在投机解码（Speculative Decoding）中，Draft 小模型每轮连续猜测 γ = ${gamma} 步，平均单 Token 接受概率为 α = ${alpha}，Draft 单步耗时与 Target 大模型单步耗时之比为 c = ${costRatio}（假设 Target 并行验证 γ+1 个 Token 的耗时仍约等于 1 次单步前向）。计算理论期望加速比（单位：×）。`,
      formulaHint:
        '每轮期望产出 Token 数 E[τ] = (1 - α^(γ+1)) / (1 - α)；每轮相对耗时 = γ × c + 1；加速比 = E[τ] / (γ × c + 1)。',
      stepsMarkdown: [
        `1. **每轮期望接受 Token 数（含验证修正的 +1 免费 Token）**：$E[\\tau] = \\frac{1 - ${alpha}^{${gamma + 1}}}{1 - ${alpha}} = \\frac{1 - ${roundTo(alpha ** (gamma + 1), 4)}}{${roundTo(1 - alpha, 2)}} \\approx ${roundTo(expectedTokens, 3)}\\text{ tokens}$`,
        `2. **每轮相对耗时**：$\\gamma c + 1 = ${gamma} \\times ${costRatio} + 1 = ${roundTo(roundCost, 3)}$`,
        `3. **理论期望加速比**：$\\text{Speedup} = \\frac{${roundTo(expectedTokens, 3)}}{${roundTo(roundCost, 3)}} \\approx \\mathbf{${expected}}\\times$`,
      ].join('\n'),
    };
  },

  'moe-expert-batch': (meta) => {
    const expertsE = pick([64, 128, 256]);
    const topK = pick([2, 4, 8]);
    const globalB = pick([128, 256, 512, 1024, 2048, 4096]);
    const expected = roundTo((globalB * topK) / expertsE, 2);

    return {
      id: makeDrillId(meta.id),
      categoryId: meta.id,
      title: meta.title,
      stageId: meta.stageId,
      nodeId: meta.nodeId,
      unit: meta.unit,
      tolerancePct: 5,
      expected,
      prompt: `某 MoE 模型共有 E = ${expertsE} 个路由专家，每个 Token 激活 Top-K = ${topK} 个专家。当前 Decode 全局并发批量为 B_global = ${globalB} tokens，假设 Router 负载均衡，平均每个专家分到的有效批量 B_expert 是多少（单位：tokens/expert）？`,
      formulaHint: '均衡路由下：B_expert = B_global × K / E。',
      stepsMarkdown: [
        `1. **总专家激活槽位数**：$B_{\\text{global}} \\times K = ${globalB} \\times ${topK} = ${globalB * topK}$`,
        `2. **均摊到 E = ${expertsE} 个专家**：$B_{\\text{expert}} = \\frac{${globalB * topK}}{${expertsE}} = \\mathbf{${expected}}\\text{ tokens/expert}$`,
        `3. **系统启示**：当 $B_{\\text{expert}}$ 远小于 GPU Roofline 拐点（~150–300）时，MoE FFN 仍严重 Memory-bound，必须通过大批量 DP+EP 聚合来喂饱 Tensor Core。`,
      ].join('\n'),
    };
  },

  'w4a16-crossover': (meta) => {
    const bBf16 = pick([120, 140, 160, 180, 200, 240, 260, 280, 296, 320]);
    const expected = roundTo(bBf16 / 4, 2);

    return {
      id: makeDrillId(meta.id),
      categoryId: meta.id,
      title: meta.title,
      stageId: meta.stageId,
      nodeId: meta.nodeId,
      unit: meta.unit,
      tolerancePct: 5,
      expected,
      prompt: `某 GPU 在 BF16 权重下，Linear 层从 Memory-bound 跨入 Compute-bound 的临界 Batch 大小为 B_BF16 = ${bBf16} tokens。现将权重量化为 W4A16（4-bit 权重、FP16/BF16 Tensor Core 计算），忽略反量化额外开销，W4A16 触及算力屋顶的临界 Batch B_W4 是多少（单位：tokens）？`,
      formulaHint: 'W4A16 将权重访存字节数压缩至 BF16 的 1/4，而 FP16 峰值算力不变，因此临界 Batch 缩为 B_W4 = B_BF16 / 4。',
      stepsMarkdown: [
        `1. **访存与算力变化**：BF16 权重 2 B/param → INT4 权重 0.5 B/param（访存降为 $1/4$），而计算仍走 FP16/BF16 Tensor Core（算力上限不变）。`,
        `2. **拐点批量计算**：$B_{\\text{W4}} = \\frac{B_{\\text{BF16}}}{4} = \\frac{${bBf16}}{4} = \\mathbf{${expected}}\\text{ tokens}$`,
        `3. **生产选型铁律**：Batch < ${expected} 时 W4A16 能享受最高近 4× 带宽提速；Batch > ${expected} 后进入 Compute-bound，W4A16 不再加速（甚至因反量化变慢），需转向 FP8 / W8A8 才能抬高算力屋顶！`,
      ].join('\n'),
    };
  },

  'agent-pass-k': (meta) => {
    const p = pick([0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95]);
    const k = pick([2, 3, 4, 5]);
    const expected = roundTo(p ** k * 100, 2);

    return {
      id: makeDrillId(meta.id),
      categoryId: meta.id,
      title: meta.title,
      stageId: meta.stageId,
      nodeId: meta.nodeId,
      unit: meta.unit,
      tolerancePct: 5,
      expected,
      prompt: `在 τ-bench 风格的可靠性评测中，某生产 Agent 单次独立执行某任务的成功率为 p = ${Math.round(p * 100)}%（即 ${p}）。要求连续 k = ${k} 次独立试跑全部成功，该任务的 pass^${k} 指标是多少（单位：%，仅填百分数数值）？`,
      formulaHint: '独立重复试验连续 k 次全成功的概率：pass^k = p^k × 100%。',
      stepsMarkdown: [
        `1. **独立事件连乘**：$\\text{pass}^{${k}} = ${p}^{${k}} = ${roundTo(p ** k, 4)}$`,
        `2. **转为百分比**：$${roundTo(p ** k, 4)} \\times 100\\% = \\mathbf{${expected}\\%}$`,
        `3. **工程警示**：即使单次看似很高的 ${Math.round(p * 100)}%，连续跑 ${k} 次全过也会指数衰减到 ${expected}%——这就是生产 Agent 必须靠确定性状态机、工具校验与 Eval CI 门禁兜底的根本原因。`,
      ].join('\n'),
    };
  },

  'prefix-cache-saving': (meta) => {
    const sysTokens = pick([2000, 4000, 6000, 8000, 12000]);
    const userTokens = pick([200, 400, 500, 800, 1000]);
    const turns = pick([4, 5, 6, 8, 10]);
    const hitRate = pick([0.8, 0.85, 0.9, 0.95, 1.0]);

    const totalPrefill = turns * (sysTokens + userTokens);
    const savedTokens = (turns - 1) * sysTokens * hitRate;
    const expected = roundTo((savedTokens / totalPrefill) * 100, 2);

    return {
      id: makeDrillId(meta.id),
      categoryId: meta.id,
      title: meta.title,
      stageId: meta.stageId,
      nodeId: meta.nodeId,
      unit: meta.unit,
      tolerancePct: 5,
      expected,
      prompt: `某多轮 Agent 会话共 T = ${turns} 轮请求：每轮均携带固定 System Prompt + Tool Schema（${sysTokens} tokens）以及本轮新增用户输入/工具输出（${userTokens} tokens，按每轮总输入 ${sysTokens + userTokens} tokens 计）。第 1 轮为冷启动全量 Prefill，后续 ${turns - 1} 轮中 System Prompt 的 Prefix Cache 命中率为 ${Math.round(hitRate * 100)}%（${hitRate}）。整个会话总共节省了百分之多少的 Prefill 计算 Token（单位：%，仅填百分数数值）？`,
      formulaHint:
        '无缓存总 Prefill = T × (S_sys + S_user)；节省 Token = (T - 1) × S_sys × hit_rate；节省率 = 节省 Token / 总 Prefill × 100%。',
      stepsMarkdown: [
        `1. **无 Prefix Cache 总 Prefill Token**：$${turns} \\times (${sysTokens} + ${userTokens}) = ${totalPrefill.toLocaleString()}\\text{ tokens}$`,
        `2. **后 ${turns - 1} 轮缓存命中节省的 Token**：$(${turns} - 1) \\times ${sysTokens} \\times ${hitRate} = ${roundTo(savedTokens, 1).toLocaleString()}\\text{ tokens}$`,
        `3. **Prefill 计算节省率**：$\\frac{${roundTo(savedTokens, 1)}}{${totalPrefill}} \\times 100\\% \\approx \\mathbf{${expected}\\%}$`,
      ].join('\n'),
    };
  },

  'nvfp4-mxfp4-bpw': (meta) => {
    const paramsB = pick([70, 120, 235, 405, 671]);
    const fmt = pick([
      {
        name: 'NVFP4（Blackwell E2M1 + FP8 E4M3 缩放）',
        shortName: 'NVFP4',
        k: 16,
        scaleDesc: '每 k = 16 个权重共享 1 个 8-bit FP8 E4M3 块级缩放因子',
      },
      {
        name: 'MXFP4（OCP E2M1 + E8M0 共享指数）',
        shortName: 'MXFP4',
        k: 32,
        scaleDesc: '每 k = 32 个权重共享 1 个 8-bit E8M0 共享指数',
      },
    ]);

    const bpw = 4 + 8 / fmt.k;
    const bytesPerParam = bpw / 8;
    const expected = roundTo(paramsB * bytesPerParam, 2);
    const bf16GB = paramsB * 2;
    const savedGB = roundTo(bf16GB - expected, 2);
    const savedPct = roundTo((savedGB / bf16GB) * 100, 1);
    const ratio = roundTo(16 / bpw, 2);

    return {
      id: makeDrillId(meta.id),
      categoryId: meta.id,
      title: meta.title,
      stageId: meta.stageId,
      nodeId: meta.nodeId,
      unit: meta.unit,
      tolerancePct: 5,
      expected,
      prompt: `部署一个 ${paramsB}B 参数大模型，权重采用 ${fmt.name} 微缩放格式量化（每权重 4 bit，${fmt.scaleDesc}，忽略可忽略的张量级 FP32 缩放开销）。按 1 GB = 10⁹ Bytes 估算，先求有效位宽（effective bpw），再计算全量模型权重总显存占用是多少 GB？`,
      formulaHint:
        '有效位宽 bpw = 4 + 8 / k (bit/param)；每参数字节数 = bpw / 8；总权重显存 (GB) = 参数量 (B) × (bpw / 8)。',
      stepsMarkdown: [
        `1. **有效位宽（effective bpw）**：$\\text{bpw} = 4 + \\frac{8}{${fmt.k}} = ${bpw}\\text{ bits/param}$（即 $${roundTo(bytesPerParam, 5)}\\text{ Bytes/param}$）`,
        `2. **${fmt.shortName} 总权重显存**：$${paramsB}\\text{B} \\times \\frac{${bpw}}{8} = \\mathbf{${expected}}\\text{ GB}$`,
        `3. **对比 BF16 节省**：BF16（16 bpw）需 ${bf16GB} GB，${fmt.shortName} 直接节省 ${savedGB} GB（压缩 ${ratio}×，显存降幅 ${savedPct}%），大幅减少推理所需 GPU 张数。`,
      ].join('\n'),
    };
  },

  'fused-ce-vram': (meta) => {
    const shape = pick([
      { B: 4, S: 2048 },
      { B: 4, S: 4096 },
      { B: 8, S: 4096 },
      { B: 8, S: 8192 },
    ]);
    const N = shape.B * shape.S;
    const V = pick([128256, 151936, 200000, 256000]);
    const chunkC = pick([1024, 2048, 4096].filter((c) => c <= N / 4));
    const GIB = 1024 ** 3;

    const naiveGiB = (2 * N * V * 4) / GIB;
    const chunkedGiB = (2 * chunkC * V * 4) / GIB;
    const savedGiB = naiveGiB - chunkedGiB;
    const expected = roundTo(savedGiB, 2);
    const savedPct = roundTo((1 - chunkC / N) * 100, 2);

    return {
      id: makeDrillId(meta.id),
      categoryId: meta.id,
      title: meta.title,
      stageId: meta.stageId,
      nodeId: meta.nodeId,
      unit: meta.unit,
      tolerancePct: 5,
      expected,
      prompt: `训练大词表 LLM（词表大小 V = ${V.toLocaleString()}），单卡单步有效 Token 数为 N = B × S = ${shape.B} × ${shape.S} = ${N.toLocaleString()}。朴素 PyTorch 输出头会同时在显存中物化 FP32 logits [N, V] 与反向梯度 dLogits [N, V]（各占 4 Bytes/元素）；改用按 C = ${chunkC} tokens 分块的 Fused Linear Cross-Entropy（如 Liger-Kernel / CCE）后，峰值仅驻留 [C, V] 的分块 logits 与梯度缓冲。按 1 GiB = 1024³ Bytes 计，Fused Linear CE 可节省多少 GiB 峰值显存？`,
      formulaHint:
        '朴素输出头峰值 = 2 × N × V × 4 / 1024³ (GiB)；分块峰值 = 2 × C × V × 4 / 1024³ (GiB)；节省显存 = 2 × (N - C) × V × 4 / 1024³ (GiB)。',
      stepsMarkdown: [
        `1. **朴素 FP32 [N, V] logits + dLogits 显存**：$2 \\times ${N.toLocaleString()} \\times ${V.toLocaleString()} \\times 4 / 1024^3 \\approx ${roundTo(naiveGiB, 2)}\\text{ GiB}$`,
        `2. **分块 C = ${chunkC} 的 Fused Linear CE 峰值显存**：$2 \\times ${chunkC.toLocaleString()} \\times ${V.toLocaleString()} \\times 4 / 1024^3 \\approx ${roundTo(chunkedGiB, 2)}\\text{ GiB}$`,
        `3. **净节省峰值显存**：$${roundTo(naiveGiB, 2)} - ${roundTo(chunkedGiB, 2)} \\approx \\mathbf{${expected}}\\text{ GiB}$（输出头显存压降 ${savedPct}%，是 128K+ 大词表训练防 OOM 的必选融合算子）。`,
      ].join('\n'),
    };
  },

  'seq-packing-util': (meta) => {
    const maxSeqLen = pick([4096, 8192, 16384, 32768]);
    const avgPool = {
      4096: [512, 640, 800, 1024, 1280],
      8192: [800, 1024, 1280, 1600, 2048],
      16384: [1024, 1600, 2048, 3200, 4096],
      32768: [2048, 3200, 4096, 6144, 8192],
    }[maxSeqLen];
    const avgDocLen = pick(avgPool);
    const fillEff = pick([0.94, 0.95, 0.96, 0.97, 0.98]);

    const padUtil = avgDocLen / maxSeqLen;
    const expected = roundTo(fillEff / padUtil, 2);

    return {
      id: makeDrillId(meta.id),
      categoryId: meta.id,
      title: meta.title,
      stageId: meta.stageId,
      nodeId: meta.nodeId,
      unit: meta.unit,
      tolerancePct: 5,
      expected,
      prompt: `在长上下文 SFT / 预训练管线中，模型上下文窗口为 max_seq_len = ${maxSeqLen} tokens，语料平均文档长度仅 L_avg = ${avgDocLen} tokens。朴素 Padding 方案每条样本只放 1 篇文档并补齐 <PAD> 至 ${maxSeqLen}；改用 Sequence Packing（多文档装箱 + 块对角因果掩码）后，平均装箱填充率达到 η = ${Math.round(fillEff * 100)}%（即 ${fillEff}）。忽略跨文档 Attention 二次项差异，Sequence Packing 相对朴素 Padding 的有效 Token 算力提升倍数是多少（单位：倍）？`,
      formulaHint:
        '朴素 Padding 有效占比 = L_avg / max_seq_len；Sequence Packing 有效占比 = η；提升倍数 = η / (L_avg / max_seq_len) = (η × max_seq_len) / L_avg。',
      stepsMarkdown: [
        `1. **朴素 Padding 有效算力占比**：$\\frac{${avgDocLen}}{${maxSeqLen}} \\approx ${roundTo(padUtil * 100, 2)}\\%$（其余 ${roundTo((1 - padUtil) * 100, 2)}% 算力全部浪费在无意义 <PAD> 上）`,
        `2. **有效算力提升倍数**：$\\text{Speedup} = \\frac{${fillEff} \\times ${maxSeqLen}}{${avgDocLen}} \\approx \\mathbf{${expected}}$ 倍`,
        `3. **正确性红线**：生产中启用 Sequence Packing 必须配套 FlashAttention varlen（\`cu_seqlens\`）块对角掩码并按文档重置 RoPE \`position_ids\`，防止跨文档注意力泄露。`,
      ].join('\n'),
    };
  },

  'dualpipe-bubble': (meta) => {
    const pp = pick([4, 8, 16]);
    const mPool = {
      4: [8, 12, 16, 24, 32],
      8: [16, 24, 32, 48, 64],
      16: [32, 48, 64, 96, 128],
    }[pp];
    const m = pick(mPool);
    const mode = pick(['1f1b', 'dualpipe']);

    const bubble1f1b = ((pp - 1) / (m + pp - 1)) * 100;
    const bubbleDual = ((pp / 2 - 1) / (m + pp / 2 - 1)) * 100;
    const expected = roundTo(mode === '1f1b' ? bubble1f1b : bubbleDual, 2);
    const otherVal = roundTo(mode === '1f1b' ? bubbleDual : bubble1f1b, 2);
    const savedPts = roundTo(bubble1f1b - bubbleDual, 2);

    const prompt =
      mode === '1f1b'
        ? `在流水线并行（Pipeline Parallelism）训练中，配置流水线阶段数 p = ${pp}，每个全局 Batch 拆分为 m = ${m} 个微批次（Microbatches）。在标准 1F1B 调度下（前反向耗时对称假设），流水线气泡率是多少（单位：%，仅填百分数数值）？`
        : `在流水线并行训练中，配置流水线阶段数 p = ${pp}，全局 Batch 拆分为 m = ${m} 个微批次。改用 DeepSeek-V3 风格的 DualPipe 双向流水线调度（两端同时馈入微批次、重叠前反向通信与计算，在对称单步耗时近似下等效空泡级数从 p-1 降至 p/2 - 1），估算 DualPipe 压缩后的流水线气泡率是多少（单位：%，仅填百分数数值）？`;

    const formulaHint =
      mode === '1f1b'
        ? '标准 1F1B 流水线气泡率 = (p - 1) / (m + p - 1) × 100%。'
        : 'DualPipe 双向流水线折减气泡率 = (p/2 - 1) / (m + p/2 - 1) × 100%（对比 1F1B 的 (p - 1) / (m + p - 1)）。';

    const stepsMarkdown =
      mode === '1f1b'
        ? [
            `1. **标准 1F1B 气泡公式**：$\\text{Bubble}_{\\text{1F1B}} = \\frac{p - 1}{m + p - 1} = \\frac{${pp - 1}}{${m} + ${pp - 1}} = \\frac{${pp - 1}}{${m + pp - 1}}$`,
            `2. **换算为百分比**：$${roundTo((pp - 1) / (m + pp - 1), 4)} \\times 100\\% \\approx \\mathbf{${expected}\\%}$`,
            `3. **对比 DualPipe 收益**：同等 (p=${pp}, m=${m}) 下，DualPipe 双向重叠可将气泡率压低至 ${otherVal}%（净降 ${savedPts} 个百分点），但代价是需维护双份流水线权重副本。`,
          ].join('\n')
        : [
            `1. **DualPipe 折减气泡公式**：有效空泡级数为 $p/2 - 1 = ${pp / 2 - 1}$，故 $\\text{Bubble}_{\\text{DualPipe}} = \\frac{${pp / 2 - 1}}{${m} + ${pp / 2 - 1}} = \\frac{${pp / 2 - 1}}{${m + pp / 2 - 1}}$`,
            `2. **换算为百分比**：$${roundTo((pp / 2 - 1) / (m + pp / 2 - 1), 4)} \\times 100\\% \\approx \\mathbf{${expected}\\%}$`,
            `3. **对比标准 1F1B**：标准 1F1B 气泡率为 ${otherVal}%，DualPipe 直接砍掉 ${savedPts} 个百分点的空泡浪费，同时隐藏了 MoE All-to-All 通信。`,
          ].join('\n');

    return {
      id: makeDrillId(meta.id),
      categoryId: meta.id,
      title: meta.title,
      stageId: meta.stageId,
      nodeId: meta.nodeId,
      unit: meta.unit,
      tolerancePct: 5,
      expected,
      prompt,
      formulaHint,
      stepsMarkdown,
    };
  },

  'warmpool-capacity': (meta) => {
    const lambda = pick([5, 8, 10, 12, 15, 20, 25, 30, 40]);
    const tBoot = pick([0.6, 0.8, 1.2, 1.5, 2.0, 2.5, 3.0, 4.0]);
    const alpha = pick([1.2, 1.25, 1.3, 1.5, 1.8, 2.0]);

    const steadyBurn = roundTo(lambda * tBoot, 4);
    const rawCapacity = roundTo(lambda * tBoot * alpha, 6);
    const expected = Math.ceil(rawCapacity);

    return {
      id: makeDrillId(meta.id),
      categoryId: meta.id,
      title: meta.title,
      stageId: meta.stageId,
      nodeId: meta.nodeId,
      unit: meta.unit,
      tolerancePct: 5,
      expected,
      prompt: `某 Agent 代码沙箱平台基于 Firecracker MicroVM 运行。业务高峰期新会话请求到达率 λ = ${lambda} req/s，单个新 VM 从冷启动/镜像挂载到就绪补池的补充耗时为 T_boot = ${tBoot} s。为吸收突发流量毛刺并将 P99 沙箱获取延迟稳定控制在 100ms 以内，需乘以安全冗余系数 α = ${alpha}。计算稳态下预热暖池的最小就绪实例数（向上取整，单位：个实例）？`,
      formulaHint:
        '补池时间窗口内消耗的实例数 = λ × T_boot；考虑安全冗余后最小暖池容量 = ceil(λ × T_boot × α)。',
      stepsMarkdown: [
        `1. **单次补池窗口的稳态消耗（Little’s Law）**：$\\lambda \\times T_{\\text{boot}} = ${lambda} \\times ${tBoot} = ${steadyBurn}$ 个实例`,
        `2. **乘以突发安全冗余系数 α = ${alpha}**：$${steadyBurn} \\times ${alpha} = ${roundTo(rawCapacity, 3)}$`,
        `3. **向上取整确定最小暖池容量**：$\\lceil ${roundTo(rawCapacity, 3)} \\rceil = \\mathbf{${expected}}$ 个实例（工程优化杠杆：引入 Firecracker 内存快照恢复将 $T_{\\text{boot}}$ 压降 5×–10×，可等比例削减空转暖池内存成本）。`,
      ].join('\n'),
    };
  },

  'agent-quad-cost': (meta) => {
    const L0 = pick([4000, 6000, 8000, 12000]);
    const deltaL = pick([1000, 1500, 2000, 3000]);
    const N = pick([15, 20, 25, 30, 40]);
    const pricePerM = pick([2.5, 3.0, 5.0]);
    const discount = pick([0.1, 0.2, 0.25]);

    const totalTokens = N * L0 + deltaL * ((N * (N - 1)) / 2);
    const newTokens = L0 + (N - 1) * deltaL;
    const cachedTokens = totalTokens - newTokens;
    const uncachedCost = (totalTokens / 1e6) * pricePerM;
    const effectiveTokens = newTokens + discount * cachedTokens;
    const effectiveCost = (effectiveTokens / 1e6) * pricePerM;
    const expected = roundTo(effectiveCost, 3);
    const savedCost = roundTo(uncachedCost - effectiveCost, 3);
    const savedPct = roundTo((1 - effectiveCost / uncachedCost) * 100, 1);

    return {
      id: makeDrillId(meta.id),
      categoryId: meta.id,
      title: meta.title,
      stageId: meta.stageId,
      nodeId: meta.nodeId,
      unit: meta.unit,
      tolerancePct: 5,
      expected,
      prompt: `某自主 Coding Agent 执行 N = ${N} 轮工具调用循环：第 1 轮输入固定前缀（System Prompt + Tool Schema + 任务说明）L_0 = ${L0.toLocaleString()} tokens，此后每轮平均净追加新上下文 ΔL = ${deltaL.toLocaleString()} tokens（第 t 轮总输入为 L_0 + (t-1)·ΔL）。模型未命中输入单价为 P = $${pricePerM}/1M tokens；开启 Prefix Caching 后，第 1 轮 L_0 与后续每轮新增 ΔL 按原价计费，此前全部历史前缀 100% 命中缓存并按折扣系数 d = ${discount}（即原价的 ${Math.round(discount * 100)}%）计费（忽略缓存写入附加费与输出费用）。该 ${N} 轮任务开启 Prefix Cache 后的有效输入总账单是多少美元？`,
      formulaHint:
        '总输入 Token T_total = N·L_0 + ΔL·N(N-1)/2；总新增未命中 T_new = L_0 + (N-1)·ΔL；缓存命中 T_cached = T_total - T_new；有效账单 = (T_new + d·T_cached) / 10⁶ × P。',
      stepsMarkdown: [
        `1. **无缓存二次方总输入 Token**：$T_{\\text{total}} = ${N} \\times ${L0.toLocaleString()} + ${deltaL.toLocaleString()} \\times \\frac{${N} \\times ${N - 1}}{2} = ${totalTokens.toLocaleString()}\\text{ tokens}$（${roundTo(totalTokens / 10000, 2)} 万 tokens，无缓存原价 ${roundTo(uncachedCost, 3)} 美元）`,
        `2. **拆解新增与前缀缓存命中 Token**：新增未命中 $T_{\\text{new}} = ${L0.toLocaleString()} + ${N - 1} \\times ${deltaL.toLocaleString()} = ${newTokens.toLocaleString()}$；缓存命中 $T_{\\text{cached}} = ${totalTokens.toLocaleString()} - ${newTokens.toLocaleString()} = ${cachedTokens.toLocaleString()}$`,
        `3. **Prefix Cache 折后输入账单**：$\\frac{${newTokens.toLocaleString()} + ${discount} \\times ${cachedTokens.toLocaleString()}}{10^6} \\times ${pricePerM} \\approx \\mathbf{${expected}}$ 美元（净省 ${savedCost} 美元 / ${savedPct}%！若中途变动 System Prompt 破坏前缀，账单会瞬间回弹至 ${roundTo(uncachedCost, 3)} 美元）。`,
      ].join('\n'),
    };
  },
};

export function generateDrill(categoryId = 'random') {
  const chosenId =
    !categoryId || categoryId === 'random' || !CATEGORY_MAP.has(categoryId)
      ? pick(DRILL_CATEGORIES).id
      : categoryId;
  const meta = CATEGORY_MAP.get(chosenId);
  return GENERATORS[chosenId](meta);
}

export function checkDrillAnswer(drill, userInputStr) {
  const raw = String(userInputStr ?? '').trim().replace(/,/g, '');
  const match = raw.match(/[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?/);
  if (!match) {
    return {
      correct: false,
      userVal: Number.NaN,
      relErrorPct: Number.POSITIVE_INFINITY,
      feedback: '请输入有效的数字（支持小数，无需填写单位）。',
    };
  }

  const userVal = Number(match[0]);
  if (!Number.isFinite(userVal)) {
    return {
      correct: false,
      userVal: Number.NaN,
      relErrorPct: Number.POSITIVE_INFINITY,
      feedback: '数值无效，请重新输入。',
    };
  }

  const expected = Number(drill?.expected);
  const tolerancePct = Number.isFinite(Number(drill?.tolerancePct)) ? Number(drill.tolerancePct) : 5;

  let relErrorPct;
  let correct;
  if (Math.abs(expected) < 1e-9) {
    const absErr = Math.abs(userVal - expected);
    correct = absErr <= 1e-4;
    relErrorPct = correct ? 0 : 100;
  } else {
    relErrorPct = (Math.abs(userVal - expected) / Math.abs(expected)) * 100;
    correct = relErrorPct <= tolerancePct + 1e-9;
  }

  const roundedErr = roundTo(relErrorPct, 2);
  let feedback;
  if (correct) {
    feedback =
      roundedErr <= 0.5
        ? `精准命中！参考答案 ${fmtNum(expected)} ${drill?.unit || ''}（误差 ${roundedErr}%）。`
        : `通过！你的估算 ${fmtNum(userVal)} 落在 ±${tolerancePct}% 工程容差内（参考答案 ${fmtNum(expected)} ${drill?.unit || ''}，相对误差 ${roundedErr}%）。`;
  } else {
    // Give smart unit-conversion diagnostics when ratio looks like a factor of 100 / 1000 / 1024
    const ratio = expected !== 0 ? Math.abs(userVal / expected) : 0;
    let unitHint = '';
    if (
      (ratio > 80 && ratio < 125) ||
      (ratio > 0.008 && ratio < 0.0125)
    ) {
      unitHint = '（提示：相差约 100×，请检查是否漏乘或重复乘了百分号 %！）';
    } else if (
      (ratio > 800 && ratio < 1250) ||
      (ratio > 0.0008 && ratio < 0.00125)
    ) {
      unitHint = '（提示：相差约 1000×，请检查 GB/TB 或 ms/s 单位换算！）';
    }
    feedback = `偏差较大（相对误差 ${roundedErr}%，超过 ±${tolerancePct}% 容差）。参考答案：${fmtNum(expected)} ${drill?.unit || ''}。${unitHint}`;
  }

  return {
    correct,
    userVal,
    relErrorPct: roundedErr,
    feedback,
  };
}

/* ============================================================================
 * Interactive Drill Arena UI
 * ========================================================================== */

function ensureDrillStyles() {
  if (typeof document === 'undefined') return;
  if (document.getElementById('studio-drills-styles')) return;
  const style = document.createElement('style');
  style.id = 'studio-drills-styles';
  style.textContent = `
    .drills-shell { display: flex; flex-direction: column; gap: 16px; }
    .drills-header { display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 12px; }
    .drills-kicker { font-family: var(--mono); font-size: 11px; font-weight: 700; letter-spacing: 0.06em; color: var(--accent); text-transform: uppercase; }
    .drills-heading { margin: 2px 0 4px; font-size: 20px; font-weight: 700; color: var(--ink); line-height: 1.3; }
    .drills-sub { margin: 0; font-size: 13px; color: var(--ink-secondary); }

    .drills-kpi-row { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; margin-top: 14px; }
    @media (max-width: 720px) { .drills-kpi-row { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
    .drills-kpi { padding: 11px 14px; border-radius: 12px; background: var(--surface); border: 1px solid var(--border); box-shadow: var(--shadow-sm); display: flex; flex-direction: column; gap: 3px; }
    .drills-kpi__label { font-size: 11.5px; color: var(--ink-muted); }
    .drills-kpi__val { font-family: var(--mono); font-size: 20px; font-weight: 700; color: var(--ink); }
    .drills-kpi__val--streak { color: var(--learning); }
    .drills-kpi__val--acc { color: var(--mastered); }

    .drills-pills { display: flex; flex-wrap: wrap; gap: 6px; }
    .drills-card { padding: 22px 24px; border-radius: 16px; background: var(--surface); border: 1px solid var(--border); box-shadow: var(--shadow-md); display: flex; flex-direction: column; gap: 15px; }
    .drills-card__head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px; padding-bottom: 10px; border-bottom: 1px solid var(--border); }
    .drills-badge { display: inline-flex; align-items: center; gap: 5px; padding: 3px 9px; border-radius: 999px; font-size: 11.5px; font-weight: 600; background: var(--accent-soft); border: 1px solid var(--accent-border); color: var(--accent); }
    .drills-prompt { font-size: 15.5px; font-weight: 550; line-height: 1.75; color: var(--ink); padding: 14px 16px; border-radius: 12px; background: var(--surface-subtle); border: 1px solid var(--border); }

    .drills-hint-box { padding: 10px 14px; border-radius: 10px; background: var(--learning-bg); border: 1px solid var(--learning-border); color: var(--ink); font-size: 13px; line-height: 1.6; }
    .drills-form { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; }
    .drills-input-wrap { display: inline-flex; align-items: center; gap: 8px; padding: 4px 10px; border-radius: 10px; border: 1.5px solid var(--border-strong); background: var(--surface); flex: 1; min-width: 220px; max-width: 360px; }
    .drills-input-wrap:focus-within { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
    .drills-input { border: 0; outline: 0; background: transparent; color: var(--ink); font-family: var(--mono); font-size: 16px; font-weight: 600; width: 100%; padding: 5px 2px; }
    .drills-unit { font-family: var(--mono); font-size: 12px; color: var(--ink-muted); white-space: nowrap; }

    .drills-result { padding: 14px 16px; border-radius: 12px; border: 1px solid var(--border); display: flex; flex-direction: column; gap: 10px; }
    .drills-result--ok { background: var(--mastered-bg); border-color: var(--mastered-border); }
    .drills-result--fail { background: var(--danger-bg); border-color: rgba(220, 38, 38, 0.35); }
    .drills-result__banner { font-size: 14px; font-weight: 700; color: var(--ink); }
    .drills-result--ok .drills-result__banner { color: var(--mastered); }
    .drills-result--fail .drills-result__banner { color: var(--danger); }

    .drills-steps { padding: 12px 14px; border-radius: 10px; background: var(--surface); border: 1px solid var(--border); font-size: 13.5px; line-height: 1.75; color: var(--ink); display: flex; flex-direction: column; gap: 6px; }
    .drills-steps code { font-family: var(--mono); font-size: 12.5px; padding: 1px 5px; border-radius: 5px; background: var(--surface-subtle); border: 1px solid var(--border); }
  `;
  document.head.appendChild(style);
}

function renderStepsHtml(stepsMarkdown) {
  const lines = String(stepsMarkdown || '').split('\n').filter(Boolean);
  return lines
    .map((line) => {
      // Strip LaTeX delimiters softly for clean readable zero-dep rendering while preserving safe text
      const cleaned = line
        .replace(/\\mathbf\{([^}]+)\}/g, '**$1**')
        .replace(/\\text\{([^}]+)\}/g, '$1')
        .replace(/\\times/g, '×')
        .replace(/\\approx/g, '≈')
        .replace(/\\to/g, '→')
        .replace(/\\lfloor/g, '⌊')
        .replace(/\\rfloor/g, '⌋')
        .replace(/\\lceil/g, '⌈')
        .replace(/\\rceil/g, '⌉')
        .replace(/\\lambda/g, 'λ')
        .replace(/\\alpha/g, 'α')
        .replace(/\\Delta/g, 'Δ')
        .replace(/\\eta/g, 'η')
        .replace(/\\cdot/g, '·')
        .replace(/\\frac\{([^}]+)\}\{([^}]+)\}/g, '($1) / ($2)')
        .replace(/\\%/g, '%')
        .replace(/\$/g, '');
      const safe = esc(cleaned)
        .replace(/\*\*([^*\n]+)\*\*/g, '<strong>$1</strong>')
        .replace(/`([^`\n]+)`/g, '<code>$1</code>');
      return `<div>${safe}</div>`;
    })
    .join('');
}

export function renderDrillsView(container, { stats = {}, onRecordResult, onJumpNode } = {}) {
  if (!container) return;
  ensureDrillStyles();

  const liveStats = {
    total: Number(stats?.total) || 0,
    correct: Number(stats?.correct) || 0,
    streak: Number(stats?.streak) || 0,
    bestStreak: Number(stats?.bestStreak) || 0,
    byCategory: stats?.byCategory && typeof stats.byCategory === 'object' ? { ...stats.byCategory } : {},
  };

  const ui = {
    selectedCategory: 'random',
    drill: generateDrill('random'),
    showHint: false,
    userInput: '',
    result: null,
  };

  function loadNextDrill(catId = ui.selectedCategory) {
    ui.selectedCategory = catId;
    ui.drill = generateDrill(catId);
    ui.showHint = false;
    ui.userInput = '';
    ui.result = null;
    render();
    const input = container.querySelector('[data-drill-input]');
    input?.focus();
  }

  function submitCurrent() {
    if (ui.result) {
      loadNextDrill(ui.selectedCategory);
      return;
    }
    const input = container.querySelector('[data-drill-input]');
    ui.userInput = input ? input.value : ui.userInput;
    const res = checkDrillAnswer(ui.drill, ui.userInput);
    if (!Number.isFinite(res.userVal)) {
      ui.result = { ...res, invalidInput: true };
      render();
      container.querySelector('[data-drill-input]')?.focus();
      return;
    }

    ui.result = res;
    liveStats.total += 1;
    if (res.correct) {
      liveStats.correct += 1;
      liveStats.streak += 1;
      liveStats.bestStreak = Math.max(liveStats.bestStreak, liveStats.streak);
    } else {
      liveStats.streak = 0;
    }
    const catKey = ui.drill.categoryId;
    const prevCat = liveStats.byCategory[catKey] || { total: 0, correct: 0 };
    liveStats.byCategory[catKey] = {
      total: prevCat.total + 1,
      correct: prevCat.correct + (res.correct ? 1 : 0),
    };

    if (typeof onRecordResult === 'function') {
      onRecordResult({
        drill: ui.drill,
        result: res,
        stats: structuredClone(liveStats),
      });
    }
    render();
  }

  function render() {
    const accPct = liveStats.total > 0 ? Math.round((liveStats.correct / liveStats.total) * 100) : null;
    const practicedCats = Object.keys(liveStats.byCategory).length;
    const catMeta = CATEGORY_MAP.get(ui.drill.categoryId);

    container.innerHTML = `
      <div class="drills-shell">
        <div class="widget-card">
          <div class="drills-header">
            <div>
              <span class="drills-kicker">QUANTITATIVE DRILL ARENA · ${DRILL_CATEGORIES.length} PARAMETRIC GENERATORS</span>
              <h2 class="drills-heading">AI × Agent Infra 定量估算肌肉训练场</h2>
              <p class="drills-sub">每次动态随机生成全新硬件/模型/负载参数，训练大厂面试与架构选型必备的 Back-of-the-Envelope 心算直觉（±5% 容差即过关）。</p>
            </div>
            <button type="button" class="btn btn--sm" data-drill-next>🎲 立即随机换题</button>
          </div>

          <div class="drills-kpi-row">
            <div class="drills-kpi">
              <span class="drills-kpi__label">当前连胜 (Streak)</span>
              <strong class="drills-kpi__val drills-kpi__val--streak">${liveStats.streak} 🔥</strong>
            </div>
            <div class="drills-kpi">
              <span class="drills-kpi__label">历史最高连胜</span>
              <strong class="drills-kpi__val">${liveStats.bestStreak}</strong>
            </div>
            <div class="drills-kpi">
              <span class="drills-kpi__label">累计正确率</span>
              <strong class="drills-kpi__val drills-kpi__val--acc">${accPct != null ? `${accPct}%` : '—'}</strong>
            </div>
            <div class="drills-kpi">
              <span class="drills-kpi__label">覆盖题型 / 累计作答</span>
              <strong class="drills-kpi__val">${practicedCats}/${DRILL_CATEGORIES.length} · ${liveStats.total} 题</strong>
            </div>
          </div>
        </div>

        <div class="drills-pills">
          <button type="button" class="widget-chip ${ui.selectedCategory === 'random' ? 'is-active' : ''}" data-drill-cat="random">
            🎲 随机全题库 (${DRILL_CATEGORIES.length})
          </button>
          ${DRILL_CATEGORIES.map((c) => {
            const st = liveStats.byCategory[c.id];
            const suffix = st ? ` (${st.correct}/${st.total})` : '';
            return `<button type="button" class="widget-chip widget-chip--sm ${ui.selectedCategory === c.id ? 'is-active' : ''}" data-drill-cat="${esc(c.id)}">${esc(c.title)}${esc(suffix)}</button>`;
          }).join('')}
        </div>

        <div class="drills-card">
          <div class="drills-card__head">
            <div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;">
              <span class="drills-badge">${esc(catMeta?.stageHint || ui.drill.stageId)}</span>
              <strong style="font-size:15px;color:var(--ink);">${esc(ui.drill.title)}</strong>
            </div>
            <div style="display:flex;align-items:center;gap:8px;">
              <button type="button" class="btn btn--sm btn--ghost" data-drill-toggle-hint>
                ${ui.showHint ? '隐藏公式提示' : '💡 显示公式提示'}
              </button>
              <button type="button" class="btn btn--sm btn--ghost" data-drill-jump data-stage-id="${esc(ui.drill.stageId)}" data-node-id="${esc(ui.drill.nodeId)}">
                跳回讲义节点 →
              </button>
            </div>
          </div>

          <div class="drills-prompt">${esc(ui.drill.prompt)}</div>

          ${
            ui.showHint
              ? `<div class="drills-hint-box"><strong>公式提示：</strong>${esc(ui.drill.formulaHint)}</div>`
              : ''
          }

          <form class="drills-form" data-drill-form>
            <div class="drills-input-wrap">
              <input
                type="text"
                inputmode="decimal"
                class="drills-input"
                data-drill-input
                value="${esc(ui.userInput)}"
                placeholder="输入估算数值..."
                autocomplete="off"
                ${ui.result && !ui.result.invalidInput ? 'readonly' : ''}
              />
              <span class="drills-unit">${esc(ui.drill.unit)}</span>
            </div>
            ${
              !ui.result || ui.result.invalidInput
                ? `<button type="submit" class="btn btn--primary">✓ 提交判分 (Enter)</button>`
                : `<button type="button" class="btn btn--primary" data-drill-next>下一题 →</button>`
            }
          </form>

          ${
            ui.result
              ? `
                <div class="drills-result ${ui.result.correct ? 'drills-result--ok' : 'drills-result--fail'}">
                  <div class="drills-result__banner">
                    ${ui.result.correct ? '✓ 估算过关！' : ui.result.invalidInput ? '⚠ 输入格式提示' : '✗ 尚未命中容差区间'}
                    — ${esc(ui.result.feedback)}
                  </div>
                  ${
                    !ui.result.invalidInput
                      ? `
                        <div class="drills-steps">
                          <div style="font-size:12px;font-weight:700;color:var(--ink-muted);text-transform:uppercase;letter-spacing:0.04em;">分步推导解析（Step-by-Step Derivation）</div>
                          ${renderStepsHtml(ui.drill.stepsMarkdown)}
                        </div>
                      `
                      : ''
                  }
                </div>
              `
              : ''
          }
        </div>
      </div>
    `;

    container.querySelectorAll('[data-drill-cat]').forEach((btn) => {
      btn.addEventListener('click', () => {
        loadNextDrill(btn.getAttribute('data-drill-cat') || 'random');
      });
    });

    container.querySelectorAll('[data-drill-next]').forEach((btn) => {
      btn.addEventListener('click', () => loadNextDrill(ui.selectedCategory));
    });

    container.querySelector('[data-drill-toggle-hint]')?.addEventListener('click', () => {
      ui.showHint = !ui.showHint;
      const input = container.querySelector('[data-drill-input]');
      if (input) ui.userInput = input.value;
      render();
    });

    container.querySelector('[data-drill-jump]')?.addEventListener('click', (e) => {
      const el = e.currentTarget;
      const stId = el.getAttribute('data-stage-id');
      const ndId = el.getAttribute('data-node-id');
      if (ndId) onJumpNode?.(stId, ndId);
    });

    container.querySelector('[data-drill-form]')?.addEventListener('submit', (e) => {
      e.preventDefault();
      submitCurrent();
    });

    const inputEl = container.querySelector('[data-drill-input]');
    inputEl?.addEventListener('input', (e) => {
      ui.userInput = e.target.value;
    });
  }

  render();
}
