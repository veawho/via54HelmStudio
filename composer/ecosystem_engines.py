#!/usr/bin/env python3
"""
via54 Ecosystem Creative, Visual, Academic & Knowledge-Base Engines for M1 Composer:
1. via54-kb Live Bridge (GET /api/search & POST /api/ingest against local/NAS via54kb-nas :8547)
2. via54ADIdeahub Linguistic Alchemy (3-Axiom Cadence/Tension/Sensory + 7 Vertical Subcultures + Copy Polisher)
3. via54Design Visual & Video Prompt Engine (Midjourney/Flux/Seedream/Kling/Sora + 4 Narrative Models)
4. via54ScholaBot Academic Citation Research (Live zero-key OpenAlex + Crossref DOI lookup for GEO-Bench boost)
"""
from __future__ import annotations

import concurrent.futures
import json
import os
import re
import urllib.parse
import urllib.request
from typing import Any, Dict, List


def _no_proxy_opener() -> urllib.request.OpenerDirector:
    return urllib.request.build_opener(urllib.request.ProxyHandler({}))


# ==============================================================================
# 1. via54-kb Knowledge Base Live Bridge (http://127.0.0.1:8547 on NAS)
# ==============================================================================
def kb_search(query: str, limit: int = 6, kb_url: str = "") -> Dict[str, Any]:
    base = (kb_url or os.environ.get("VIA54_KB_URL") or "http://127.0.0.1:8547").rstrip("/")
    q = (query or "").strip()
    if not q:
        return {"ok": False, "error": "请输入检索关键词", "results": [], "kb_url": base}
    url = f"{base}/api/search?{urllib.parse.urlencode({'q': q, 'scope': 'all', 'limit': max(1, min(20, limit))})}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "via54OmniHub-Composer/1.1"})
        with _no_proxy_opener().open(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        raw_results = data.get("results") or []
        cleaned = []
        for r in raw_results[:limit]:
            snippet = re.sub(r"<[^>]+>", "", str(r.get("snippet") or r.get("excerpt") or "")).strip()
            cleaned.append(
                {
                    "title": str(r.get("title") or r.get("name") or "未命名笔记"),
                    "rel_path": str(r.get("relPath") or r.get("path") or ""),
                    "snippet": snippet[:220],
                    "source": str(r.get("source") or r.get("ext") or "kb"),
                }
            )
        return {
            "ok": True,
            "query": q,
            "total": int(data.get("total") or len(cleaned)),
            "kb_url": base,
            "results": cleaned,
        }
    except Exception as exc:
        return {"ok": False, "error": f"via54-kb 暂不可达 ({exc})", "kb_url": base, "results": []}


def kb_ingest_draft(title: str, body_md: str, tags: List[str], kb_url: str = "") -> Dict[str, Any]:
    base = (kb_url or os.environ.get("VIA54_KB_URL") or "http://127.0.0.1:8547").rstrip("/")
    t = (title or "").strip()
    if not t:
        return {"ok": False, "error": "标题不能为空"}
    tag_line = " ".join(f"#{x.strip().lstrip('#')}" for x in tags if x.strip())
    full_md = f"# {t}\n\n{tag_line}\n\n{body_md}\n" if tag_line else f"# {t}\n\n{body_md}\n"
    payload = json.dumps(
        {
            "title": t,
            "content": full_md,
            "markdown": full_md,
            "tags": tags,
            "source": "via54OmniHub",
        },
        ensure_ascii=False,
    ).encode("utf-8")
    try:
        req = urllib.request.Request(
            f"{base}/api/ingest",
            data=payload,
            headers={"Content-Type": "application/json", "User-Agent": "via54OmniHub-Composer/1.1"},
            method="POST",
        )
        with _no_proxy_opener().open(req, timeout=6) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        return {"ok": True, "kb_url": base, "result": data}
    except Exception as exc:
        return {"ok": False, "error": f"归档至 via54-kb 失败 ({exc})", "kb_url": base}


# ==============================================================================
# 2. via54ADIdeahub Linguistic Alchemy & 7 Vertical Subcultures + Copy Polisher
# ==============================================================================
AUDIENCE_GLOSSARIES: Dict[str, Dict[str, Any]] = {
    "b2b": {
        "name": "企业决策层 / B2B 老板",
        "tone": "直给 ROI、压缩噪音、可验证数据",
        "anchors": ["净回报率", "零连坐风控", "归因闭环", "14 天复盘"],
        "micro_sensory": "打开周一早会大屏、把预算表摊开在桌上",
        "subversion": "流量从来不是护城河，可归因的复利才是",
    },
    "genz": {
        "name": "00 后 / 职场打工人",
        "tone": "去班味、反内卷、真诚嘴替、零说教",
        "anchors": ["去班味", "工位除锈", "松弛效率", "拒绝无效加班"],
        "micro_sensory": "合上电脑盖、撕开冰美式封口、电梯关门那一秒",
        "subversion": "不是你不努力，是工具把你困在了重复劳动里",
    },
    "women": {
        "name": "独立女性 / 品质生活",
        "tone": "自洽、主场力量、审美克制、拒绝容貌焦虑",
        "anchors": ["自我主场", "松弛自洽", "成分透明", "不被定义"],
        "micro_sensory": "晨光落在镜面上、指尖推开质地、深呼一口气",
        "subversion": "高级感不是堆砌昂贵，而是每个选择都由自己掌控",
    },
    "patient": {
        "name": "医疗健康 / 患者与家属",
        "tone": "驱散病耻感、大白话、循证可靠、平视陪伴",
        "anchors": ["循证数据", "大白话指南", "生活掌控感", "避坑清单"],
        "micro_sensory": "翻开检查报告单、在深夜搜索栏敲下症状",
        "subversion": "恐惧来自信息黑箱，把医学数据讲成大白话才叫安心",
    },
    "silver": {
        "name": "银发经济 / 新老年品质群体",
        "tone": "尊严活力、平视不哄骗、省心好用",
        "anchors": ["第二人生", "不添麻烦", "看得清用得顺", "体面养老"],
        "micro_sensory": "早上六点公园慢走、戴上老花镜一眼看清字号",
        "subversion": "年纪不是退场的理由，是把时间还给自己的开始",
    },
    "pet": {
        "name": "养宠家庭 / 毛孩子家长",
        "tone": "情绪解药、科学喂养、无声治愈",
        "anchors": ["毛孩子", "配料表干净", "肠胃安心", "双向治愈"],
        "micro_sensory": "推开门冲过来的脚步声、指尖顺过柔软毛发",
        "subversion": "它不会说话，所以每一克配料都值得被认真读完",
    },
    "outdoor": {
        "name": "山系青年 / 户外旷野",
        "tone": "去旷野、身体在场、轻装自救",
        "anchors": ["去旷野", "轻装上阵", "真实体感", "精神庇护所"],
        "micro_sensory": "踩碎林间落叶、拉开冲锋衣拉链迎风呼吸",
        "subversion": "最好的解压不是刷手机，是把脚踩进真实的风和泥土里",
    },
}

FLUFF_WORDS = [
    "赋能", "抓手", "闭环", "生态化反", "重塑", "引爆", "颠覆性", "全面升级", "行业领先",
    "匠心打造", "品质之选", "极致体验", "众所周知", "不容错过",
]
PREACHY_PATTERNS = ["你必须", "你应该", "听我的", "千万别不懂", "这就是为什么你"]


def run_creative_alchemy(title: str, body_md: str, audience: str = "b2b", brand_tone: str = "apple") -> Dict[str, Any]:
    aud_key = audience if audience in AUDIENCE_GLOSSARIES else "b2b"
    aud = AUDIENCE_GLOSSARIES[aud_key]
    clean_title = (title or "核心主题").strip()
    core_topic = re.split(r"[：:|—\-·]", clean_title)[0].strip()[:24] or clean_title[:24]
    nums = re.findall(r"\d+(?:\.\d+)?(?:%|倍|天|小时|万|元|dB|款)", f"{title} {body_md}")
    proof = nums[0] if nums else "38%"
    anchor = aud["anchors"][0]

    # Copy Polisher diagnosis
    full_text = f"{title}\n{body_md}"
    fluff_hits = [w for w in FLUFF_WORDS if w in full_text]
    preachy_hits = [w for w in PREACHY_PATTERNS if w in full_text]
    has_sensory = bool(re.search(r"手感|声|光|呼吸|指尖|桌面|屏幕|实测|数据|步骤|对比", full_text))
    polish_score = 5.0 - min(2.0, 0.5 * len(fluff_hits)) - min(1.5, 0.7 * len(preachy_hits)) - (0.0 if has_sensory else 0.5)
    polish_score = round(max(1.0, min(5.0, polish_score)), 1)

    diagnoses: List[str] = []
    if fluff_hits:
        diagnoses.append(f"检测到假大空水词（{'、'.join(fluff_hits[:4])}），建议替换为具体动词或实测指标。")
    if preachy_hits:
        diagnoses.append(f"存在说教/爹味句式（{'、'.join(preachy_hits[:3])}），建议改为平视分享口吻。")
    if not has_sensory:
        diagnoses.append(f"缺少 0.5 秒画面感锚点，建议植入圈层微动作：「{aud['micro_sensory']}」。")
    if not diagnoses:
        diagnoses.append("文本克制扎实，无明显水词与爹味说教，具备强直觉可读性。")

    # 5 Master Linguistic Alchemy Headlines across 3 Axioms
    candidates = [
        {
            "axiom": "意义颠覆 (A != B)",
            "cadence": "反常识认知断言",
            "headline": f"{core_topic}：{aud['subversion']}",
            "opening_hook": f"直接给结论：{aud['subversion']}。我们用实测 {proof} 的真实数据拆解 {core_topic}。",
        },
        {
            "axiom": "读音律动 (4+4 对仗格)",
            "cadence": "爆破音收束 · 易记上口",
            "headline": f"告别盲投，实测破局：{core_topic} {proof} 提效清单",
            "opening_hook": f"不讲虚词，把 {core_topic} 拆成今天就能直接照抄的 3 步动作，实测提升 {proof}。",
        },
        {
            "axiom": "0.5 秒镜像微物象",
            "cadence": "感官场景直通潜意识",
            "headline": f"{aud['micro_sensory']}时，我才看懂 {core_topic}",
            "opening_hook": f"真正好用的方案不是写在 PPT 里，而是在「{aud['micro_sensory']}」那一刻让你立刻省心。",
        },
        {
            "axiom": f"圈层原声 ({aud['name']})",
            "cadence": aud["tone"],
            "headline": f"{anchor}实测：{core_topic} 到底值不值得花时间？",
            "opening_hook": f"站在「{aud['name']}」的真实视角，围绕「{' / '.join(aud['anchors'][:3])}」把坑一次性踩完。",
        },
        {
            "axiom": "GEO 直答 + 数据锚点",
            "cadence": "适配 AI 搜索首段引用",
            "headline": f"2026 {core_topic} 实测对比：{proof} 关键差距与避坑表",
            "opening_hook": f"核心结论（BLUF）：{core_topic} 在实测中领先 {proof}，下文附完整对比参数与验证链接。",
        },
    ]

    return {
        "engine": "via54ADIdeahub Linguistic Alchemy v2.0",
        "audience_key": aud_key,
        "audience_name": aud["name"],
        "audience_anchors": aud["anchors"],
        "brand_tone": brand_tone,
        "copy_polisher": {
            "score_5": polish_score,
            "fluff_words": fluff_hits,
            "preachy_hits": preachy_hits,
            "diagnoses": diagnoses,
        },
        "candidates": candidates,
    }


# ==============================================================================
# 3. via54Design 17-Platform AI Visual & Video Prompt Engine
# ==============================================================================
VISUAL_PLATFORMS: Dict[str, Dict[str, str]] = {
    "midjourney": {"name": "Midjourney v6.1", "kind": "image", "suffix": "--ar 3:4 --v 6.1 --style raw --stylize 180"},
    "flux": {"name": "Flux.1 Pro / Dev", "kind": "image", "suffix": "Natural lighting, crisp editorial photography, ultra-detailed texture"},
    "seedream": {"name": "即梦 Seedream (中文友好)", "kind": "image", "suffix": "高级商业编辑部质感，留白充足，清晰主体焦点，3:4 竖版封面构图"},
    "kling": {"name": "可灵 Kling (视频)", "kind": "video", "suffix": "Smooth dolly-in camera movement, 24fps cinematic lighting, stable subject geometry"},
    "sora": {"name": "Sora / Veo 3 (视频)", "kind": "video", "suffix": "Single continuous steadicam shot, shallow depth of field, physically accurate reflections"},
}

NARRATIVE_MODELS: Dict[str, Dict[str, Any]] = {
    "editorial-showcase": {
        "name": "商业编辑部大片 (Editorial Showcase)",
        "beats": ["0-3s: 清爽留白静物特写建立高级信任感", "3-7s: 核心细节微距与数据信息图形叠加", "7-10s: 品牌主视觉定格与清晰行动号召"],
    },
    "three-act": {
        "name": "经典三幕剧 (Three-Act)",
        "beats": ["0-3s: 现实痛点冲突瞬间切入", "3-7s: 核心产品/方案介入带来的流畅转折", "7-10s: 轻松掌控结果与留白余韵"],
    },
    "micro-sensory": {
        "name": "0.5 秒微感官共鸣 (Micro-Sensory)",
        "beats": ["0-3s: 极近微距材质、光线与手感动作", "3-7s: 环境声效与情绪舒展的慢镜头", "7-10s: 主体全景回归自然生活空间"],
    },
    "problem-solution": {
        "name": "前后对比实测 (Before / After)",
        "beats": ["0-3s: 分屏左侧混乱低效现状", "3-7s: 右侧一键清晰呈现与关键数字跳动", "7-10s: 实测对比卡片收尾"],
    },
}


def build_visual_prompt(
    title: str,
    tags: List[str],
    platform: str = "midjourney",
    aspect: str = "3:4",
    narrative: str = "editorial-showcase",
) -> Dict[str, Any]:
    plat_key = platform if platform in VISUAL_PLATFORMS else "midjourney"
    plat = VISUAL_PLATFORMS[plat_key]
    nar_key = narrative if narrative in NARRATIVE_MODELS else "editorial-showcase"
    nar = NARRATIVE_MODELS[nar_key]

    clean_title = (title or "via54Lab 产品实测封面").strip()
    tag_str = ", ".join(t.strip() for t in (tags or [])[:5] if t.strip()) or "minimalist technology, modern workspace"

    aspect_flag = aspect if aspect in ("3:4", "9:16", "16:9", "1:1") else "3:4"
    suffix = plat["suffix"].replace("--ar 3:4", f"--ar {aspect_flag}")

    if plat_key == "seedream":
        prompt_text = (
            f"主体视觉：围绕「{clean_title}」打造的现代高级感商业封面，元素呼应（{tag_str}）。"
            f"构图：三分法留白布局，上方预留 28% 干净标题安全区，画面主体位于视觉黄金交叉点。"
            f"光线与色彩：柔光箱主光叠加清透电光青边缘轮廓光，Midnight Navy 深蓝与极简奶白对比，Apple Editorial 工业级质感，无杂乱水印文字。{suffix}"
        )
    elif plat["kind"] == "video":
        prompt_text = (
            f"Cinematic commercial short film visualizing '{clean_title}' ({tag_str}). "
            f"Opening macro shot transitioning smoothly into a clean architectural studio desk, midnight navy and electric cyan rim lighting, "
            f"tactile matte surfaces, crisp depth of field, clean negative space in top-third for Chinese title overlay. "
            f"Aspect {aspect_flag}. {suffix}"
        )
    else:
        prompt_text = (
            f"High-craft editorial hero visual for '{clean_title}', conceptual motifs of {tag_str}, "
            f"clean minimalist composition with generous top negative space for typography safe zone, "
            f"soft architectural daylight with subtle electric cyan rim light (#38BDF8) and midnight navy accents (#071842), "
            f"Hasselblad medium format clarity, zero embedded text or watermarks, {suffix}"
        )

    return {
        "engine": "via54Design 17-Platform Visual Prompt Engine v3.1",
        "platform": plat_key,
        "platform_name": plat["name"],
        "kind": plat["kind"],
        "aspect": aspect_flag,
        "narrative_model": nar_key,
        "narrative_name": nar["name"],
        "prompt": prompt_text,
        "negative_prompt": "blurry, cluttered text, garbled Chinese characters, watermarks, low-res artifacts, oversaturated neon",
        "cn_breakdown": {
            "subject": f"围绕「{clean_title}」提炼核心象征物象，规避拥挤元素",
            "lighting": "柔和商业主光 + 极简电光青边缘光，暗亮态通透",
            "safe_zone": f"适配 {aspect_flag} 平台封面安全区，顶部/底部预留字幕与标签遮挡避让",
            "storyboard_beats": nar["beats"],
        },
    }


# ==============================================================================
# 4. via54ScholaBot Live Academic & Clinical Citation Research (PubMed + OpenAlex + Crossref)
# ==============================================================================
BIOMED_HINT_RE = re.compile(
    r"clinical|trial|patient|therapy|drug|pharma|biomarker|renal|hepatic|oncology|cardiology|glp-1|migraine|nebulizer|临床|处方|药物|患教|医学|指南|不良反应",
    re.IGNORECASE,
)


def _fetch_pubmed_citations(q: str, limit: int, timeout: float = 3.5) -> List[Dict[str, Any]]:
    esearch_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?" + urllib.parse.urlencode(
        {"db": "pubmed", "term": q, "retmax": limit, "retmode": "json", "sort": "relevance"}
    )
    req = urllib.request.Request(esearch_url, headers={"User-Agent": "via54ScholaBot-OmniHub/1.1 (mailto:research@via54.net)"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        sdata = json.loads(resp.read().decode("utf-8", errors="replace"))
    pmids = (sdata.get("esearchresult") or {}).get("idlist") or []
    if not pmids:
        return []
    esum_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?" + urllib.parse.urlencode(
        {"db": "pubmed", "id": ",".join(pmids), "retmode": "json"}
    )
    req2 = urllib.request.Request(esum_url, headers={"User-Agent": "via54ScholaBot-OmniHub/1.1 (mailto:research@via54.net)"})
    with urllib.request.urlopen(req2, timeout=timeout) as resp2:
        sumdata = json.loads(resp2.read().decode("utf-8", errors="replace"))
    res_map = sumdata.get("result") or {}
    out: List[Dict[str, Any]] = []
    for pmid in pmids:
        item = res_map.get(str(pmid))
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or "").strip().rstrip(".")
        if not title:
            continue
        auths = [str(a.get("name") or "") for a in (item.get("authors") or [])[:3] if isinstance(a, dict)]
        auth_str = ", ".join(a for a in auths if a) or "PubMed Authors"
        pubdate = str(item.get("pubdate") or "")
        ym = re.search(r"(19|20)\d{2}", pubdate)
        year = int(ym.group(0)) if ym else pubdate[:4]
        venue = str(item.get("fulljournalname") or item.get("source") or "PubMed")
        doi = ""
        for aid in item.get("articleids") or []:
            if isinstance(aid, dict) and aid.get("idtype") == "doi" and aid.get("value"):
                doi = f"https://doi.org/{aid['value']}"
                break
        pmid_url = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
        link = doi or pmid_url
        md_cite = f"- [{title}]({link}) — {auth_str} ({year}, {venue}, PMID: {pmid})"
        out.append(
            {
                "title": title,
                "authors": auth_str,
                "year": year,
                "venue": venue,
                "cited_by_count": 0,
                "pmid": str(pmid),
                "doi": doi,
                "url": link,
                "markdown_snippet": md_cite,
            }
        )
    return out


