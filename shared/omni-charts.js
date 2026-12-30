/* via54Helm Shared Chart, Ring, Donut & Theme Sync Utilities (Zero-CDN) */
export const esc = (s) =>
  String(s ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');

export const fmtNum = (n) => (n == null || isNaN(Number(n)) ? '0' : Number(n).toLocaleString('en-US'));

export function fmtDelta(val) {
  if (val == null || Number.isNaN(Number(val))) return null;
  const n = Number(val);
  const abs = Math.abs(n);
  const dir = n === 0 ? 'flat' : (n > 0 ? 'up' : 'down');
  const arrow = n > 0 ? '▲ ' : (n < 0 ? '▼ ' : '');
  let shortText;
  if (abs >= 1000) {
    const mult = (abs / 100).toFixed(abs >= 10000 ? 0 : 1);
    shortText = `${arrow}${mult}×`;
  } else if (abs >= 100) {
    shortText = `${arrow}${Math.round(abs)}%`;
  } else {
    shortText = `${arrow}${abs.toFixed(abs % 1 === 0 ? 0 : 1)}%`;
  }
  const exact = `${n > 0 ? '+' : ''}${n.toFixed(1)}%`;
  return { dir, text: shortText, exact };
}

export function exportJSON(filename, data) {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function renderSkeleton(el, rows = 3) {
  if (!el) return;
  el.innerHTML = Array.from({ length: rows }, (_, i) =>
    `<div class="skel" style="height:${i === 0 ? 22 : 15}px;width:${i === 0 ? '48%' : (92 - i * 8) + '%'};margin-bottom:9px;"></div>`
  ).join('');
}

export const USD_FX_RATE = 7.20;

export function currSymbol() {
  return isEn() ? '$' : '¥';
}

export function toDisplayMoney(rmb) {
  const n = Number(rmb || 0);
  return isEn() ? n / USD_FX_RATE : n;
}

export function fmtMoney(rmb, decimals = 0) {
  const v = toDisplayMoney(rmb);
  const num = decimals > 0 ? Number(v.toFixed(decimals)) : Math.round(v);
  return `${currSymbol()}${fmtNum(num)}`;
}

export function fmtAxisNum(n, prefix = '') {
  const v = Number(n || 0);
  const abs = Math.abs(v);
  if (isEn()) {
    if (abs >= 1e9) return `${prefix}${(v / 1e9).toFixed(1)}B`;
    if (abs >= 1e6) return `${prefix}${(v / 1e6).toFixed(1)}M`;
    if (abs >= 1e3) return `${prefix}${(v / 1e3).toFixed(abs >= 1e5 ? 0 : 1)}K`;
    return `${prefix}${Math.round(v)}`;
  }
  if (abs >= 1e8) return `${prefix}${(v / 1e8).toFixed(1)}亿`;
  if (abs >= 1e4) return `${prefix}${(v / 1e4).toFixed(abs >= 1e5 ? 0 : 1)}万`;
  if (abs >= 1e3) return `${prefix}${(v / 1e3).toFixed(1)}k`;
  return `${prefix}${Math.round(v)}`;
}

export function downloadCSV(filename, headers, rows) {
  const escCell = (v) => {
    const s = String(v ?? '').replace(/"/g, '""');
    return /[",\n\r]/.test(s) ? `"${s}"` : s;
  };
  const lines = [headers.map(escCell).join(','), ...rows.map((r) => r.map(escCell).join(','))];
  const blob = new Blob(['\uFEFF' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function getInitialBrandId() {
  try {
    const q = new URLSearchParams(window.location.search);
    const qb = (q.get('brand_id') || '').trim();
    if (qb) return qb;
    return (localStorage.getItem('v54_omni_brand') || 'all').trim() || 'all';
  } catch {
    return 'all';
  }
}

export function brandQuery(brandId, sep = '?') {
  const b = String(brandId || '').trim();
  if (!b || b === 'all') return '';
  return `${sep}brand_id=${encodeURIComponent(b)}`;
}

// --- Bilingual ZH / EN Runtime & Lossless Auto-i18n for Shell + All 7 Modules ---
const LANG_KEY = 'v54_helm_lang';
let _activeLangMem = '';

export function getHelmLang() {
  if (_activeLangMem) return _activeLangMem;
  try {
    const q = new URLSearchParams(window.location.search);
    const ql = (q.get('lang') || '').trim().toLowerCase();
    if (ql === 'en' || ql === 'en-us') {
      _activeLangMem = 'en';
      localStorage.setItem(LANG_KEY, 'en');
      return 'en';
    }
    if (ql === 'zh' || ql === 'zh-cn') {
      _activeLangMem = 'zh';
      localStorage.setItem(LANG_KEY, 'zh');
      return 'zh';
    }
    const h = window.location.hash || '';
    const hm = h.match(/(?:^|[#&])lang=(en|zh)/i);
    if (hm) {
      _activeLangMem = hm[1].toLowerCase();
      localStorage.setItem(LANG_KEY, _activeLangMem);
      return _activeLangMem;
    }
    const saved = (localStorage.getItem(LANG_KEY) || '').toLowerCase();
    _activeLangMem = saved.startsWith('en') ? 'en' : 'zh';
    return _activeLangMem;
  } catch {
    return 'zh';
  }
}

export function isEn() {
  return getHelmLang() === 'en';
}

export function tr(zh, en) {
  return isEn() ? en : zh;
}

const _origTextMap = new WeakMap();
const _origAttrMap = new WeakMap();
let _autoI18nObserver = null;
let _autoI18nApplying = false;

// Comprehensive longest-first ZH -> EN dictionary covering Shell + M1..M8 modules
const MODULE_ZH_EN = [
  ['公开 Demo 已对核心算法权重与校准台账启用商业知识产权保护（仍可在上方实时体验服务端 A/B 评分）。完整自托管调参请部署私有版本。', 'Core algorithmic weights & calibration ledger are protected commercial IP in Public Demo (live server-side A/B scoring remains active above). Deploy self-hosted for full tuning.'],
  ['实时对比两版标题与正文在 LCM 具身度、SPEACC、调节聚焦、真感力反 AI 腔与目标平台一手推荐机制下的表现', 'Live side-by-side scoring across 6D Media Psychology (LCM, SPEACC, Regulatory Fit, Anti-AI-Slop) and 14 first-party platform ranking engines'],
  ['按季度调研或实盘反馈动态微调反 AI 腔系数 λ_slop 与行业自定义模板禁用词，实时生效且支持一键回滚基线', 'Hot-calibrate anti-AI-slop λ_slop and vertical banned lexicons with SHA-256 versioning and instant baseline rollback'],
  ['传播心理学 6 维 × 2026 平台算法 · 文案 A/B 对照实验室', '6D Media Psychology × 2026 Platform Ranking · Copy A/B Showdown Lab'],
  ['在线热权重调参台（实时生成新 SHA-256 版本快照）', 'Live Hot-Weight Calibration Console (SHA-256 Snapshots)'],
  ['独立模块接入指南（HTTP REST & Streamable HTTP MCP）', 'Standalone Module Integration Guide (HTTP REST & Streamable HTTP MCP)'],
  ['独立模块接入指南（HTTP REST &amp; Streamable HTTP MCP）', 'Standalone Module Integration Guide (HTTP REST & Streamable HTTP MCP)'],
  ['点击上方「运行 A/B 实时 PK」记录对比实验', 'Click "Run Live A/B PK" above to record an experiment'],
  ['每次参数调整生成唯一 SHA-256 指纹，满足第三方可重算与审计要求', 'Every parameter update generates an auditable SHA-256 fingerprint'],
  ['每次对比自动沉淀至 SQLite，支持跨周期复盘文案优化增益', 'Experiments persist in SQLite for cross-cycle copy lift review'],
  ['L1 周更 · L2 月更 · L3 季更 · L4 半年心理校准', 'L1 Weekly · L2 Monthly · L3 Quarterly · L4 Semi-Annual Calibration'],
  ['四层更新节律与概念漂移熔断监控', '4-Tier Update Cadence & Concept Drift Guard'],
  ['14 大中外平台 2026 一手算法机制图谱', '14 Global & CN Platforms — 2026 First-Party Ranking Atlas'],
  ['MCG Core 独立算法引擎 (M8)', 'MCG Core Algorithm Engine (M8)'],
  ['14 平台算法与热调参', '14-Platform Atlas & Tuning'],
  ['四层节律与独立接入', '4-Tier Cadence & SDK'],
  ['多媒介差异化半衰期曲线', 'Multi-Media Citation Half-Life Curves'],
  ['热权重校准版本台账', 'Hot-Weight Calibration Ledger'],
  ['可脱离 Hub 单独运行', 'Runs Standalone Outside Hub'],
  ['方案 A（实测真感版）', 'Variant A (Empirical Human Copy)'],
  ['方案 B（常见 AI 模板吹捧版）', 'Variant B (Generic AI-Slop Copy)'],
  ['反 AI 腔惩罚系数', 'Anti-AI-Slop Penalty'],
  ['自定义行业模板/油腻词（逗号分隔）', 'Custom Banned / Cliché Terms (comma-separated)'],
  ['本次校准原因（写入审计台账）', 'Calibration Reason (written to audit log)'],
  ['保存热权重快照', 'Save Weight Snapshot'],
  ['恢复默认基线', 'Reset Baseline'],
  ['运行 A/B 实时 PK', 'Run Live A/B PK'],
  ['导出报告 JSON', 'Export Report JSON'],
  ['A/B 实验历史记录', 'A/B Experiment History'],
  ['传播心理学维度', 'Media Psychology Dimension'],
  ['官方论文 / 机制锚点', 'First-Party Paper / Mechanism'],
  ['2026 核心文章/推荐排序规则', '2026 Core Article & Ranking Rules'],
  ['2026 核心排序规则', '2026 Core Ranking Rule'],
  ['平台 / 文章形态', 'Platform / Article Format'],
  ['方案 A 平台文章规则', 'Variant A Article Rules'],
  ['方案 B 平台文章规则', 'Variant B Article Rules'],
  ['通用规则', 'General Rules'],
  ['独立站与知识库', 'Independent Site & KB'],
  ['国内社媒与图文 (8 平台)', 'China Social & Articles (8 Platforms)'],
  ['海外社媒与长文 (5 平台)', 'Global Social & Articles (5 Platforms)'],
  ['快手 (图文滑卡 OneRec-V2)', 'Kuaishou (Carousel Cards · OneRec-V2)'],
  ['TikTok (Photo Mode 图文滑卡 / Search SEO)', 'TikTok (Photo Mode Carousel / Search SEO)'],
  ['X / Twitter (Articles 长文 / Thread 75×)', 'X / Twitter (Articles / Thread 75x)'],
  ['Facebook (原生长帖 / Sends per Reach)', 'Facebook (Native Long Post / Sends per Reach)'],
  ['小红书 (图文笔记 CES / IDProxy)', 'Xiaohongshu (Graphic Notes · CES / IDProxy)'],
  ['抖音 (HLLM / 7d 收藏)', 'Douyin (HLLM / 7d Saves)'],
  ['微信视频号 (社交转发)', 'WeChat Channels (Social Shares)'],
  ['微信公众号 (完读/搜一搜)', 'WeChat OA (Read Completion / Search)'],
  ['B站 (专栏/硬核三连)', 'Bilibili (Columns / Deep Reviews)'],
  ['知乎 (盐值/知乎直答)', 'Zhihu (Authority / Zhida RAG)'],
  ['掘金 (技术长文/Benchmark)', 'Juejin (Tech Long-Form / Benchmark)'],
  ['YouTube (LRF 长期满意度)', 'YouTube (LRF Long-Term Satisfaction)'],
  ['Reddit (社区深度长帖 Anti-Shill)', 'Reddit (Long Posts · Anti-Shill)'],
  ['全量 14 平台文章/图文契合度对比（点击切换）', 'All 14 Platforms Article Fit (click to switch)'],
  ['2026 文章算法', '2026 Article Algo'],
  ['快手图文笔记 / 多卡滑卡长文', 'Kuaishou Multi-Card Note'],
  ['Photo Mode 图文滑卡 / Search SEO Caption', 'Photo Mode Carousel / Search SEO Caption'],
  ['X Articles 长文 / Threads 串推 (Link-in-Reply)', 'X Articles / Threads (Link-in-Reply)'],
  ['原生长帖 / 多图图文 / Group 深度帖 (Link-in-Comments)', 'Native Long Post / Group (Link-in-Comments)'],
  ['SSR 深度博客 / GEO 支柱页', 'SSR Deep Blog / GEO Pillar'],
  ['3:4 图文笔记 / 深度测评', '3:4 Graphic Note / Review'],
  ['抖音图文 / 短视频口播稿', 'Douyin Carousel / Script'],
  ['视频号图文 / 社交转发干货稿', 'Channels Graphic / Social Share'],
  ['公众号深度图文长文', 'WeChat OA Deep Article'],
  ['B站专栏长文 / 硬核测评稿', 'Bilibili Column / Review'],
  ['YouTube 深度口播稿 / 社区长帖', 'YouTube Script / Community Post'],
  ['知乎专业回答 / 专栏长文', 'Zhihu Expert Answer / Column'],
  ['掘金技术长文 / Benchmark 复盘', 'Juejin Benchmark Article'],
  ['Reddit 社区深度长帖 (Anti-Shill)', 'Reddit Long Post (Anti-Shill)'],
  ['主帖含外链强降权', 'Main-post external URL demotion'],
  ['主帖零外链 (规避外链降权)', 'Zero main-post URL (avoids demotion)'],
  ['Thread 1/N 或 X Articles 数据结构 (Bookmark Velocity)', '1/N Thread or X Articles data structure (Bookmark Velocity)'],
  ['缺少 1/N 串推或 X Articles 高密度数据清单', 'Missing 1/N Thread or X Articles data table'],
  ['深度回复链反问钩子 (Author-Reply 75×)', 'Reply-chain debate hook (Author-Reply 75x)'],
  ['缺少引发 75× 回复链的立场反问', 'Missing debate question for 75x reply chain'],
  ['主帖外链卡片强降权', 'Main-post link-card demotion'],
  ['主帖原生无外链卡片 (Link-in-Comments 合规)', 'Native post without link card (Link-in-Comments OK)'],
  ['Sends-per-Reach 转发与 >5 词长评钩子', 'Sends-per-Reach share & >5-word comment hook'],
  ['缺少私信转发或长句讨论钩子', 'Missing DM-share or long-comment prompt'],
  ['Meta Originality Score 原创实测加分', 'Meta Originality Score first-hand boost'],
  ['AI 模板腔触发 Originality Score 降权', 'AI-slop triggers Originality Score demotion'],
  ['原创细节偏薄 (建议补一手案例/数字)', 'Thin originality (add first-hand data)'],
  ['多卡滑卡结构 (≥3 卡完滑率)', 'Multi-card swipe structure (>=3 cards)'],
  ['多卡滑卡结构不足 (<3 段)', 'Insufficient swipe cards (<3 blocks)'],
  ['正文外链/微信硬导流降权', 'Body URL / WeChat hard-redirect penalty'],
  ['无正文外链/硬导流风险', 'Zero body URL / hard-redirect risk'],
  ['老铁真感口语与实测通过', 'Colloquial Real-Sense authenticity passed'],
  ['老铁真感口语度不足 (AI 腔/书面吹捧)', 'Weak colloquial Real-Sense (AI-slop / hype)'],
  ['老铁复访/收藏互动钩子', 'Core-fan save/comment CTA'],
  ['缺少结尾老铁互动/收藏口令', 'Missing closing save/comment CTA'],
  ['Photo Mode 滑卡分页结构 (2.9× 收藏)', 'Photo Mode carousel slides (2.9x saves)'],
  ['缺少 Photo Mode 分页滑卡结构', 'Missing Photo Mode slide segmentation'],
  ['Caption 裸露 URL 降权且不可点击', 'Raw URL in caption (unclickable & demoted)'],
  ['Caption 无裸链污染', 'Clean caption (zero raw URL)'],
  ['TikTok Search SEO 长尾词/标签锚定', 'TikTok Search SEO keyword & tag anchor'],
  ['TikTok Search SEO 标签与关键词偏薄', 'Thin TikTok Search SEO tags & keywords'],
  ['首图 3 秒反差/数字钩子', 'Slide-1 3s contrast/numeric hook'],
  ['首图 3 秒认知反差钩子偏弱', 'Weak Slide-1 3s contrast hook'],
  ['标题长度适配 3:4 卡片 (8–20 字)', 'Title fits 3:4 card (8-20 chars)'],
  ['小红书标题超出 20 字截断红线', 'Title exceeds 20-char XHS truncation limit'],
  ['正文含站外导流/外链易限流', 'Body off-platform redirect/URL risk'],
  ['活人感 + 收藏清单符合 CES 2026', 'Authentic tone + save checklist (CES 2026)'],
  ['疑似营销软文/空洞形容词 (Reddit 踩沉风险)', 'Promotional hype detected (Reddit downvote risk)'],
  ['去营销化真实社区语态通过', 'Anti-shill authentic community tone passed'],
  ['实测数据 + 开放讨论 (高 UGC 引用池)', 'Field benchmarks + open discussion (high UGC pool)'],
  ['结构化分段与一手量化数据锚点', 'Structured headings + first-party quant facts'],
  ['缺少结构化小标题/清单/对照表', 'Missing headings, checklists, or tables'],
  ['存在 AI 模板腔降权风险', 'AI-slop demotion risk detected'],
  ['A/B 心理与算法对比已完成', 'A/B psychology & ranking comparison complete'],
  ['via54-MCG Core v1.1 · 传播心理学 6 维 & 2026 平台算法契合度', 'via54-MCG Core v1.1 · 6D Psychology & 2026 Platform Ranking Fit'],
  ['via54-MCG Core v1.0 · 传播心理学 6 维 & 2026 平台算法契合度', 'via54-MCG Core v1.1 · 6D Psychology & 2026 Platform Ranking Fit'],
  ['融合 LCM 动词具身 · SPEACC · 调节聚焦 · ELM 路径 · 真感力反 AI 腔 与 14 平台一手推荐机制', 'Combines LCM Embodiment · SPEACC · Regulatory Fit · ELM Route · Anti-AI-Slop & 14 First-Party Ranking Engines'],
  ['14 平台原生排版与安全区预览', '14-Platform Native Layout & Safe-Zone Preview'],
  ['实时检测标题截断、封面比例与遮挡区', 'Real-time title truncation, cover ratio & UI safe-zone checks'],
  ['Google 搜索结果 (SERP) 实时预览', 'Live Google SERP Preview'],
  ['传播心理学 6 维神经认知雷达', '6D Media Psychology Neuro-Cognitive Radar'],
  ['落地页链接（自动附加 UTM）', 'Landing Page URL (auto-UTM)'],
  ['标签（逗号分隔）', 'Tags (comma-separated)'],
  ['正文（Markdown）', 'Body (Markdown)'],
  ['保存（自动快照）', 'Save (Snapshot)'],
  ['去多平台发布 →', 'Dispatch Multi-Platform →'],
  ['调节聚焦：自动识别品类', 'Regulatory Focus: Auto-Detect'],
  ['真感力通过：未检出高频 AI 模板词', 'Real-Sense Passed: Zero AI-Slop'],
  ['检出 AI 模板腔：', 'AI-Slop Detected: '],
  ['创作工坊 Studio', 'Composer Studio'],
  ['MCG 算法诊断', 'Run MCG Audit'],
  ['MCG 综合分', 'MCG Composite'],
  ['心理学 6 维', '6D Psychology'],
  ['2026 实证 GEO', '2026 Evidence GEO'],
  ['内容审批流：', 'Approval Flow: '],
  ['草稿 (draft)', 'Draft'],
  ['提交复核', 'Submit Review'],
  ['批准发布', 'Approve'],
  ['14 端变体', '14 Variants'],
  ['版本历史', 'Revisions'],
  ['导出 MD', 'Export MD'],
  ['合规/GEO', 'Preflight / GEO'],
  ['多卡图文预览', 'Multi-Card Note Preview'],
  ['首条评论放链接', 'Link-in-Comments'],
  ['首条回复放链接', 'Link-in-Reply'],
  ['X Thread 自动分条（主帖零外链）', 'X Thread Auto-Split (Zero Main-Post URL)'],
  ['正文含外链将触发 Meta 链接卡片降权 (-12)，下方已自动拆至首条评论', 'URL in main post triggers Meta link-card demotion (-12); moved to 1st comment below'],
  ['主帖零外链卡片（Link-in-Comments 合规）', 'Zero link card in main post (Link-in-Comments OK)'],
  ['掘金', 'Juejin'],
  ['标题', 'Title'],
  ['新建', 'New'],
  ['删除', 'Delete'],
  ['退回', 'Reject'],
  ['契合', 'Fit'],
  ['调节聚焦：自动识别', 'Regulatory Focus: Auto-Detect'],
  ['防御避害（医药/金融/大额B2B）', 'Prevention Focus (Pharma / Finance / B2B)'],
  ['促进趋利（新品/消费/出海）', 'Promotion Focus (DTC / Consumer / Export)'],
  ['双轨均衡', 'Dual-Track Balanced'],
  ['无 AI 模板腔', 'Zero AI-Slop'],
  ['胜出方案：', 'Winner: '],
  ['综合分差', 'Composite Δ'],
  ['平台契合', 'Platform Fit'],
  ['差值 (A−B)', 'Delta (A−B)'],
  ['方案 A vs 方案 B', 'Variant A vs Variant B'],
  ['方案 A', 'Variant A'],
  ['方案 B', 'Variant B'],
  ['标题 A', 'Title A'],
  ['正文 A', 'Body A'],
  ['标题 B', 'Title B'],
  ['正文 B', 'Body B'],
  ['得分对比', 'Score'],
  ['文案 A/B 实验室', 'Copy A/B Lab'],
  ['自定义禁用词', 'Custom Banned Terms'],
  ['SHA-256 指纹', 'SHA-256 Hash'],
  ['校准原因', 'Reason'],
  ['校准 ID', 'Cal ID'],
  ['归属团队', 'Platform Owner'],
  ['ELM 路径适配', 'ELM Route Fit'],
  ['LCM 动词具身度', 'LCM Linguistic Embodiment'],
  ['加工流畅与因果', 'Processing Fluency & Causality'],
  ['真感力 / 反 AI 腔', 'Real-Sense Authenticity / Anti-Slop'],
  ['调节聚焦匹配', 'Regulatory Focus Fit'],
  ['SPEACC 病毒激活', 'SPEACC Viral Activation'],
  ['防御避害', 'Prevention'],
  ['促进趋利', 'Promotion'],
  ['真感力：', 'Authenticity: '],
  ['ELM 路径', 'ELM Route'],
  ['半衰期', 'Half-Life'],
  ['生效中', 'Active'],
  ['历史快照', 'Archived'],
  ['标准词库', 'Standard Lexicon'],
  // M1 Composer / Studio
  ['创作工坊与 14 端真机预览', 'Content Studio & 14-End Preview'],
  ['创作与 14 端预览', 'Content Studio'],
  ['一键生成 14 端变体', 'Generate 14 Variants'],
  ['一键改写', 'Auto-Rewrite'],
  ['广告法与 GEO 自检', 'Compliance & GEO Check'],
  ['创意炼金', 'Creative Alchemy'],
  ['视觉提示词', 'Visual Prompts'],
  ['权威学术引证', 'Scholarly Citations'],
  ['保存母本', 'Save Master Copy'],
  ['发送至分发队列', 'Send to Dispatch Queue'],
  ['真机预览', 'Device Preview'],
  ['母本内容', 'Master Draft'],
  ['母本标题', 'Master Title'],
  ['母本正文', 'Master Body'],
  ['目标平台', 'Target Platform'],
  ['合规自检', 'Compliance Check'],
  ['品牌空间', 'Brand Space'],
  // M2 Dispatch
  ['多平台分发与排期队列', 'Multi-Platform Dispatch & Schedule'],
  ['分发队列', 'Dispatch Queue'],
  ['站点与电商店铺资产', 'Sites & E-Com Stores'],
  ['新建分发工单', 'New Dispatch Ticket'],
  ['L2 浏览器接力', 'L2 Browser Handoff'],
  ['L1 官方直发', 'L1 Official API'],
  ['排期日历', 'Schedule Calendar'],
  ['待人工确认', 'Pending Review'],
  ['已发布', 'Published'],
  ['全部站点', 'All Sites'],
  // M4 Pulse Analytics
  ['全域访客地图与 AI 爬虫', 'Visitors & AI Bots'],
  ['社媒互动与评论监测', 'Social Engagement'],
  ['全电商漏斗与 GMV', 'E-Com Funnel & GMV'],
  ['归因短链与二维码', 'Shortlinks & QR'],
  ['外挂密钥、Webhook 与埋点', 'Keys & Webhooks'],
  ['社媒自动采集与评论', 'Social Auto-Sync'],
  ['访客地图与 AI 爬虫', 'Visitors & AI Bots'],
  ['真实访客', 'Human Visits'],
  ['独立访客', 'Unique Visitors'],
  ['独立 IP', 'Unique IPs'],
  ['住宅 IP', 'Residential IP'],
  ['机房 IP', 'Datacenter IP'],
  ['住宅/机房 IP', 'Residential / DC IP'],
  ['AI 爬虫排行', 'Top AI Crawlers'],
  ['AI 爬虫抓取', 'AI Bot Crawls'],
  ['AI 爬虫', 'AI Crawlers'],
  ['生成短链', 'Create Shortlink'],
  ['短链跳转', 'Shortlink Redirects'],
  ['立即采集', 'Poll Now'],
  ['全电商平台', 'All E-Com Channels'],
  ['成交订单', 'Orders'],
  ['监控商详', 'Tracked SKUs'],
  ['加购转化', 'Add-to-Cart'],
  // M5 GEO Lab
  ['网页 SEO/GEO 与 SERP', 'Web SEO & SERP'],
  ['38-Bot AI 爬虫矩阵', '38-Bot AI Matrix'],
  ['26 引擎 AI 引用与衰减', '26-Engine Citations'],
  ['AutoGEO 结构化改写', 'AutoGEO Rewriter'],
  ['商详 SEO/GEO 与 AI 雷达', 'Product SEO & GEO'],
  ['竞品 AI 声量雷达', 'Competitor AI Radar'],
  ['一键实网探测', 'Run Live Probe'],
  ['开始体检', 'Run Audit'],
  ['开始改写', 'Run Rewrite'],
  ['生成 JSON-LD', 'Generate JSON-LD'],
  ['引用确认', 'Verified Citations'],
  ['11 天衰减告警', '11-Day Decay Alerts'],
  ['双周刷新提醒', 'Bi-Weekly Refresh Alerts'],
  ['品牌词引用', 'Brand Citation'],
  ['非品牌词', 'Non-Brand'],
  // M6 Leads Bridge
  ['全渠道线索与成交管理', 'Omni-Channel Leads & Deals CRM'],
  ['高意向线索收件箱', 'HOT Leads Inbox'],
  ['全部客户与成交管理', 'All Leads & Deals'],
  ['新建线索', 'New Lead'],
  ['标记成交', 'Mark Converted'],
  ['高意向', 'HOT'],
  ['中意向', 'WARM'],
  ['待跟进', 'Pending'],
  ['已成交', 'Converted'],
  ['归因成交额', 'Attributed Revenue'],
  ['线索来源', 'Lead Source'],
  // M7 SocialROI Pro Bridge
  ['ROI 预算与实盘精算', 'ROI & Waterfall'],
  ['开始测算', 'Run Simulation'],
  ['只读精算', 'Read-Only Simulation'],
  ['口袋瀑布', 'Pocket Waterfall'],
  ['30 天搜索溢出', '30-Day Search Spillover'],
  ['预算金额', 'Campaign Budget'],
  // Common UI terms & brands
  ['Acme Health 国内医药+O2O（示例）', 'Acme Health CN Pharma+O2O (Demo)'],
  ['via54Lab 真实自营（Live 实时抓取）', 'via54Lab Live Telemetry (Auto-Crawled)'],
  ['NovaEV 全球出海（示例）', 'NovaEV Global Export (Demo)'],
  ['Crest Wealth 投顾合规（示例）', 'Crest Wealth Advisory (Demo)'],
  ['Lumina 消费电子国内（示例）', 'Lumina Consumer Tech CN (Demo)'],
  ['ApexEquip 工业设备出海（示例）', 'ApexEquip Industrial B2B (Demo)'],
  ['全部品牌空间', 'All Brands'],
  ['全部品牌', 'All Brands'],
  ['全部渠道', 'All Channels'],
  ['全部平台', 'All Platforms'],
  ['小红书', 'Xiaohongshu'],
  ['微信公众号', 'WeChat OA'],
  ['微信视频号', 'WeChat Channels'],
  ['抖音', 'Douyin'],
  ['快手', 'Kuaishou'],
  ['B站', 'Bilibili'],
  ['知乎', 'Zhihu'],
  ['微博', 'Weibo'],
  ['独立站', 'Independent Site'],
  ['官网', 'Official Site'],
  ['天猫', 'Tmall'],
  ['京东', 'JD.com'],
  ['拼多多', 'Pinduoduo'],
  ['抖店', 'Douyin Shop'],
  ['美团买药', 'Meituan Health'],
  ['饿了么买药', 'Ele.me Health'],
  ['导出 CSV', 'Export CSV'],
  ['导出 JSON', 'Export JSON'],
  ['立即执行', 'Run Now'],
  ['加载中…', 'Loading…'],
  ['加载中', 'Loading'],
  ['暂无数据', 'No data'],
  ['平台', 'Platform'],
  ['时间', 'Time'],
  ['状态', 'Status'],
  ['操作', 'Action'],
  ['胜出', 'Winner'],
  ['刷新', 'Refresh'],
  ['保存', 'Save'],
  ['取消', 'Cancel'],
  ['关闭', 'Close'],
  ['搜索', 'Search'],
  ['筛选', 'Filter'],
  ['全部', 'All'],
  ['曝光', 'Views'],
  ['点赞', 'Likes'],
  ['评论', 'Comments'],
  ['收藏', 'Saves'],
  ['转发', 'Shares'],
  ['访客', 'Visits'],
  ['线索', 'Leads'],
  ['营收', 'Revenue'],
  ['订单', 'Orders'],
  ['渠道', 'Channel'],
  ['摘要', 'Summary'],
  ['详情', 'Details'],
  ['心理', 'Psych'],
].sort((a, b) => b[0].length - a[0].length);

const MODULE_ZH_EN_LONG = MODULE_ZH_EN.filter(([zh]) => zh.length >= 4);
const MODULE_ZH_EN_SHORT = MODULE_ZH_EN.filter(([zh]) => zh.length < 4);

export function translateZhToEn(raw) {
  if (!raw || typeof raw !== 'string') return raw;
  const hasZh = /[\u4e00-\u9fff]/.test(raw);
  const hasYen = raw.includes('¥');
  if (!hasZh && !hasYen) return raw;
  let out = raw;
  // Convert inline ¥ amounts to USD ($) automatically in English mode
  if (hasYen) {
    out = out.replace(/¥\s*([\d,]+(?:\.\d+)?)/g, (_, numStr) => {
      const val = Number(numStr.replace(/,/g, ''));
      if (Number.isNaN(val)) return `$${numStr}`;
      return `$${Math.round(val / USD_FX_RATE).toLocaleString('en-US')}`;
    });
  }
  if (!hasZh) return out;
  // 1. Apply full multi-char phrases (>=4 chars) FIRST so they are never broken by count regexes or short tokens
  for (const [zh, en] of MODULE_ZH_EN_LONG) {
    if (out.includes(zh)) out = out.split(zh).join(en);
  }
  // 2. Apply count-noun regexes (guarding 4-digit years like "2026 平台" from becoming "2026 Platforms")
  out = out
    .replace(/(^|[^\d])(\d{1,3})\s*平台/g, '$1$2 Platforms')
    .replace(/(\d+)\s*字\s*·\s*约\s*(\d+)\s*分钟阅读/g, '$1 chars · ~$2m read')
    .replace(/实测动词\s*(\d+)\s*个\s*·\s*量化锚点\s*(\d+)\s*处/g, '$1 action verbs · $2 quant facts')
    .replace(/(\d+)\s*笔/g, '$1 deals')
    .replace(/(\d+)\s*款/g, '$1 SKUs')
    .replace(/(\d+)\s*个工具/g, '$1 tools')
    .replace(/(\d+)\s*条/g, '$1 items')
    .replace(/(\d+)\s*篇/g, '$1 items')
    .replace(/(\d+)\s*份/g, '$1 files')
    .replace(/每\s*(\d+)d/g, 'Every $1d')
    .replace(/每\s*(\d+)\s*分钟/g, 'Every $1m')
    .replace(/剩\s*(\d+)d/g, '$1d left')
    .replace(/近\s*(\d+)\s*天/g, 'Last $1d')
    .replace(/锚定\s+/g, 'Anchored: ')
    .replace(/距上次校准\s*/g, 'Since calibration: ');
  // 3. Apply short dictionary entries (<4 chars) last
  for (const [zh, en] of MODULE_ZH_EN_SHORT) {
    if (out.includes(zh)) out = out.split(zh).join(en);
  }
  return out;
}

export function applyAutoI18n(rootEl, lang = getHelmLang()) {
  if (!rootEl || _autoI18nApplying) return;
  _autoI18nApplying = true;
  try {
    const walker = document.createTreeWalker(rootEl, NodeFilter.SHOW_TEXT, null);
    let node;
    while ((node = walker.nextNode())) {
      const parentTag = node.parentElement?.tagName;
      if (!parentTag || parentTag === 'SCRIPT' || parentTag === 'STYLE' || parentTag === 'TEXTAREA') continue;
      if (node.parentElement?.closest('[data-no-autoi18n]')) continue;
      const cur = node.nodeValue || '';
      if (!cur.trim()) continue;
      if (lang === 'en') {
        if (!_origTextMap.has(node) && (/[\u4e00-\u9fff]/.test(cur) || cur.includes('¥'))) {
          _origTextMap.set(node, cur);
        }
        const src = _origTextMap.get(node) || cur;
        const next = translateZhToEn(src);
        if (next !== cur) node.nodeValue = next;
      } else {
        if (_origTextMap.has(node)) {
          const orig = _origTextMap.get(node);
          if (orig !== cur) node.nodeValue = orig;
        }
      }
    }
    rootEl.querySelectorAll('input[placeholder], textarea[placeholder], [title]').forEach((el) => {
      if (el.closest('[data-no-autoi18n]')) return;
      let saved = _origAttrMap.get(el);
      if (!saved) {
        saved = {};
        if (el.hasAttribute('placeholder') && /[\u4e00-\u9fff]/.test(el.getAttribute('placeholder') || '')) {
          saved.placeholder = el.getAttribute('placeholder');
        }
        if (el.hasAttribute('title') && /[\u4e00-\u9fff]/.test(el.getAttribute('title') || '')) {
          saved.title = el.getAttribute('title');
        }
        if (Object.keys(saved).length) _origAttrMap.set(el, saved);
      }
      if (!saved) return;
      for (const attr of ['placeholder', 'title']) {
        if (saved[attr] === undefined) continue;
        el.setAttribute(attr, lang === 'en' ? translateZhToEn(saved[attr]) : saved[attr]);
      }
    });
  } finally {
    _autoI18nApplying = false;
  }
}

export function setHelmLang(lang) {
  const norm = String(lang || '').toLowerCase().startsWith('en') ? 'en' : 'zh';
  _activeLangMem = norm;
  try {
    localStorage.setItem(LANG_KEY, norm);
    // Clean ?lang= from query string so subsequent reloads/clicks honor the new choice cleanly
    if (window.location.search && /[?&]lang=/i.test(window.location.search)) {
      const u = new URL(window.location.href);
      u.searchParams.delete('lang');
      history.replaceState(null, '', u.pathname + (u.search || '') + (u.hash || ''));
    }
  } catch {}
  document.documentElement.lang = norm === 'en' ? 'en' : 'zh-CN';
  document.documentElement.setAttribute('data-lang', norm);
  window.dispatchEvent(new CustomEvent('via54:lang', { detail: { lang: norm } }));
  return norm;
}

export function installModuleAutoI18n() {
  const run = () => {
    const lang = getHelmLang();
    document.documentElement.lang = lang === 'en' ? 'en' : 'zh-CN';
    document.documentElement.setAttribute('data-lang', lang);
    applyAutoI18n(document.body, lang);
    const btn = document.getElementById('v54-standalone-lang-btn');
    if (btn) btn.textContent = lang === 'en' ? '中文' : 'EN';
  };
  // Inject a clean EN/中 toggle button in standalone module mode (when not inside Hub shell)
  if (window.parent === window && !document.getElementById('btn-lang') && !document.getElementById('v54-standalone-lang-btn')) {
    const bar = document.querySelector('.page-bar');
    if (bar) {
      const btn = document.createElement('button');
      btn.id = 'v54-standalone-lang-btn';
      btn.className = 'btn sm';
      btn.style.marginLeft = '8px';
      btn.title = 'Switch Language / 切换中英文';
      btn.textContent = isEn() ? '中文' : 'EN';
      btn.onclick = () => {
        const next = isEn() ? 'zh' : 'en';
        setHelmLang(next);
        run();
      };
      bar.appendChild(btn);
    }
  }
  run();
  if (!_autoI18nObserver && typeof MutationObserver !== 'undefined') {
    let timer = null;
    _autoI18nObserver = new MutationObserver(() => {
      if (_autoI18nApplying || !isEn()) return;
      clearTimeout(timer);
      timer = setTimeout(() => { if (isEn()) applyAutoI18n(document.body, 'en'); }, 60);
    });
    _autoI18nObserver.observe(document.body, { childList: true, subtree: true, characterData: true });
  }
}

export function initThemeSync(onSync) {
  const apply = (theme) => {
    const t = theme === 'dark' ? 'dark' : 'light';
    document.documentElement.setAttribute('data-theme', t);
  };
  try {
    apply(localStorage.getItem('v54_omni_theme') || 'light');
  } catch {
    apply('light');
  }
  // Enable lossless bilingual sync inside mounted/standalone modules (shell manages its own i18n)
  if (!document.getElementById('app-shell')) {
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', installModuleAutoI18n, { once: true });
    } else {
      installModuleAutoI18n();
    }
  }
  window.addEventListener('message', (ev) => {
    if (!ev.data || ev.data.type !== 'VIA54_SYNC_STATE') return;
    if (ev.data.theme) apply(ev.data.theme);
    if (ev.data.lang) {
      setHelmLang(ev.data.lang);
      if (!document.getElementById('app-shell')) {
        applyAutoI18n(document.body, ev.data.lang);
      }
    }
    if (typeof onSync === 'function') onSync(ev.data);
  });
  // Forward global Cmd/Ctrl+K and Escape from embedded module iframes to parent Hub
  if (window.parent && window.parent !== window) {
    window.addEventListener('keydown', (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        window.parent.postMessage({ type: 'VIA54_OPEN_CMDK' }, '*');
      } else if (e.key === '?' && !['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement?.tagName || '')) {
        e.preventDefault();
        window.parent.postMessage({ type: 'VIA54_OPEN_SHORTCUTS' }, '*');
      }
    });
  }
}

export function exportChartPNG(containerEl, filename = 'via54-chart.png') {
  const svg = containerEl?.querySelector('svg');
  if (!svg) return false;
  const cs = getComputedStyle(document.documentElement);
  const bg = (cs.getPropertyValue('--surface') || '#ffffff').trim();
  const resolveVars = (raw) => raw.replace(/var\((--[a-zA-Z0-9-]+)\)/g, (_, name) => (cs.getPropertyValue(name) || '#64748b').trim());
  const clone = svg.cloneNode(true);
  const vb = (svg.getAttribute('viewBox') || '0 0 860 240').split(/\s+/).map(Number);
  const w = vb[2] || 860, h = vb[3] || 240;
  clone.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
  clone.setAttribute('width', String(w));
  clone.setAttribute('height', String(h));
  const bgRect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
  bgRect.setAttribute('x', '0'); bgRect.setAttribute('y', '0');
  bgRect.setAttribute('width', String(w)); bgRect.setAttribute('height', String(h));
  bgRect.setAttribute('fill', bg);
  clone.insertBefore(bgRect, clone.firstChild);
  const xml = resolveVars(new XMLSerializer().serializeToString(clone));
  const blob = new Blob([xml], { type: 'image/svg+xml;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const img = new Image();
  img.onload = () => {
    const scale = 2;
    const canvas = document.createElement('canvas');
    canvas.width = w * scale;
    canvas.height = h * scale;
    const ctx = canvas.getContext('2d');
    ctx.scale(scale, scale);
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, w, h);
    ctx.drawImage(img, 0, 0, w, h);
    URL.revokeObjectURL(url);
    const a = document.createElement('a');
    a.download = filename;
    a.href = canvas.toDataURL('image/png');
    document.body.appendChild(a);
    a.click();
    a.remove();
  };
  img.src = url;
  return true;
}

export function initEmbeddedMode(onParams) {
  const read = (searchStr) => {
    const q = new URLSearchParams(searchStr || window.location.search);
    return {
      embed: q.get('embed') === '1',
      tab: q.get('tab') || '',
      view: q.get('view') || '',
      filter: q.get('filter') || '',
      channel: q.get('channel') || '',
      content_id: q.get('content_id') || '',
      demo: q.get('demo') === '1',
    };
  };
  const apply = (p) => {
    document.body.classList.toggle('is-embedded', !!p.embed);
    document.body.classList.toggle('has-locked-tab', !!(p.embed && (p.tab || p.view)));
    document.body.classList.toggle('show-demo', !!p.demo);
    if (typeof onParams === 'function') onParams(p);
  };
  const initial = read(window.location.search);
  apply(initial);
  window.addEventListener('message', (ev) => {
    if (!ev.data || ev.data.type !== 'VIA54_NAV_PARAMS') return;
    apply({ ...initial, ...ev.data.params });
  });
  return initial;
}

export function showToast(msg) {
  let el = document.getElementById('omni-toast');
  if (!el) {
    el = document.createElement('div');
    el.id = 'omni-toast';
    el.className = 'toast';
    document.body.appendChild(el);
  }
  el.textContent = msg;
  el.classList.add('show');
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => el.classList.remove('show'), 2400);
}

export function scoreColor(s) {
  if (s >= 80) return 'var(--green)';
  if (s >= 55) return 'var(--amber)';
  return 'var(--red)';
}

export function renderScoreRing(score, label, sub) {
  const val = Math.max(0, Math.min(100, Number(score || 0)));
  const r = 21;
  const c = 2 * Math.PI * r;
  const off = c * (1 - val / 100);
  const col = scoreColor(val);
  return `<div class="score-box">
    <div class="ring" style="color:${col};">
      <svg viewBox="0 0 52 52"><circle cx="26" cy="26" r="${r}" fill="none" stroke="var(--line-2)" stroke-width="4.5"/>
      <circle cx="26" cy="26" r="${r}" fill="none" stroke="${col}" stroke-width="4.5" stroke-dasharray="${c.toFixed(1)}" stroke-dashoffset="${off.toFixed(1)}" stroke-linecap="round"/></svg>
      <span>${Math.round(val)}</span>
    </div>
    <div style="min-width:0;">
      <div style="font-weight:700;font-size:13px;">${esc(label)}</div>
      <div style="font-size:11.5px;color:var(--text-3);">${esc(sub)}</div>
    </div>
  </div>`;
}

export function renderDonut(title, items) {
  const tot = Math.max(1, items.reduce((a, b) => a + Number(b.value || 0), 0));
  const rawSum = items.reduce((a, b) => a + Number(b.value || 0), 0);
  const r = 39, cx = 58, cy = 58, c = 2 * Math.PI * r;
  let off = 0;
  const segs = items.map((it) => {
    const frac = Number(it.value || 0) / tot;
    const dash = frac * c;
    const el = `<circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="${it.color}" stroke-width="14" stroke-dasharray="${dash.toFixed(1)} ${c.toFixed(1)}" stroke-dashoffset="${(-off).toFixed(1)}" transform="rotate(-90 ${cx} ${cy})"/>`;
    off += dash;
    return el;
  }).join('');
  const leg = items.map((it) => {
    const pct = rawSum ? ((Number(it.value || 0) / rawSum) * 100).toFixed(1) : '0.0';
    return `<div><i style="background:${it.color};"></i>${esc(it.label)}: <b>${fmtNum(it.value)}</b> (${pct}%)</div>`;
  }).join('');
  return `<div class="donut-box">
    <div style="font-weight:700;font-size:12px;margin-bottom:4px;">${esc(title)}</div>
    <svg viewBox="0 0 116 116">
      <circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="var(--line)" stroke-width="14"/>${segs}
      <text x="${cx}" y="${cy + 5}" text-anchor="middle" font-size="14" font-weight="800" fill="var(--text)">${fmtNum(rawSum)}</text>
    </svg>
    <div class="donut-leg">${leg}</div>
  </div>`;
}

export function renderLineChart(containerEl, series, lines, opts = {}) {
  if (!containerEl) return;
  if (!series || !series.length || !lines || !lines.length) {
    containerEl.innerHTML = `<div class="card-sub" style="padding:28px 0;text-align:center;">${tr('暂无时间序列数据', 'No time-series data')}</div>`;
    return;
  }

  // Auto-convert RMB (¥) series to USD ($) when English mode is active
  const enMode = isEn();
  const normLines = lines.map((l) => {
    const isYen = l.prefix === '¥' || (!l.prefix && opts.prefix === '¥');
    return {
      ...l,
      _isYen: isYen,
      prefix: isYen ? (enMode ? '$' : '¥') : (l.prefix || ''),
      label: enMode && l.label ? l.label.replace(/\(¥\)/g, '($)') : l.label,
    };
  });
  let data = series.map((d) => {
    const copy = { ...d };
    if (enMode) {
      for (const l of normLines) {
        if (l._isYen && copy[l.key] != null) copy[l.key] = Math.round(Number(copy[l.key] || 0) / USD_FX_RATE);
      }
    }
    return copy;
  });
  lines = normLines;
  if (opts.granularity === 'weekly' && data.length > 7) {
    const grouped = [];
    for (let i = 0; i < data.length; i += 7) {
      const slice = data.slice(i, i + 7);
      const item = {
        label: `${slice[0].label}~${slice[slice.length - 1].label}`,
        full_key: `${slice[0].full_key || slice[0].label} 至 ${slice[slice.length - 1].full_key || slice[slice.length - 1].label}`,
      };
      for (const l of lines) {
        item[l.key] = slice.reduce((acc, s) => acc + Number(s[l.key] || 0), 0);
      }
      grouped.push(item);
    }
    data = grouped;
  }
  if (opts.cumulative) {
    const running = {};
    lines.forEach((l) => { running[l.key] = 0; });
    data = data.map((d) => {
      const next = { ...d };
      for (const l of lines) {
        running[l.key] += Number(d[l.key] || 0);
        next[l.key] = running[l.key];
      }
      return next;
    });
  }

  // Interactive legend mute set (kept in closure for re-render on click)
  const hiddenKeys = opts._hiddenKeys instanceof Set ? opts._hiddenKeys : new Set();
  const activeLines = lines.filter((l) => !hiddenKeys.has(l.key));
  const visLines = activeLines.length ? activeLines : [lines[0]];

  const mode = opts.mode === 'bar' ? 'bar' : 'line';
  const scale = opts.scale === 'log' ? 'log' : (opts.scale === 'norm' ? 'norm' : 'linear');
  const prefix = (opts.prefix === '¥' && enMode) ? '$' : (opts.prefix || '');
  const w = 860, h = opts.height || 220, pl = 58, pr = 16, pt = 14, pb = 28;
  const plotW = w - pl - pr;
  const x = (i) => mode === 'bar'
    ? pl + ((i + 0.5) / Math.max(1, data.length)) * plotW
    : pl + (i / Math.max(1, data.length - 1)) * plotW;

  // Compute per-line peak for normalized % mode & global max for linear/log
  const linePeak = {};
  visLines.forEach((l) => {
    linePeak[l.key] = Math.max(1e-9, ...data.map((d) => Number(d[l.key] || 0)));
  });
  const rawMax = Math.max(5, ...data.flatMap((d) => visLines.map((l) => Number(d[l.key] || 0))));
  const logMax = Math.max(1, Math.log10(rawMax + 1));

  const mapVal = (val, lineKey) => {
    const v = Math.max(0, Number(val || 0));
    if (scale === 'norm') return (v / linePeak[lineKey]) * 100;
    if (scale === 'log') return Math.log10(v + 1);
    return v;
  };
  const yDomainMax = scale === 'norm' ? 100 : (scale === 'log' ? logMax : rawMax);
  const y = (mapped) => pt + (h - pt - pb) * (1 - mapped / Math.max(1e-9, yDomainMax));

  const grids = [0, 0.25, 0.5, 0.75, 1].map((f) => {
    const yy = y(yDomainMax * f);
    let tickText = '';
    if (scale === 'norm') {
      tickText = `${Math.round(f * 100)}%`;
    } else if (scale === 'log') {
      const realV = f === 0 ? 0 : Math.pow(10, logMax * f) - 1;
      tickText = fmtAxisNum(realV, prefix);
    } else {
      tickText = fmtAxisNum(rawMax * f, prefix);
    }
    return `<line x1="${pl}" y1="${yy}" x2="${w - pr}" y2="${yy}" stroke="var(--line)" stroke-dasharray="${f === 0 ? '' : '3 4'}"/>
            <text x="${pl - 8}" y="${yy + 3.5}" font-size="10" fill="var(--text-3)" text-anchor="end">${esc(tickText)}</text>`;
  }).join('');

  let shapes = '';
  if (mode === 'bar') {
    const groupW = plotW / Math.max(1, data.length);
    const barGap = 2;
    const usableW = Math.min(44, Math.max(8, groupW * 0.72));
    const singleW = Math.max(3, (usableW - barGap * (visLines.length - 1)) / Math.max(1, visLines.length));
    shapes = data.map((d, i) => {
      const gx = x(i) - usableW / 2;
      return visLines.map((l, li) => {
        const raw = Number(d[l.key] || 0);
        const yy = y(mapVal(raw, l.key));
        const bh = Math.max(raw > 0 ? 2.5 : 0, y(0) - yy);
        const bx = gx + li * (singleW + barGap);
        return `<rect x="${bx.toFixed(1)}" y="${yy.toFixed(1)}" width="${singleW.toFixed(1)}" height="${bh.toFixed(1)}" rx="2.5" fill="${l.color}" fill-opacity="0.88"/>`;
      }).join('');
    }).join('');
  } else {
    shapes = visLines.map((l, idx) => {
      const pts = data.map((d, i) => `${x(i).toFixed(1)},${y(mapVal(d[l.key], l.key)).toFixed(1)}`);
      const lineD = 'M' + pts.join(' L');
      const areaD = `${lineD} L${x(data.length - 1).toFixed(1)},${y(0).toFixed(1)} L${x(0).toFixed(1)},${y(0).toFixed(1)} Z`;
      const dots = data.length <= 16
        ? data.map((d, i) => `<circle cx="${x(i).toFixed(1)}" cy="${y(mapVal(d[l.key], l.key)).toFixed(1)}" r="2.8" fill="${l.color}"/>`).join('')
        : '';
      return (idx === 0 ? `<path d="${areaD}" fill="${l.color}" fill-opacity="0.10"/>` : '') +
        `<path d="${lineD}" fill="none" stroke="${l.color}" stroke-width="2.3" stroke-linejoin="round" stroke-linecap="round"/>${dots}`;
    }).join('');
  }

  const step = Math.max(1, Math.ceil(data.length / 8));
  const xLabels = data.map((d, i) => {
    const isLast = i === data.length - 1;
    const tooCloseToLast = !isLast && (data.length - 1 - i) < Math.max(1, step * 0.65);
    return ((i % step === 0 && !tooCloseToLast) || isLast)
      ? `<text x="${x(i)}" y="${h - 6}" font-size="10" fill="var(--text-3)" text-anchor="middle">${esc(d.label)}</text>`
      : '';
  }).join('');

  const hitW = plotW / Math.max(1, data.length);
  const overlays = data.map((_, i) =>
    `<rect class="ch-hit" data-idx="${i}" x="${(x(i) - hitW / 2).toFixed(1)}" y="${pt}" width="${hitW.toFixed(1)}" height="${h - pt - pb}" fill="transparent"/>`
  ).join('');

  let avgRefLine = '';
  if (opts.showAvg && visLines.length >= 1 && data.length >= 2) {
    const k0 = visLines[0].key;
    const avgVal = data.reduce((a, d) => a + Number(d[k0] || 0), 0) / data.length;
    if (avgVal > 0) {
      const ay = y(mapVal(avgVal, k0));
      avgRefLine = `<line x1="${pl}" y1="${ay.toFixed(1)}" x2="${w - pr}" y2="${ay.toFixed(1)}" stroke="${visLines[0].color}" stroke-width="1.2" stroke-dasharray="5 4" opacity="0.65"/>
        <text x="${w - pr - 4}" y="${(ay - 4).toFixed(1)}" font-size="9.5" font-weight="700" fill="${visLines[0].color}" text-anchor="end">${tr('均值', 'Avg')} ${esc(fmtAxisNum(avgVal, visLines[0].prefix || prefix))}</text>`;
    }
  }

  const scaleTag = scale === 'log' ? `<span class="badge neutral" style="font-size:10px;padding:1px 6px;">${tr('对数刻度', 'Log Scale')}</span>` : (scale === 'norm' ? `<span class="badge info" style="font-size:10px;padding:1px 6px;">${tr('归一化 %', 'Normalized %')}</span>` : '');
  const legendHint = lines.length > 1 ? `<span style="margin-left:auto;color:var(--text-3);font-size:11px;">${tr('点击图例可隐藏/显示系列', 'Click legend to toggle series')}</span>` : '';
  const legend = `<div class="chart-legend">${lines.map((l) => `<span class="leg-item ${hiddenKeys.has(l.key) ? 'is-muted' : ''}" data-leg-key="${esc(l.key)}"><i style="background:${l.color};"></i>${esc(l.label)}</span>`).join('')}${scaleTag}${legendHint}</div>`;
  containerEl.innerHTML = `<svg class="chart-svg" viewBox="0 0 ${w} ${h}">${grids}${shapes}${avgRefLine}${xLabels}<line class="ch-vline" y1="${pt}" y2="${h - pb}" stroke="var(--line-2)" stroke-dasharray="3 3" style="display:none;"/>${overlays}</svg><div class="chart-tip"></div>${legend}`;

  // Bind interactive legend click toggle
  if (lines.length > 1) {
    containerEl.querySelectorAll('.leg-item[data-leg-key]').forEach((item) => {
      item.addEventListener('click', () => {
        const k = item.dataset.legKey;
        const nextHidden = new Set(hiddenKeys);
        if (nextHidden.has(k)) {
          nextHidden.delete(k);
        } else if (lines.length - nextHidden.size > 1) {
          nextHidden.add(k);
        }
        renderLineChart(containerEl, series, lines, { ...opts, _hiddenKeys: nextHidden });
      });
    });
  }

  const tip = containerEl.querySelector('.chart-tip');
  const vline = containerEl.querySelector('.ch-vline');
  containerEl.querySelectorAll('.ch-hit').forEach((rect) => {
    rect.addEventListener('mouseenter', (ev) => {
      const i = Number(rect.dataset.idx);
      const d = data[i];
      if (!d) return;
      vline.setAttribute('x1', x(i));
      vline.setAttribute('x2', x(i));
      vline.style.display = 'block';
      tip.innerHTML = `<div style="font-weight:700;margin-bottom:3px;">${esc(d.full_key || d.label)}${opts.cumulative ? tr('（累计）', ' (Cumulative)') : ''}</div>` +
        visLines.map((l) => {
          const rawVal = Number(d[l.key] || 0);
          const normNote = scale === 'norm' ? ` <span style="opacity:.7;">(${Math.round((rawVal / linePeak[l.key]) * 100)}%)</span>` : '';
          return `<div><span style="color:${l.color};">●</span> ${esc(l.label)}: <b>${esc(l.prefix || prefix)}${fmtNum(rawVal)}${esc(l.suffix || '')}</b>${normNote}</div>`;
        }).join('');
      tip.style.display = 'block';
      const box = containerEl.getBoundingClientRect();
      const leftPct = Math.min(0.70, Math.max(0.04, (ev.clientX - box.left) / box.width));
      tip.style.left = (leftPct * 100) + '%';
      tip.style.top = '10px';
    });
  });
  containerEl.addEventListener('mouseleave', () => {
    tip.style.display = 'none';
    vline.style.display = 'none';
  });
}

export function renderBarChart(containerEl, rows, bars, opts = {}) {
  if (!containerEl) return;
  if (!rows || !rows.length || !bars || !bars.length) {
    containerEl.innerHTML = `<div class="card-sub" style="padding:28px 0;text-align:center;">${tr('当前筛选维度暂无对比数据', 'No comparison data for selected filters')}</div>`;
    return;
  }
  const enMode = isEn();
  const normBars = bars.map((b) => {
    const isYen = b.prefix === '¥' || (!b.prefix && opts.prefix === '¥');
    return {
      ...b,
      _isYen: isYen,
      prefix: isYen ? (enMode ? '$' : '¥') : (b.prefix || ''),
      label: enMode && b.label ? b.label.replace(/\(¥\)/g, '($)') : b.label,
    };
  });
  if (enMode && normBars.some((b) => b._isYen)) {
    rows = rows.map((r) => {
      const copy = { ...r };
      for (const b of normBars) {
        if (b._isYen && copy[b.key] != null) copy[b.key] = Math.round(Number(copy[b.key] || 0) / USD_FX_RATE);
      }
      return copy;
    });
  }
  bars = normBars;
  const isDense = rows.length > 10;
  const isVeryDense = rows.length > 18;
  const w = 820, pl = 56, pr = 18, pt = 22, pb = isDense ? 76 : 42;
  const h = (opts.height || 235) + (isDense ? 32 : 0);
  const plotW = w - pl - pr;
  const prefix = (opts.prefix === '¥' && enMode) ? '$' : (opts.prefix || '');
  const suffix = opts.suffix || '';
  const hiddenKeys = opts._hiddenKeys instanceof Set ? opts._hiddenKeys : new Set();
  const activeBars = bars.filter((b) => !hiddenKeys.has(b.key));
  const visBars = activeBars.length ? activeBars : [bars[0]];
  const mx = Math.max(opts.minMax || 5, ...rows.flatMap((r) => visBars.map((b) => Number(r[b.key] || 0))));
  const y = (v) => pt + (h - pt - pb) * (1 - v / mx);

  const grids = [0, 0.25, 0.5, 0.75, 1].map((f) => {
    const yy = y(mx * f);
    return `<line x1="${pl}" y1="${yy}" x2="${w - pr}" y2="${yy}" stroke="var(--line)" stroke-dasharray="${f === 0 ? '' : '3 4'}"/>
            <text x="${pl - 8}" y="${yy + 3.5}" font-size="10" fill="var(--text-3)" text-anchor="end">${esc(fmtAxisNum(mx * f, prefix))}${esc(suffix)}</text>`;
  }).join('');

  const groupW = plotW / Math.max(1, rows.length);
  const gap = isVeryDense ? 1.5 : (isDense ? 2.5 : 4);
  const usableW = Math.min(64, Math.max(10, groupW * (isDense ? 0.72 : 0.64)));
  const barW = Math.max(4, (usableW - gap * (visBars.length - 1)) / Math.max(1, visBars.length));

  const cols = rows.map((r, i) => {
    const cx = pl + (i + 0.5) * groupW;
    const gx = cx - usableW / 2;
    const isSel = opts.activeKey && r[opts.activeField || 'brand_id'] === opts.activeKey;
    const hoverBand = `<rect class="bc-band" data-band="${i}" x="${(cx - groupW * 0.44).toFixed(1)}" y="${pt}" width="${(groupW * 0.88).toFixed(1)}" height="${h - pt - pb}" rx="${isDense ? '4' : '8'}" fill="var(--accent-soft)" opacity="0"/>`;
    const rects = visBars.map((b, bi) => {
      const val = Number(r[b.key] || 0);
      const yy = val > 0 ? y(val) : (y(0) - (opts.showZeroStub ? 2.5 : 0));
      const bh = val > 0 ? Math.max(3, y(0) - yy) : (opts.showZeroStub ? 2.5 : 0);
      const bx = gx + bi * (barW + gap);
      const stroke = isSel ? 'stroke="var(--text)" stroke-width="1.5"' : '';
      const fillOp = val > 0 ? (isSel ? '1' : '0.88') : '0.18';
      const valLbl = visBars.length === 1 && val > 0 && (!isVeryDense || groupW >= 24)
        ? `<text x="${(bx + barW / 2).toFixed(1)}" y="${(yy - 5).toFixed(1)}" font-size="${isDense ? '9' : '10'}" font-weight="700" fill="var(--text-2)" text-anchor="middle">${esc(fmtAxisNum(val, b.prefix || prefix))}${esc(b.suffix || suffix)}</text>`
        : '';
      return `<rect x="${bx.toFixed(1)}" y="${yy.toFixed(1)}" width="${barW.toFixed(1)}" height="${bh.toFixed(1)}" rx="${isVeryDense ? '2' : '4'}" fill="${b.color}" fill-opacity="${fillOp}" ${stroke}/>${valLbl}`;
    }).join('');
    const rawLbl = String(r[opts.labelKey || 'label'] || '');
    const maxChars = isDense ? (isVeryDense ? 9 : 11) : (rows.length <= 5 ? 14 : (rows.length <= 7 ? 10 : 8));
    const shortLbl = rawLbl.length > maxChars ? rawLbl.slice(0, maxChars) + '…' : rawLbl;
    const hit = `<rect class="bc-hit" data-idx="${i}" x="${(cx - groupW / 2).toFixed(1)}" y="${pt}" width="${groupW.toFixed(1)}" height="${h - pt - pb}" fill="transparent" style="cursor:${opts.onBarClick ? 'pointer' : 'default'};"/>`;
    let xLbl;
    if (isDense) {
      const lx = cx + 2;
      const ly = h - pb + 13;
      xLbl = `<text x="${lx.toFixed(1)}" y="${ly.toFixed(1)}" font-size="${isVeryDense ? '9' : '10'}" font-weight="${isSel ? '700' : '500'}" fill="${isSel ? 'var(--accent)' : 'var(--text-2)'}" text-anchor="end" transform="rotate(-35 ${lx.toFixed(1)} ${ly.toFixed(1)})">${esc(shortLbl)}</text>`;
    } else {
      xLbl = `<text x="${cx.toFixed(1)}" y="${h - 14}" font-size="10.5" font-weight="${isSel ? '700' : '500'}" fill="${isSel ? 'var(--accent)' : 'var(--text-2)'}" text-anchor="middle">${esc(shortLbl)}</text>`;
    }
    return `${hoverBand}${rects}${xLbl}${hit}`;
  }).join('');

  const legend = `<div class="chart-legend">${bars.map((b) => `<span class="${bars.length > 1 ? 'leg-item ' : ''}${hiddenKeys.has(b.key) ? 'is-muted' : ''}" data-leg-key="${esc(b.key)}"><i style="background:${b.color};"></i>${esc(b.label)}</span>`).join('')}${opts.onBarClick ? `<span style="margin-left:auto;color:var(--text-3);font-size:11px;">${tr('点击任意柱体可钻取筛选', 'Click any bar to drill down')}</span>` : ''}</div>`;
  containerEl.innerHTML = `<svg class="chart-svg" viewBox="0 0 ${w} ${h}">${grids}${cols}</svg><div class="chart-tip"></div>${legend}`;

  if (bars.length > 1) {
    containerEl.querySelectorAll('.leg-item[data-leg-key]').forEach((item) => {
      item.addEventListener('click', () => {
        const k = item.dataset.legKey;
        const nextHidden = new Set(hiddenKeys);
        if (nextHidden.has(k)) nextHidden.delete(k);
        else if (bars.length - nextHidden.size > 1) nextHidden.add(k);
        renderBarChart(containerEl, rows, bars, { ...opts, _hiddenKeys: nextHidden });
      });
    });
  }

  const tip = containerEl.querySelector('.chart-tip');
  const bands = containerEl.querySelectorAll('.bc-band');
  containerEl.querySelectorAll('.bc-hit').forEach((rect) => {
    const idx = Number(rect.dataset.idx);
    const r = rows[idx];
    rect.addEventListener('mouseenter', (ev) => {
      if (!r) return;
      bands.forEach((b) => b.setAttribute('opacity', Number(b.dataset.band) === idx ? '0.65' : '0'));
      tip.innerHTML = `<div style="font-weight:700;margin-bottom:3px;">${esc(r[opts.labelKey || 'label'])}</div>` +
        visBars.map((b) => `<div><span style="color:${b.color};">●</span> ${esc(b.label)}: <b>${esc(b.prefix || prefix)}${fmtNum(r[b.key] || 0)}${esc(b.suffix || suffix)}</b></div>`).join('') +
        (r._extra ? `<div style="font-size:11px;color:var(--text-3);margin-top:3px;">${esc(r._extra)}</div>` : '');
      tip.style.display = 'block';
      const box = containerEl.getBoundingClientRect();
      const leftPct = Math.min(0.68, Math.max(0.04, (ev.clientX - box.left) / box.width));
      tip.style.left = (leftPct * 100) + '%';
      tip.style.top = '10px';
    });
    if (opts.onBarClick) {
      rect.addEventListener('click', () => opts.onBarClick(r, idx));
    }
  });
  containerEl.addEventListener('mouseleave', () => {
    tip.style.display = 'none';
    bands.forEach((b) => b.setAttribute('opacity', '0'));
  });
}

export function renderFunnelChart(containerEl, stages) {
  if (!containerEl) return;
  if (!stages || !stages.length) {
    containerEl.innerHTML = `<div class="card-sub" style="padding:28px 0;text-align:center;">${tr('暂无转化漏斗数据', 'No funnel data')}</div>`;
    return;
  }
  const palette = ['#0866FF', '#0284C7', '#0891B2', '#059669', '#D97706', '#6D28D9'];
  const maxVal = Math.max(1, ...stages.map((s) => Number(s.value || 0)));
  const enMode = isEn();
  const html = stages.map((st, idx) => {
    const isYen = st.prefix === '¥';
    const dispPrefix = isYen ? (enMode ? '$' : '¥') : (st.prefix || '');
    const rawVal = Number(st.value || 0);
    const val = (isYen && enMode) ? Math.round(rawVal / USD_FX_RATE) : rawVal;
    // Log-blended visual width so a 100,000 -> 15 -> 5 funnel still displays readable tapered bars!
    const linPct = rawVal / maxVal;
    const logPct = rawVal > 0 ? Math.log10(rawVal + 1) / Math.log10(maxVal + 1) : 0;
    const widthPct = rawVal > 0 ? Math.max(16, Math.round((linPct * 0.4 + logPct * 0.6) * 100)) : 8;
    const baseIdx = typeof st.rate_base_idx === 'number' ? st.rate_base_idx : (idx - 1);
    const prev = idx > 0 && baseIdx >= 0 && baseIdx < stages.length ? Number(stages[baseIdx].value || 0) : 0;
    const rawPct = idx > 0 && prev > 0 ? (rawVal * 100) / prev : 0;
    const stepRate = idx > 0 && prev > 0 ? `${st.rate_prefix || ''}${Math.min(100, rawPct).toFixed(rawPct < 1 ? 2 : 1)}%` : '';
    const col = st.color || palette[idx % palette.length];
    return `<div style="display:grid;grid-template-columns:120px 1fr 126px;align-items:center;gap:10px;padding:5px 0;">
      <div style="font-size:12px;font-weight:600;color:var(--text);text-align:right;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;" title="${esc(st.label)}">${esc(st.label)}</div>
      <div style="display:flex;justify-content:center;align-items:center;background:var(--surface-2);border-radius:8px;height:28px;padding:0 4px;">
        <div style="width:${widthPct}%;height:20px;border-radius:6px;background:${col};opacity:${rawVal > 0 ? '0.88' : '0.28'};transition:width .25s ease;display:flex;align-items:center;justify-content:center;color:#fff;font-size:11px;font-weight:700;" title="${esc(st.label)}: ${esc(dispPrefix)}${fmtNum(val)}">
          ${widthPct >= 26 ? esc(fmtAxisNum(val, dispPrefix)) : ''}
        </div>
      </div>
      <div class="mono" style="font-size:12px;display:flex;align-items:center;gap:6px;white-space:nowrap;">
        <strong>${esc(dispPrefix)}${fmtNum(val)}</strong>
        ${stepRate ? `<span class="badge neutral" style="font-size:10px;padding:1px 5px;">${stepRate}</span>` : ''}
      </div>
    </div>`;
  }).join('');
  containerEl.innerHTML = `<div style="padding:4px 0;">${html}</div>`;
}

export function renderBarList(el, rows, lblKey, valKey, color = '', onClick = null) {
  if (!rows || !rows.length) {
    el.innerHTML = `<div class="card-sub" style="padding:12px 0;">${tr('暂无数据', 'No data')}</div>`;
    return;
  }
  const mx = Math.max(1, ...rows.map((r) => Number(r[valKey] || 0)));
  el.innerHTML = rows.map((r, idx) => {
    const pct = Math.max(3, (Number(r[valKey] || 0) / mx) * 100).toFixed(1);
    return `<div class="bar-item ${onClick ? 'clickable' : ''}" data-idx="${idx}">
      <div class="bar-bg ${color}" style="width:${pct}%;"></div>
      <span class="lbl" title="${esc(r[lblKey])}">${esc(r[lblKey])}</span>
      <span class="val mono">${fmtNum(r[valKey])}</span>
    </div>`;
  }).join('');
  if (onClick) {
    el.querySelectorAll('.bar-item').forEach((item) => {
      item.onclick = () => onClick(rows[Number(item.dataset.idx)]);
    });
  }
}