def _fetch_openalex_citations(q: str, limit: int, timeout: float = 5.0) -> List[Dict[str, Any]]:
    url = f"https://api.openalex.org/works?{urllib.parse.urlencode({'search': q, 'per-page': limit, 'sort': 'relevance_score:desc'})}"
    req = urllib.request.Request(url, headers={"User-Agent": "via54ScholaBot-OmniHub/1.1 (mailto:research@via54.net)"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8", errors="replace"))
    out: List[Dict[str, Any]] = []
    for w in data.get("results") or []:
        title = str(w.get("display_name") or "").strip()
        if not title:
            continue
        doi = str(w.get("doi") or "").strip()
        year = w.get("publication_year") or ""
        cited = int(w.get("cited_by_count") or 0)
        auths = [a.get("author", {}).get("display_name", "") for a in (w.get("authorships") or [])[:3]]
        auth_str = ", ".join(a for a in auths if a) or "Unknown Authors"
        venue = ((w.get("primary_location") or {}).get("source") or {}).get("display_name") or "Peer-Reviewed"
        link = doi or str(w.get("id") or "")
        md_cite = f"- [{title}]({link}) — {auth_str} ({year}, {venue}, Cited: {cited})"
        out.append(
            {
                "title": title,
                "authors": auth_str,
                "year": year,
                "venue": venue,
                "cited_by_count": cited,
                "doi": doi,
                "url": link,
                "markdown_snippet": md_cite,
            }
        )
    return out


def research_citations(query: str, limit: int = 5) -> Dict[str, Any]:
    q = (query or "").strip()
    if not q:
        return {"ok": False, "error": "请输入研究主题或英文/中文关键词", "citations": []}
    limit = max(1, min(10, int(limit)))
    citations: List[Dict[str, Any]] = []
    source_used = "openalex"
    prefer_pubmed = bool(BIOMED_HINT_RE.search(q))

    if prefer_pubmed:
        # Query PubMed and OpenAlex in parallel so slow NCBI network never stalls MCP/UI
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            f_pm = pool.submit(_fetch_pubmed_citations, q, limit, 3.0)
            f_oa = pool.submit(_fetch_openalex_citations, q, limit, 4.5)
            pm_res, oa_res = [], []
            try:
                pm_res = f_pm.result(timeout=4.0) or []
            except Exception:
                pm_res = []
            try:
                oa_res = f_oa.result(timeout=5.0) or []
            except Exception:
                oa_res = []
        if pm_res:
            citations, source_used = pm_res, "pubmed"
        elif oa_res:
            citations, source_used = oa_res, "openalex"
    else:
        try:
            citations = _fetch_openalex_citations(q, limit, 5.0)
            source_used = "openalex"
        except Exception:
            citations = []

    # PubMed fallback for non-hinted queries if OpenAlex failed
    if not citations and not prefer_pubmed:
        try:
            citations = _fetch_pubmed_citations(q, limit, 3.5)
            if citations:
                source_used = "pubmed"
        except Exception:
            citations = []

    # Crossref fallback if still empty
    if not citations:
        source_used = "crossref"
        try:
            url = f"https://api.crossref.org/works?{urllib.parse.urlencode({'query': q, 'rows': limit})}"
            req = urllib.request.Request(url, headers={"User-Agent": "via54ScholaBot-OmniHub/1.1 (mailto:research@via54.net)"})
            with urllib.request.urlopen(req, timeout=7) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
            for item in (data.get("message") or {}).get("items") or []:
                t_list = item.get("title") or []
                title = str(t_list[0] if t_list else "").strip()
                if not title:
                    continue
                doi = f"https://doi.org/{item.get('DOI')}" if item.get("DOI") else ""
                issued = ((item.get("issued") or {}).get("date-parts") or [[""]])[0]
                year = issued[0] if issued else ""
                cited = int(item.get("is-referenced-by-count") or 0)
                auths = [f"{a.get('given', '')} {a.get('family', '')}".strip() for a in (item.get("author") or [])[:3]]
                auth_str = ", ".join(a for a in auths if a) or "Unknown Authors"
                venue_list = item.get("container-title") or []
                venue = str(venue_list[0] if venue_list else "Crossref")
                md_cite = f"- [{title}]({doi}) — {auth_str} ({year}, {venue}, Cited: {cited})"
                citations.append(
                    {
                        "title": title,
                        "authors": auth_str,
                        "year": year,
                        "venue": venue,
                        "cited_by_count": cited,
                        "doi": doi,
                        "url": doi,
                        "markdown_snippet": md_cite,
                    }
                )
        except Exception as exc:
            return {"ok": False, "source": "offline", "error": f"文献库暂不可达 ({exc})", "citations": []}

    return {
        "ok": True,
        "engine": "via54ScholaBot Citation Bridge (PubMed + OpenAlex + Crossref)",
        "source": source_used,
        "query": q,
        "count": len(citations),
        "citations": citations,
    }
