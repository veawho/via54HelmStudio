#!/usr/bin/env python3
"""
M1: via54 Omni-Composer — Standalone Multi-Platform Content Authoring, Title/Tag Workshop & 14-Platform Native Preview.
Can run 100% standalone OR mounted inside M0 hub-core at /m/composer/.
Zero external dependencies (Python 3.10+ stdlib + SQLite WAL).
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import os
import re
import sqlite3
import sys
import time
import urllib.request
import uuid
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, urlencode, urlparse

from cover_engine import render_cover_svg
from ecosystem_engines import (
    AUDIENCE_GLOSSARIES,
    VISUAL_PLATFORMS,
    build_visual_prompt,
    kb_ingest_draft,
    kb_search,
    research_citations,
    run_creative_alchemy,
)
from variant_engine import generate_all_platform_variants

STATIC_DIR = Path(__file__).resolve().parent / "static"
SHARED_DIR = Path(__file__).resolve().parent.parent / "shared"
if str(SHARED_DIR) not in sys.path:
    sys.path.insert(0, str(SHARED_DIR))
import mcg_client as mcg_core

PLATFORM_SPECS: Dict[str, Dict[str, Any]] = {
    "independent_site": {
        "name": "独立站 / 大型官网",
        "article_format": "SSR 深度博客 / GEO 支柱页",
        "group": "site",
        "aspect": "16:9",
        "title_max": 60,
        "body_max": 50000,
        "tag_max": 8,
        "preview_kind": "serp_geo",
        "tier": "l1_official_api",
    },
    "wechat_oa": {
        "name": "微信公众号",
        "article_format": "公众号深度图文长文",
        "group": "cn_article",
        "aspect": "2.35:1",
        "title_max": 64,
        "body_max": 20000,
        "tag_max": 5,
        "preview_kind": "wechat_phone",
        "tier": "l1_official_api",
    },
    "xiaohongshu": {
        "name": "小红书",
        "article_format": "3:4 图文笔记 / 深度测评",
        "group": "cn_social",
        "aspect": "3:4",
        "title_max": 20,
        "body_max": 1000,
        "tag_max": 10,
        "preview_kind": "xhs_card",
        "tier": "l2_browser_handoff",
    },
    "douyin": {
        "name": "抖音",
        "article_format": "抖音图文 / 短视频口播稿",
        "group": "cn_video",
        "aspect": "9:16",
        "title_max": 30,
        "body_max": 1000,
        "tag_max": 5,
        "preview_kind": "vertical_916",
        "tier": "l2_browser_handoff",
    },
    "wechat_channels": {
        "name": "微信视频号",
        "article_format": "视频号图文 / 社交转发干货稿",
        "group": "cn_video",
        "aspect": "9:16",
        "title_max": 30,
        "body_max": 1000,
        "tag_max": 5,
        "preview_kind": "vertical_916",
        "tier": "l2_browser_handoff",
    },
    "kuaishou": {
        "name": "快手",
        "article_format": "快手图文笔记 / 多卡滑卡长文",
        "group": "cn_social",
        "aspect": "3:4",
        "title_max": 28,
        "body_max": 2000,
        "tag_max": 5,
        "preview_kind": "kuaishou_cards",
        "tier": "l2_browser_handoff",
    },
    "bilibili": {
        "name": "B站 (Bilibili)",
        "article_format": "B站专栏长文 / 硬核测评稿",
        "group": "cn_video",
        "aspect": "16:9",
        "title_max": 80,
        "body_max": 2000,
        "tag_max": 10,
        "preview_kind": "video_169",
        "tier": "l2_browser_handoff",
    },
    "tiktok": {
        "name": "TikTok",
        "article_format": "Photo Mode 图文滑卡 / Search SEO Caption",
        "group": "global_social",
        "aspect": "3:4",
        "title_max": 70,
        "body_max": 2200,
        "tag_max": 8,
        "preview_kind": "tiktok_photo_mode",
        "tier": "l1_official_api",
    },
    "youtube": {
        "name": "YouTube",
        "article_format": "YouTube 深度口播稿 / 社区长帖",
        "group": "global_video",
        "aspect": "16:9",
        "title_max": 100,
        "body_max": 5000,
        "tag_max": 15,
        "preview_kind": "video_169",
        "tier": "l1_official_api",
    },
    "facebook": {
        "name": "Facebook",
        "article_format": "原生长帖 / 多图图文 / Group 深度帖 (Link-in-Comments)",
        "group": "global_social",
        "aspect": "1.91:1",
        "title_max": 75,
        "body_max": 63206,
        "tag_max": 5,
        "preview_kind": "facebook_native",
        "tier": "l1_official_api",
    },
    "x": {
        "name": "X (Twitter)",
        "article_format": "X Articles 长文 / Threads 串推 (Link-in-Reply)",
        "group": "global_social",
        "aspect": "16:9",
        "title_max": 110,
        "body_max": 280,
        "tag_max": 3,
        "preview_kind": "x_thread",
        "tier": "l1_official_api",
    },
    "zhihu": {
        "name": "知乎",
        "article_format": "知乎专业回答 / 专栏长文",
        "group": "cn_article",
        "aspect": "16:9",
        "title_max": 50,
        "body_max": 30000,
        "tag_max": 5,
        "preview_kind": "article_card",
        "tier": "l2_browser_handoff",
    },
    "juejin": {
        "name": "掘金",
        "article_format": "掘金技术长文 / Benchmark 复盘",
        "group": "cn_article",
        "aspect": "16:9",
        "title_max": 60,
        "body_max": 50000,
        "tag_max": 3,
        "preview_kind": "article_card",
        "tier": "l2_browser_handoff",
    },
    "reddit": {
        "name": "Reddit",
        "article_format": "Reddit 社区深度长帖 (Anti-Shill)",
        "group": "global_community",
        "aspect": "16:9",
        "title_max": 300,
        "body_max": 40000,
        "tag_max": 1,
        "preview_kind": "reddit_post",
        "tier": "l1_official_api",
    },
}

AD_LAW_FORBIDDEN = [
    "全网第一",
    "国家级",
    "世界第一",
    "销量第一",
    "100%有效",
    "绝对有效",
    "绝对根治",
    "根治痛风",
    "彻底治愈",
    "永不复发",
    "无副作用",
    "零副作用",
    "特效药",
    "神药",
    "替代医生",
    "自行停药",
    "终极神器",
    "包治百病",
    "全网最低",
    "史上最强",
    "独家唯一",
    "保证排名第一",
    "guaranteed #1",
    # CSRC Securities / Financial Compliance Redlines (券商/基金/投顾通用合规)
    "稳赚不赔",
    "保本保收益",
    "保证收益",
    "承诺收益",
    "必涨",
    "内幕消息",
    "零风险高回报",
    "翻倍牛股",
]

RX_MEDICAL_HINT_WORDS = ("处方药", "临床试验", "适应症", "不良反应", "用法用量", "处方")
FIN_SECURITIES_HINT_WORDS = ("证券", "股票", "基金", "ETF", "投顾", "研报", "理财", "年化收益", "港股", "A股", "债券")

# Medical & financial safety terms that are redlines when advocated affirmatively ("可自行停药" / "内幕消息"),
# but REQUIRED compliant warnings when negated ("切勿自行停药" / "不承诺保本保收益" / "切勿轻信内幕消息").
NEGATABLE_MEDICAL_REDLINES = {"自行停药", "替代医生", "保本保收益", "保证收益", "承诺收益", "内幕消息", "稳赚不赔"}
NEGATION_PREFIX_RE = re.compile(r"(?:切勿|切忌|不要|不可|不能|严禁|禁止|不得|避免|请勿|切不可|勿|不承诺|不保证|绝不|非|切勿轻信|严防|警惕|拒绝)\s*$")


def _has_affirmative_redline(text: str, term: str) -> bool:
    tl = text.lower()
    wl = term.lower()
    if wl not in tl:
        return False
    if term not in NEGATABLE_MEDICAL_REDLINES:
        return True
    start = 0
    while True:
        idx = tl.find(wl, start)
        if idx == -1:
            return False
        prefix = text[max(0, idx - 8) : idx]
        if not NEGATION_PREFIX_RE.search(prefix):
            return True
        start = idx + len(wl)

CLICKBAIT_PATTERNS = [
    r"震惊[!！]",
    r"不看后悔",
    r"99%的人都不知道",
    r"URGENT!!!",
    r"YOU WON'T BELIEVE",
]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def infer_brand_id(*parts: str) -> str:
    hay = " ".join(str(p or "") for p in parts).lower()
    if any(k in hay for k in ("acme_health", "acme health")):
        return "acme_health_cn"
    if any(k in hay for k in ("nova_ev", "novaev")):
        return "nova_ev_global"
    if any(k in hay for k in ("crest_fin", "crest wealth")):
        return "crest_fin_cn"
    if any(k in hay for k in ("lumina_home", "lumina")):
        return "lumina_home_cn"
    if any(k in hay for k in ("apex_b2b", "apexequip")):
        return "apex_b2b_export"
    return ""


def init_db(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS contents (
            content_id TEXT PRIMARY KEY,
            campaign_id TEXT NOT NULL,
            title TEXT NOT NULL,
            subtitle TEXT DEFAULT '',
            body_md TEXT NOT NULL,
            tags_json TEXT NOT NULL,
            cover_url TEXT DEFAULT '',
            target_url TEXT DEFAULT '',
            platforms_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    cols = {r[1] for r in conn.execute("PRAGMA table_info(contents)").fetchall()}
    for col, ddl in (
        ("brand_id", "TEXT DEFAULT ''"),
        ("approval_status", "TEXT DEFAULT 'draft'"),
        ("reviewer_note", "TEXT DEFAULT ''"),
        ("reviewed_at", "TEXT DEFAULT ''"),
    ):
        if col not in cols:
            conn.execute(f"ALTER TABLE contents ADD COLUMN {col} {ddl}")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS media_assets (
            asset_id TEXT PRIMARY KEY,
            brand_id TEXT DEFAULT '',
            filename TEXT NOT NULL,
            stored_name TEXT NOT NULL,
            mime_type TEXT NOT NULL,
            size_bytes INTEGER DEFAULT 0,
            asset_type TEXT DEFAULT 'real_shot',
            caption TEXT DEFAULT '',
            created_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS content_revisions (
            rev_id TEXT PRIMARY KEY,
            content_id TEXT NOT NULL,
            title TEXT NOT NULL,
            subtitle TEXT DEFAULT '',
            body_md TEXT NOT NULL,
            tags_json TEXT NOT NULL,
            target_url TEXT DEFAULT '',
            platforms_json TEXT NOT NULL,
            saved_at TEXT NOT NULL
        )
        """
    )
    for cid, camp, title, turl in conn.execute("SELECT content_id, campaign_id, title, target_url FROM contents WHERE COALESCE(brand_id,'')=''").fetchall():
        inferred = infer_brand_id(camp, title, turl)
        if inferred:
            conn.execute("UPDATE contents SET brand_id=? WHERE content_id=?", (inferred, cid))
    conn.commit()
    return conn


def markdown_to_inline_wechat_html(md: str) -> str:
    lines = md.splitlines()
    blocks: List[str] = []
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        esc = html.escape(line)
        esc = re.sub(r"\*\*(.+?)\*\*", r'<strong style="color:#0f172a;font-weight:700;">\1</strong>', esc)
        esc = re.sub(r"`([^`]+)`", r'<code style="background:#f1f5f9;padding:2px 5px;border-radius:4px;font-size:13px;">\1</code>', esc)
        if esc.startswith("### "):
            blocks.append(f'<h3 style="font-size:16px;font-weight:700;color:#1e293b;margin:16px 0 8px;">{esc[4:]}</h3>')
        elif esc.startswith("## "):
            blocks.append(f'<h2 style="font-size:18px;font-weight:700;color:#0f172a;border-left:4px solid #0284c7;padding-left:10px;margin:20px 0 10px;">{esc[3:]}</h2>')
        elif esc.startswith("# "):
            blocks.append(f'<h1 style="font-size:20px;font-weight:800;color:#0f172a;margin:12px 0 12px;">{esc[2:]}</h1>')
        elif esc.startswith("- ") or esc.startswith("* "):
            blocks.append(f'<p style="font-size:15px;line-height:1.8;color:#334155;margin:4px 0 4px 12px;">• {esc[2:]}</p>')
        else:
            blocks.append(f'<p style="font-size:15px;line-height:1.85;color:#334155;margin:10px 0;">{esc}</p>')
    return "\n".join(blocks)


def split_x_thread(title: str, body: str, tags: List[str], utm_url: str = "") -> List[str]:
    urls = list(dict.fromkeys(re.findall(r"https?://[^\s)\]>\"']+", body or "", re.I)))
    if utm_url and utm_url not in urls:
        urls.insert(0, utm_url)
    # Strip external URLs out of main tweets so X Heavy Ranker / Grok does not apply -14 outbound-link demotion
    main_clean = re.sub(r"\[([^\]]+)\]\(https?://[^)]+\)", r"\1", body or "")
    main_clean = re.sub(r"https?://[^\s)\]>\"']+", "", main_clean)
    clean = re.sub(r"[#*_`]+", "", main_clean).strip()
    paragraphs = [p.strip() for p in re.split(r"\n+", clean) if p.strip()]
    tag_str = " ".join(f"#{t.lstrip('#')}" for t in tags[:2])
    chunks: List[str] = []
    first = f"{title}\n\n{paragraphs[0] if paragraphs else ''}".strip()
    if len(first) <= 260:
        chunks.append(first)
        rest = paragraphs[1:]
    else:
        chunks.append(title[:260])
        rest = paragraphs
    buf = ""
    for p in rest:
        cand = (buf + "\n\n" + p).strip() if buf else p
        if len(cand) <= 255:
            buf = cand
        else:
            if buf:
                chunks.append(buf)
            while len(p) > 255:
                chunks.append(p[:255])
                p = p[255:]
            buf = p
    if buf:
        chunks.append(buf)
    if tag_str and chunks:
        if len(chunks[-1]) + len(tag_str) + 2 <= 275:
            chunks[-1] = f"{chunks[-1]}\n\n{tag_str}"
        else:
            chunks.append(tag_str)
    total = len(chunks)
    out = [f"[{i+1}/{total}] {c}" for i, c in enumerate(chunks)]
    if urls:
        out.append(f"[1st Reply · Link-in-Reply 规避主帖 -14 外链降权]\nFull guide & source: {urls[0]}")
    return out


def build_utm_url(target_url: str, platform: str, campaign_id: str, content_id: str) -> str:
    if not target_url:
        return ""
    sep = "&" if "?" in target_url else "?"
    qs = urlencode(
        {
            "utm_source": platform,
            "utm_medium": "article" if PLATFORM_SPECS.get(platform, {}).get("group") in ("site", "cn_article") else "social",
            "utm_campaign": campaign_id or "default",
            "utm_content": content_id or "draft",
        }
    )
    return f"{target_url}{sep}{qs}"


def run_preflight_audit(
    title: str,
    body_md: str,
    tags: List[str],
    platforms: List[str],
) -> Dict[str, Any]:
    issues: List[Dict[str, str]] = []
    # 1. Platform constraint checks (deduplicated preserving order)
    unique_platforms = list(dict.fromkeys(platforms))
    for p in unique_platforms:
        spec = PLATFORM_SPECS.get(p)
        if not spec:
            issues.append({"severity": "warn", "scope": p, "message": f"未知平台适配器: {p}"})
            continue
        if len(title) > spec["title_max"]:
            issues.append(
                {
                    "severity": "warn",
                    "scope": p,
                    "message": f"{spec['name']} 标题超限: {len(title)}/{spec['title_max']} 字符（生成多端变体时将自动精简）",
                }
            )
        if p != "x" and len(body_md) > spec["body_max"]:
            issues.append(
                {
                    "severity": "warn",
                    "scope": p,
                    "message": f"{spec['name']} 正文超限: {len(body_md)}/{spec['body_max']} 字符，发布时需截断或转长图文",
                }
            )
        if len(tags) > spec["tag_max"]:
            issues.append(
                {
                    "severity": "warn",
                    "scope": p,
                    "message": f"{spec['name']} 标签超限: {len(tags)}/{spec['tag_max']} 个",
                }
            )
        if p == "reddit" and any(k in body_md.lower() for k in ("buy now", "limited discount", "立即下单", "加微信")):
            issues.append(
                {
                    "severity": "warn",
                    "scope": "reddit",
                    "message": "Reddit 社区对硬广词极度敏感，建议改写为客观技术复盘/案例口吻",
                }
            )
        main_part = re.split(r"(?im)^\s*(?:---\s*)?(?:1st\s*reply|reply\s*1|首条评论|评论区外链|link\s+in\s+(?:comments?|reply))[:：\s]", body_md, maxsplit=1)[0]
        has_url_main = bool(re.search(r"https?://|www\.[a-z0-9-]+\.[a-z]{2,}", main_part, re.I))
        if p == "x" and has_url_main:
            issues.append(
                {
                    "severity": "warn",
                    "scope": "x",
                    "message": "X (Twitter) 2026 Grok/Heavy Ranker 对主帖外链强降权 (-14)：请将链接移至首条 Reply (Link-in-Reply) 或改发原生 X Articles",
                }
            )
        if p == "facebook" and has_url_main:
            issues.append(
                {
                    "severity": "warn",
                    "scope": "facebook",
                    "message": "Facebook/Meta WHALE 算法对主帖外链卡片强降权 (-12)：请将完整图文干货留在主帖，链接改放首条评论 (Link-in-Comments)",
                }
            )
        if p == "tiktok" and has_url_main:
            issues.append(
                {
                    "severity": "warn",
                    "scope": "tiktok",
                    "message": "TikTok Photo Mode / Caption 中的裸露 URL 不可点击且削弱推荐权重 (-8)：请移除正文链接改用 Link-in-Bio 或置顶评论",
                }
            )
        if p == "kuaishou" and (has_url_main or re.search(r"(?:加微|加v|vx|wx|威信|微信联系|私聊领|公众号搜索|微信号)", main_part, re.I)):
            issues.append(
                {
                    "severity": "warn",
                    "scope": "kuaishou",
                    "message": "快手图文 OneRec-V2 严打正文外链与微信硬导流 (-10)：请移除正文导流词并改由置顶评论或主页简介承接",
                }
            )

    # 2. Ad-Law & Clickbait Risk Gate (with negation-aware medical safety handling)
    full_text = f"{title}\n{body_md}"
    ad_hits = [w for w in AD_LAW_FORBIDDEN if _has_affirmative_redline(full_text, w)]
    for w in ad_hits:
        issues.append({"severity": "error", "scope": "ad_law", "message": f"命中广告法/医药合规违禁绝对化用语: '{w}'"})
    if any(k in full_text for k in RX_MEDICAL_HINT_WORDS):
        if not any(d in full_text for d in ("医生", "药师", "医嘱", "医疗专业人士")):
            issues.append({"severity": "warn", "scope": "pharma_rx", "message": "涉及医药/处方药疾病科普，建议补充「请在医生或药师指导下合理用药」合规声明，避免公域直接诱导购药"})
    if any(k in full_text for k in FIN_SECURITIES_HINT_WORDS):
        if not any(d in full_text for d in ("投资有风险", "股市有风险", "风险提示", "不构成投资建议", "投资需谨慎")):
            issues.append({"severity": "warn", "scope": "fin_csrc", "message": "涉及证券/金融投教与研报内容，按证监会合规要求须补充「市场有风险，投资需谨慎；本文仅供参考，不构成投资建议」风险提示"})
    cb_hits = [pat for pat in CLICKBAIT_PATTERNS if re.search(pat, title, re.IGNORECASE)]
    for pat in cb_hits:
        issues.append({"severity": "warn", "scope": "clickbait", "message": f"标题疑似低质标题党模式 ({pat})，可能触发推荐限流"})

    # 3. KDD GEO-Bench Citability Heuristics (multi-industry: pharma, auto, finance, appliances, B2B export)
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", body_md.strip()) if p.strip()]
    first_para = paragraphs[0] if paragraphs else ""
    has_bluf = 40 <= len(first_para) <= 320 and not first_para.startswith("#")
    stat_matches = re.findall(
        r"\d+(?:\.\d+)?\s*(?:%|μmol/L|umol/L|mmol/L|mg/dL|mg|mcg|mL|ml|dB|Hz|ms|kWh|kW|km|N·m|nit|USD|EUR|RMB|CNY|FOB|CIF|bp|倍|天|周|个月|小时|万|亿|元|片|粒|盒|例|寸|英寸|分区|L|升|座|人/时|m²)",
        body_md,
        re.IGNORECASE,
    )
    has_stats = len(stat_matches) >= 2
    has_citations = bool(
        re.search(
            r"https?://|\[[^\]]+\]\(https?://|来源|研究|指南|临床|循证|研报|公告|年报|benchmark|RFC|KDD|ICLR|PMID|DOI|NEJM|Lancet|PubMed|Cochrane|EULAR|ACR|WLTP|CLTC|Euro NCAP|ASTM|EN13814|TUV|CE|CSRC|Wind",
            body_md,
            re.IGNORECASE,
        )
    )
    has_structure = bool(re.search(r"^##\s+|\|.+\|", body_md, re.MULTILINE))

    geo_score = 30
    geo_tips: List[str] = []
    if has_bluf:
        geo_score += 20
    else:
        geo_tips.append("补充 50–250 字首段直答（BLUF 结论），便于 AI 搜索引擎直接抽取引用。")
    if has_stats:
        geo_score += 20
    else:
        geo_tips.append("至少加入 2 组可验证的量化数据/对比指标（KDD GEO-Bench 实证统计信号可提升引用率）。")
    if has_citations:
        geo_score += 15
    else:
        geo_tips.append("添加第三方权威信源/论文/官方文档链接，提升 AI 实体核验置信度。")
    if has_structure:
        geo_score += 15
    else:
        geo_tips.append("使用二级标题（##）或 Markdown 对比表格增强语义切块。")

    error_count = sum(1 for i in issues if i["severity"] == "error")
    primary_plat = platforms[0] if platforms else "independent_site"
    mcg_res = mcg_core.evaluate_content_mcg(title, body_md, tags=tags, platform=primary_plat)
    return {
        "passed": error_count == 0,
        "error_count": error_count,
        "warn_count": sum(1 for i in issues if i["severity"] == "warn"),
        "geo_citability_score": min(100, geo_score),
        "geo_signals": {
            "bluf_answer": has_bluf,
            "statistics_count": len(stat_matches),
            "has_citations": has_citations,
            "has_structure": has_structure,
        },
        "geo_recommendations": geo_tips,
        "ad_law_hits": ad_hits,
        "issues": issues,
        "mcg_core": {
            "algo_version": mcg_res["algo_version"],
            "mcg_composite": mcg_res["mcg_composite"],
            "psych_score": mcg_res["psychology"]["psych_score"],
            "real_sense_score": mcg_res["psychology"]["dimensions"]["real_sense_authenticity"]["score"],
            "platform_fit_score": mcg_res["platform_fit"]["fit_score"],
            "article_format": mcg_res["platform_fit"].get("article_format", ""),
            "article_rule_delta": mcg_res["platform_fit"].get("article_rule_delta", 0),
            "article_rules": mcg_res["platform_fit"].get("article_rules", []),
            "geo_2026_score": mcg_res["geo_2026"]["geo_2026_score"],
            "slop_hits": mcg_res["psychology"]["slop_hits"],
            "recommendations": mcg_res["recommendations"],
        },
    }


def render_platform_preview(payload: Dict[str, Any]) -> Dict[str, Any]:
    platform = str(payload.get("platform") or "xiaohongshu")
    spec = PLATFORM_SPECS.get(platform, PLATFORM_SPECS["independent_site"])
    title = str(payload.get("title") or "未命名内容")
    body_md = str(payload.get("body_md") or "")
    tags = [str(t).strip().lstrip("#") for t in (payload.get("tags") or []) if str(t).strip()]
    campaign_id = str(payload.get("campaign_id") or "cmp_default")
    content_id = str(payload.get("content_id") or "cnt_preview")
    target_url = str(payload.get("target_url") or "")

    utm_url = build_utm_url(target_url, platform, campaign_id, content_id)
    effective_title = title[: spec["title_max"]].rstrip("：:，,、") if len(title) > spec["title_max"] else title
    effective_tags = tags[: spec["tag_max"]]

    result: Dict[str, Any] = {
        "platform": platform,
        "platform_name": spec["name"],
        "tier": spec["tier"],
        "preview_kind": spec["preview_kind"],
        "aspect_ratio": spec["aspect"],
        "title_length": len(title),
        "title_limit": spec["title_max"],
        "title_truncated": len(title) > spec["title_max"],
        "effective_title": effective_title,
        "effective_tags": effective_tags,
        "body_length": len(body_md),
        "body_limit": spec["body_max"],
        "utm_url": utm_url,
    }

    if platform == "wechat_oa":
        result["wechat_inline_html"] = markdown_to_inline_wechat_html(body_md)
    elif platform == "x":
        result["thread_tweets"] = split_x_thread(title, body_md, effective_tags, utm_url=utm_url)
    elif platform in ("kuaishou", "tiktok"):
        clean_no_url = re.sub(r"https?://[^\s)\]>\"']+", "", body_md)
        raw_blocks = [re.sub(r"^[#\-*•\d\.\)、\s]+", "", p).strip() for p in re.split(r"\n+", clean_no_url) if len(p.strip()) >= 6]
        slides = raw_blocks[:6] if len(raw_blocks) >= 3 else [effective_title, clean_no_url[:140] or "核心实测痛点与数据对照", "收藏备用 · 评论区互动"]
        result["carousel_cards"] = [{"index": i + 1, "text": s[:150]} for i, s in enumerate(slides)]
        result["link_policy"] = "Link-in-Bio / 置顶评论承接（正文零裸链）" if platform == "tiktok" else "置顶评论 / 主页简介承接（严禁正文硬导流）"
        result["has_url_warning"] = bool(re.search(r"https?://", body_md, re.I))
    elif platform == "facebook":
        urls = list(dict.fromkeys(re.findall(r"https?://[^\s)\]>\"']+", body_md, re.I)))
        if utm_url and utm_url not in urls:
            urls.insert(0, utm_url)
        native_main = re.sub(r"https?://[^\s)\]>\"']+", "", body_md).strip()
        result["native_main_post"] = native_main[:900]
        result["link_in_comments"] = urls[0] if urls else "(首条评论粘贴文章链接，规避 Meta 外链卡片 -12 降权)"
        result["has_url_warning"] = bool(re.search(r"https?://", body_md, re.I))
    elif platform == "independent_site":
        first_para = next((p.strip() for p in re.split(r"\n\s*\n", body_md) if p.strip() and not p.strip().startswith("#")), "")
        result["serp_snippet"] = first_para[:155]
        result["json_ld"] = {
            "@context": "https://schema.org",
            "@type": "Article",
            "headline": effective_title,
            "keywords": ", ".join(effective_tags),
            "description": first_para[:160],
            "url": utm_url or "https://example.com/articles/" + content_id,
        }
        result["llms_txt_entry"] = f"- [{effective_title}]({utm_url or '/articles/' + content_id}): {first_para[:120]}"
    elif spec["preview_kind"] == "vertical_916":
        result["safe_zone_guide"] = {
            "top_status_bar_pct": 12,
            "right_action_bar_pct": 15,
            "bottom_caption_bar_pct": 24,
            "caption_preview": f"{effective_title} " + " ".join(f"#{t}" for t in effective_tags),
        }
    return result


class ComposerApp:
    def __init__(self, db_path: Path, hub_url: str = "") -> None:
        self.conn = init_db(db_path)
        self.db_path = db_path
        self.media_dir = db_path.parent / "media"
        self.media_dir.mkdir(parents=True, exist_ok=True)
        self.hub_url = hub_url.rstrip("/")

    def emit_hub_event(self, ev_type: str, content_id: str, campaign_id: str, data: Dict[str, Any], brand_id: str = "") -> bool:
        if not self.hub_url:
            return False
        payload = json.dumps(
            {
                "specversion": "1.0",
                "source": "composer",
                "type": ev_type,
                "time": utc_now(),
                "canonical": {"brand_id": brand_id, "campaign_id": campaign_id, "content_id": content_id},
                "data": data,
            }
        ).encode("utf-8")
        try:
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            req = urllib.request.Request(
                f"{self.hub_url}/api/v1/events",
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with opener.open(req, timeout=4) as resp:
                return 200 <= resp.status < 300
        except Exception:
            return False

    def save_content(self, body: Dict[str, Any]) -> Dict[str, Any]:
        cid = str(body.get("content_id") or f"cnt_{uuid.uuid4().hex[:10]}")
        campaign_id = str(body.get("campaign_id") or "cmp_default")
        title = str(body.get("title") or "").strip()
        if not title:
            raise ValueError("title is required")
        subtitle = str(body.get("subtitle") or "")
        body_md = str(body.get("body_md") or "")
        tags = [str(t).strip().lstrip("#") for t in (body.get("tags") or []) if str(t).strip()]
        cover_url = str(body.get("cover_url") or "")
        target_url = str(body.get("target_url") or "")
        brand_id = str(body.get("brand_id") or "").strip()
        if not brand_id or brand_id == "all":
            brand_id = infer_brand_id(campaign_id, title, target_url, " ".join(tags))
        platforms = [str(p) for p in (body.get("platforms") or ["independent_site", "xiaohongshu", "wechat_oa"])]
        now = utc_now()

        self.conn.execute(
            """
            INSERT INTO contents (content_id, campaign_id, title, subtitle, body_md, tags_json, cover_url, target_url, platforms_json, created_at, updated_at, brand_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(content_id) DO UPDATE SET
                campaign_id=excluded.campaign_id,
                title=excluded.title,
                subtitle=excluded.subtitle,
                body_md=excluded.body_md,
                tags_json=excluded.tags_json,
                cover_url=excluded.cover_url,
                target_url=excluded.target_url,
                platforms_json=excluded.platforms_json,
                brand_id=COALESCE(NULLIF(excluded.brand_id,''), contents.brand_id),
                updated_at=excluded.updated_at
            """,
            (cid, campaign_id, title, subtitle, body_md, json.dumps(tags, ensure_ascii=False), cover_url, target_url, json.dumps(platforms), now, now, brand_id),
        )
        rev_id = f"rev_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
        self.conn.execute(
            """
            INSERT INTO content_revisions (rev_id, content_id, title, subtitle, body_md, tags_json, target_url, platforms_json, saved_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (rev_id, cid, title, subtitle, body_md, json.dumps(tags, ensure_ascii=False), target_url, json.dumps(platforms), now),
        )
        self.conn.commit()
        audit = run_preflight_audit(title, body_md, tags, platforms)
        hub_emitted = self.emit_hub_event(
            "content.ready",
            cid,
            campaign_id,
            {
                "title": title,
                "tags": tags,
                "platforms": platforms,
                "geo_citability_score": audit["geo_citability_score"],
                "passed_preflight": audit["passed"],
            },
            brand_id=brand_id,
        )
        return {
            "content_id": cid,
            "brand_id": brand_id,
            "campaign_id": campaign_id,
            "title": title,
            "tags": tags,
            "platforms": platforms,
            "audit": audit,
            "hub_event_emitted": hub_emitted,
            "updated_at": now,
        }

    def list_contents(self, brand_id: str = "") -> List[Dict[str, Any]]:
        bf = brand_id.strip() if brand_id and brand_id != "all" else ""
        if bf:
            cur = self.conn.execute(
                "SELECT content_id, campaign_id, title, subtitle, body_md, tags_json, cover_url, target_url, platforms_json, updated_at, brand_id, COALESCE(approval_status,'draft'), COALESCE(reviewer_note,''), COALESCE(reviewed_at,'') FROM contents WHERE brand_id=? ORDER BY updated_at DESC LIMIT 100",
                (bf,),
            )
        else:
            cur = self.conn.execute(
                "SELECT content_id, campaign_id, title, subtitle, body_md, tags_json, cover_url, target_url, platforms_json, updated_at, brand_id, COALESCE(approval_status,'draft'), COALESCE(reviewer_note,''), COALESCE(reviewed_at,'') FROM contents ORDER BY updated_at DESC LIMIT 100"
            )
        rows = []
        for r in cur.fetchall():
            rows.append(
                {
                    "content_id": r[0],
                    "campaign_id": r[1],
                    "title": r[2],
                    "subtitle": r[3],
                    "body_md": r[4],
                    "tags": json.loads(r[5]),
                    "cover_url": r[6],
                    "target_url": r[7],
                    "platforms": json.loads(r[8]),
                    "updated_at": r[9],
                    "brand_id": r[10] or "",
                    "approval_status": r[11] or "draft",
                    "reviewer_note": r[12] or "",
                    "reviewed_at": r[13] or "",
                }
            )
        return rows

    def update_approval(self, content_id: str, body: Dict[str, Any]) -> Dict[str, Any]:
        status = str(body.get("status") or "").strip().lower()
        if status not in ("draft", "in_review", "approved", "rejected"):
            raise ValueError("status must be draft | in_review | approved | rejected")
        note = str(body.get("note") or "").strip()[:300]
        reviewer = str(body.get("reviewer") or "operator").strip()[:60]
        row = self.conn.execute("SELECT campaign_id, title, brand_id FROM contents WHERE content_id=?", (content_id,)).fetchone()
        if not row:
            raise KeyError("content not found")
        now = utc_now()
        self.conn.execute(
            "UPDATE contents SET approval_status=?, reviewer_note=?, reviewed_at=?, updated_at=? WHERE content_id=?",
            (status, note, now, now, content_id),
        )
        self.conn.commit()
        self.emit_hub_event(
            "content.approval_changed",
            content_id,
            row[0],
            {"title": row[1], "approval_status": status, "reviewer": reviewer, "note": note},
            brand_id=row[2] or "",
        )
        return {"ok": True, "content_id": content_id, "approval_status": status, "reviewer_note": note, "reviewed_at": now}

    def list_media(self, brand_id: str = "") -> List[Dict[str, Any]]:
        bf = brand_id.strip() if brand_id and brand_id != "all" else ""
        if bf:
            rows = self.conn.execute(
                "SELECT asset_id, brand_id, filename, stored_name, mime_type, size_bytes, asset_type, caption, created_at FROM media_assets WHERE brand_id=? OR brand_id='' ORDER BY created_at DESC LIMIT 80",
                (bf,),
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT asset_id, brand_id, filename, stored_name, mime_type, size_bytes, asset_type, caption, created_at FROM media_assets ORDER BY created_at DESC LIMIT 80"
            ).fetchall()
        return [
            {
                "asset_id": r[0], "brand_id": r[1] or "", "filename": r[2], "stored_name": r[3],
                "url": f"./api/v1/media/file/{r[3]}", "mime_type": r[4], "size_bytes": int(r[5] or 0),
                "asset_type": r[6] or "real_shot", "caption": r[7] or "", "created_at": r[8],
            }
            for r in rows
        ]

    def upload_media(self, body: Dict[str, Any]) -> Dict[str, Any]:
        orig_name = Path(str(body.get("filename") or "image.png")).name
        ext = Path(orig_name).suffix.lower()
        mime_map = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".svg": "image/svg+xml", ".gif": "image/gif"}
        if ext not in mime_map:
            raise ValueError("仅支持上传 .png / .jpg / .jpeg / .webp / .svg / .gif 图片素材")
        b64 = str(body.get("data_b64") or "").strip()
        if "," in b64 and b64.lower().startswith("data:"):
            b64 = b64.split(",", 1)[1]
        raw = base64.b64decode(b64)
        if not raw or len(raw) > 8 * 1024 * 1024:
            raise ValueError("图片大小须在 1B – 8MB 之间")
        aid = f"med_{uuid.uuid4().hex[:10]}"
        safe_stem = re.sub(r"[^a-zA-Z0-9_-]+", "_", Path(orig_name).stem)[:36] or "asset"
        stored_name = f"{aid}_{safe_stem}{ext}"
        dest = self.media_dir / stored_name
        dest.write_bytes(raw)
        bid = str(body.get("brand_id") or "").strip()
        if bid == "all":
            bid = ""
        atype = str(body.get("asset_type") or "real_shot").strip()
        if atype not in ("real_shot", "product_spec", "ai_gen"):
            atype = "real_shot"
        caption = str(body.get("caption") or orig_name).strip()[:160]
        now = utc_now()
        self.conn.execute(
            "INSERT INTO media_assets (asset_id, brand_id, filename, stored_name, mime_type, size_bytes, asset_type, caption, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (aid, bid, orig_name, stored_name, mime_map[ext], len(raw), atype, caption, now),
        )
        self.conn.commit()
        return {
            "ok": True, "asset_id": aid, "brand_id": bid, "filename": orig_name, "stored_name": stored_name,
            "url": f"./api/v1/media/file/{stored_name}", "mime_type": mime_map[ext], "size_bytes": len(raw),
            "asset_type": atype, "caption": caption, "created_at": now,
        }

    def delete_media(self, asset_id: str) -> bool:
        row = self.conn.execute("SELECT stored_name FROM media_assets WHERE asset_id=?", (asset_id,)).fetchone()
        if not row:
            return False
        try:
            (self.media_dir / row[0]).unlink(missing_ok=True)
        except Exception:
            pass
        self.conn.execute("DELETE FROM media_assets WHERE asset_id=?", (asset_id,))
        self.conn.commit()
        return True

    def analyze_mcg_prefer_m8(self, body: Dict[str, Any]) -> Dict[str, Any]:
        # Prefer pluggable M8 mcg-engine when mounted in Hub; fall back gracefully to local mcg_core
        if self.hub_url:
            try:
                opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                req = urllib.request.Request(
                    f"{self.hub_url}/m/mcg-engine/api/v1/analyze",
                    data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with opener.open(req, timeout=2.5) as resp:
                    if 200 <= resp.status < 300:
                        data = json.loads(resp.read().decode("utf-8"))
                        data["engine_source"] = "M8 mcg-engine (热权重)"
                        return data
            except Exception:
                pass
        res = mcg_core.evaluate_content_mcg(
            str(body.get("title") or ""),
            str(body.get("body") or body.get("body_md") or ""),
            tags=list(body.get("tags") or []),
            platform=str(body.get("platform") or "xiaohongshu"),
            industry_focus=str(body.get("industry_focus") or ""),
            has_jsonld=bool(body.get("has_jsonld", False)),
            has_llms_txt=bool(body.get("has_llms_txt", False)),
        )
        res["engine_source"] = res.get("engine_source") or "open-baseline-stub"
        return res

    def delete_content(self, content_id: str) -> bool:
        cur = self.conn.execute("DELETE FROM contents WHERE content_id=?", (content_id,))
        self.conn.execute("DELETE FROM content_revisions WHERE content_id=?", (content_id,))
        self.conn.commit()
        return cur.rowcount > 0

    def list_revisions(self, content_id: str) -> List[Dict[str, Any]]:
        cur = self.conn.execute(
            "SELECT rev_id, title, length(body_md), tags_json, saved_at FROM content_revisions WHERE content_id=? ORDER BY saved_at DESC LIMIT 30",
            (content_id,),
        )
        return [
            {
                "rev_id": r[0],
                "title": r[1],
                "chars": int(r[2] or 0),
                "tags": json.loads(r[3] or "[]"),
                "saved_at": r[4],
            }
            for r in cur.fetchall()
        ]

    def restore_revision(self, content_id: str, rev_id: str) -> Dict[str, Any]:
        row = self.conn.execute(
            "SELECT title, subtitle, body_md, tags_json, target_url, platforms_json FROM content_revisions WHERE content_id=? AND rev_id=?",
            (content_id, rev_id),
        ).fetchone()
        if not row:
            raise KeyError("revision not found")
        cur_row = self.conn.execute(
            "SELECT campaign_id, cover_url, brand_id FROM contents WHERE content_id=?",
            (content_id,),
        ).fetchone()
        camp_id = cur_row[0] if cur_row else "cmp_default"
        cover_url = cur_row[1] if cur_row else ""
        brand_id = cur_row[2] if cur_row else ""
        return self.save_content(
            {
                "content_id": content_id,
                "campaign_id": camp_id,
                "brand_id": brand_id,
                "cover_url": cover_url,
                "title": row[0],
                "subtitle": row[1],
                "body_md": row[2],
                "tags": json.loads(row[3] or "[]"),
                "target_url": row[4],
                "platforms": json.loads(row[5] or '["independent_site"]'),
            }
        )


def make_handler(app: ComposerApp):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            return

        def _send_json(self, code: int, data: Any) -> None:
            raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
            try:
                self.send_response(code)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
            except (BrokenPipeError, ConnectionResetError):
                return

        def _read_json(self) -> Dict[str, Any]:
            length = int(self.headers.get("Content-Length") or "0")
            raw = self.rfile.read(length) if length > 0 else b"{}"
            return json.loads(raw.decode("utf-8"))

        def do_OPTIONS(self) -> None:
            self.send_response(HTTPStatus.NO_CONTENT)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
            self.end_headers()

        def do_DELETE(self) -> None:
            path = urlparse(self.path).path
            if path.startswith("/api/v1/contents/"):
                cid = path[len("/api/v1/contents/") :].strip("/")
                if cid and app.delete_content(cid):
                    return self._send_json(200, {"deleted": cid})
                return self._send_json(404, {"error": "content not found"})
            if path.startswith("/api/v1/media/"):
                aid = path[len("/api/v1/media/") :].strip("/")
                if aid and app.delete_media(aid):
                    return self._send_json(200, {"deleted": aid})
                return self._send_json(404, {"error": "media not found"})
            self._send_json(404, {"error": "not found"})

        def do_GET(self) -> None:
            path = urlparse(self.path).path
            if path == "/health":
                return self._send_json(200, {"status": "ok", "module": "composer", "platforms": len(PLATFORM_SPECS)})
            if path == "/manifest.json":
                return self._send_json(
                    200,
                    {
                        "schema_version": "1.0",
                        "id": "composer",
                        "name": "M1 创作与14端预览工坊",
                        "description": "统一撰写文章/标题/Tag，内置14平台原生像素级预览、真机比例封面渲染、一键多端变体改写、广告法防线与KDD GEO可引用性体检。",
                        "version": "0.2.0",
                        "category": "authoring_preview",
                        "standalone": True,
                        "risk_tier": "internal_write",
                        "ui": {
                            "mount_mode": "subpath_proxy",
                            "base_path": "/m/composer/",
                            "nav_items": [{"label": "创作与多端预览", "path": "/", "icon": "edit"}],
                            "dashboard_widgets": [{"id": "composer_summary", "title": "M1 创作工坊资产", "endpoint": "/api/v1/summary", "refresh_sec": 60}],
                        },
                        "mcp": {
                            "transport": "streamable-http",
                            "endpoint": "/mcp",
                            "policy": "standard",
                        },
                        "events": {"publishes": ["content.ready"], "subscribes": []},
                    },
                )
            if path == "/api/v1/summary":
                qs = parse_qs(urlparse(self.path).query)
                bid = (qs.get("brand_id") or [""])[0]
                items = app.list_contents(bid)
                return self._send_json(200, {"drafts_total": len(items), "platforms_supported": len(PLATFORM_SPECS), "latest_title": items[0]["title"] if items else None})
            if path == "/api/v1/cover/render.svg":
                qs = parse_qs(urlparse(self.path).query)
                title = (qs.get("title") or ["via54Helm 内容封面"])[0]
                subtitle = (qs.get("subtitle") or [""])[0]
                aspect = (qs.get("aspect") or ["3:4"])[0]
                theme = (qs.get("theme") or ["editorial"])[0]
                plat = (qs.get("platform") or ["xiaohongshu"])[0]
                tags = [t for t in ((qs.get("tags") or [""])[0]).split(",") if t.strip()]
                safe = (qs.get("safe") or ["1"])[0] == "1"
                svg = render_cover_svg(title, subtitle, tags, aspect=aspect, theme=theme, platform_label=PLATFORM_SPECS.get(plat, {}).get("name", plat), show_safe_zone=safe).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "image/svg+xml; charset=utf-8")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Content-Length", str(len(svg)))
                self.end_headers()
                self.wfile.write(svg)
                return
            if path == "/api/v1/platforms":
                return self._send_json(200, {"count": len(PLATFORM_SPECS), "platforms": PLATFORM_SPECS})
            if path == "/api/v1/mcg/platforms":
                return self._send_json(200, mcg_core.get_platform_profiles())
            if path == "/api/v1/ecosystem/kb/search":
                qs = parse_qs(urlparse(self.path).query)
                q = (qs.get("q") or [""])[0]
                limit = int((qs.get("limit") or ["6"])[0] or 6)
                return self._send_json(200, kb_search(q, limit=limit))
            if path == "/api/v1/citations/research":
                qs = parse_qs(urlparse(self.path).query)
                q = (qs.get("q") or [""])[0]
                limit = int((qs.get("limit") or ["5"])[0] or 5)
                return self._send_json(200, research_citations(q, limit=limit))
            if path == "/api/v1/creative/presets":
                return self._send_json(200, {"audiences": AUDIENCE_GLOSSARIES, "visual_platforms": VISUAL_PLATFORMS})
            if path == "/api/v1/contents":
                qs = parse_qs(urlparse(self.path).query)
                bid = (qs.get("brand_id") or [""])[0]
                items = app.list_contents(bid)
                return self._send_json(200, {"count": len(items), "contents": items})
            if path == "/api/v1/media":
                qs = parse_qs(urlparse(self.path).query)
                bid = (qs.get("brand_id") or [""])[0]
                items = app.list_media(bid)
                return self._send_json(200, {"count": len(items), "assets": items})
            if path.startswith("/api/v1/media/file/"):
                fname = Path(path[len("/api/v1/media/file/") :]).name
                fp = app.media_dir / fname
                if not fp.is_file():
                    return self._send_json(404, {"error": "file not found"})
                ext = fp.suffix.lower()
                ct = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".svg": "image/svg+xml", ".gif": "image/gif"}.get(ext, "application/octet-stream")
                raw = fp.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", ct)
                self.send_header("Cache-Control", "public, max-age=86400")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return
            if path.startswith("/api/v1/contents/") and path.endswith("/history"):
                cid = path[len("/api/v1/contents/") : -len("/history")].strip("/")
                revs = app.list_revisions(cid)
                return self._send_json(200, {"content_id": cid, "count": len(revs), "history": revs})
            if path in ("/omni-ui.css", "/omni-charts.js", "/via54-helm.svg", "/favicon.svg", "/favicon.ico"):
                asset = SHARED_DIR / ("via54-helm.svg" if path in ("/via54-helm.svg", "/favicon.svg", "/favicon.ico") else path.lstrip("/"))
                if asset.exists():
                    raw = asset.read_bytes()
                    ct = "text/css; charset=utf-8" if path.endswith(".css") else ("image/svg+xml; charset=utf-8" if asset.suffix == ".svg" else "application/javascript; charset=utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", ct)
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                    return
            if path in ("/", "/index.html"):
                html_bytes = (STATIC_DIR / "index.html").read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(html_bytes)))
                self.end_headers()
                self.wfile.write(html_bytes)
                return
            self._send_json(404, {"error": "not found"})

        def do_POST(self) -> None:
            path = urlparse(self.path).path
            try:
                body = self._read_json()
            except Exception:
                return self._send_json(400, {"error": "invalid json"})

            if path == "/api/v1/contents":
                try:
                    return self._send_json(201, app.save_content(body))
                except ValueError as e:
                    return self._send_json(400, {"error": str(e)})
            if path.startswith("/api/v1/contents/") and path.endswith("/restore"):
                cid = path[len("/api/v1/contents/") : -len("/restore")].strip("/")
                try:
                    return self._send_json(200, app.restore_revision(cid, str(body.get("rev_id") or "")))
                except KeyError:
                    return self._send_json(404, {"error": "revision not found"})
                except ValueError as e:
                    return self._send_json(400, {"error": str(e)})
            if path.startswith("/api/v1/contents/") and path.endswith("/approval"):
                cid = path[len("/api/v1/contents/") : -len("/approval")].strip("/")
                try:
                    return self._send_json(200, app.update_approval(cid, body))
                except KeyError:
                    return self._send_json(404, {"error": "content not found"})
                except ValueError as e:
                    return self._send_json(400, {"error": str(e)})
            if path == "/api/v1/media/upload":
                try:
                    return self._send_json(201, app.upload_media(body))
                except ValueError as e:
                    return self._send_json(400, {"error": str(e)})
            if path == "/api/v1/preview/render":
                return self._send_json(200, render_platform_preview(body))
            if path == "/api/v1/variants/generate":
                variants = generate_all_platform_variants(
                    str(body.get("title") or ""),
                    str(body.get("body_md") or ""),
                    list(body.get("tags") or []),
                    PLATFORM_SPECS,
                    platforms=body.get("platforms"),
                    use_llm=bool(body.get("use_llm", False)),
                )
                return self._send_json(200, {"count": len(variants), "variants": variants})
            if path == "/api/v1/audit/preflight":
                return self._send_json(
                    200,
                    run_preflight_audit(
                        str(body.get("title") or ""),
                        str(body.get("body_md") or ""),
                        list(body.get("tags") or []),
                        list(body.get("platforms") or ["independent_site", "xiaohongshu"]),
                    ),
                )
            if path == "/api/v1/mcg/analyze":
                return self._send_json(200, app.analyze_mcg_prefer_m8(body))
            if path == "/api/v1/creative/alchemy":
                return self._send_json(
                    200,
                    run_creative_alchemy(
                        str(body.get("title") or ""),
                        str(body.get("body_md") or ""),
                        audience=str(body.get("audience") or "b2b"),
                        brand_tone=str(body.get("brand_tone") or "apple"),
                    ),
                )
            if path == "/api/v1/visual/prompt":
                return self._send_json(
                    200,
                    build_visual_prompt(
                        str(body.get("title") or ""),
                        list(body.get("tags") or []),
                        platform=str(body.get("platform") or "midjourney"),
                        aspect=str(body.get("aspect") or "3:4"),
                        narrative=str(body.get("narrative") or "editorial-showcase"),
                    ),
                )
            if path == "/api/v1/ecosystem/kb/ingest":
                return self._send_json(
                    200,
                    kb_ingest_draft(
                        str(body.get("title") or ""),
                        str(body.get("body_md") or ""),
                        list(body.get("tags") or []),
                    ),
                )
            if path == "/mcp":
                method = body.get("method")
                req_id = body.get("id")
                if method == "tools/list":
                    return self._send_json(
                        200,
                        {
                            "jsonrpc": "2.0",
                            "id": req_id,
                            "result": {
                                "tools": [
                                    {
                                        "name": "composer_list_drafts",
                                        "description": "List saved canonical content drafts with content_id, title, tags, platforms, and updated_at.",
                                        "inputSchema": {"type": "object", "properties": {}},
                                    },
                                    {
                                        "name": "composer_save_draft",
                                        "description": "Create or update a canonical content draft, run preflight/GEO audit, and emit content.ready to Hub.",
                                        "inputSchema": {
                                            "type": "object",
                                            "properties": {
                                                "content_id": {"type": "string"},
                                                "campaign_id": {"type": "string"},
                                                "title": {"type": "string"},
                                                "subtitle": {"type": "string"},
                                                "body_md": {"type": "string"},
                                                "tags": {"type": "array", "items": {"type": "string"}},
                                                "target_url": {"type": "string"},
                                                "platforms": {"type": "array", "items": {"type": "string"}},
                                            },
                                            "required": ["title", "body_md"],
                                        },
                                    },
                                    {
                                        "name": "composer_generate_variants",
                                        "description": "Generate native adapted title/body/tags variants for all 14 or selected CN & Global platforms.",
                                        "inputSchema": {
                                            "type": "object",
                                            "properties": {
                                                "title": {"type": "string"},
                                                "body_md": {"type": "string"},
                                                "tags": {"type": "array", "items": {"type": "string"}},
                                                "platforms": {"type": "array", "items": {"type": "string"}},
                                                "use_llm": {"type": "boolean"},
                                            },
                                            "required": ["title", "body_md"],
                                        },
                                    },
                                    {
                                        "name": "composer_preview_platform",
                                        "description": "Render native preview & constraint checks for any of 14 CN/Global platforms.",
                                        "inputSchema": {"type": "object", "properties": {"platform": {"type": "string"}, "title": {"type": "string"}, "body_md": {"type": "string"}}},
                                    },
                                    {
                                        "name": "composer_preflight_audit",
                                        "description": "Audit content for platform char limits, ad-law risk, clickbait, and KDD GEO-Bench citability.",
                                        "inputSchema": {"type": "object", "properties": {"title": {"type": "string"}, "body_md": {"type": "string"}, "platforms": {"type": "array"}}},
                                    },
                                    {
                                        "name": "composer_creative_alchemy",
                                        "description": "via54ADIdeahub 3-Axiom linguistic headline alchemy, 7 subculture tones, and Copy Polisher diagnosis.",
                                        "inputSchema": {"type": "object", "properties": {"title": {"type": "string"}, "body_md": {"type": "string"}, "audience": {"type": "string"}}},
                                    },
                                    {
                                        "name": "composer_visual_prompt",
                                        "description": "via54Design structured AI cover image / short video prompt generator (Midjourney/Flux/Seedream/Kling/Sora).",
                                        "inputSchema": {"type": "object", "properties": {"title": {"type": "string"}, "tags": {"type": "array"}, "platform": {"type": "string"}, "aspect": {"type": "string"}}},
                                    },
                                    {
                                        "name": "composer_research_citations",
                                        "description": "via54ScholaBot live zero-key OpenAlex/Crossref academic paper & DOI citation lookup to boost GEO-Bench citability.",
                                        "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}, "limit": {"type": "integer"}}},
                                    },
                                    {
                                        "name": "composer_kb_search",
                                        "description": "Search local/NAS via54-kb fulltext knowledge base for verified brand notes and evidence.",
                                        "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}, "limit": {"type": "integer"}}},
                                    },
                                    {
                                        "name": "composer_mcg_analyze",
                                        "description": "via54-MCG Core v1.0: 6-dimension media communication psychology (LCM/SPEACC/Fluency/Regulatory Fit/ELM/Real-Sense Anti-AI-Slop) + 2026 first-party platform ranking fit + calibrated GEO score.",
                                        "inputSchema": {"type": "object", "properties": {"title": {"type": "string"}, "body_md": {"type": "string"}, "tags": {"type": "array"}, "platform": {"type": "string"}, "industry_focus": {"type": "string"}}},
                                    },
                                ]
                            },
                        },
                    )
                if method == "tools/call":
                    params = body.get("params") or {}
                    tname = params.get("name")
                    args = params.get("arguments") or {}
                    try:
                        if tname == "composer_list_drafts":
                            items = app.list_contents()
                            out = {"count": len(items), "drafts": items}
                        elif tname == "composer_save_draft":
                            out = app.save_content(args)
                        elif tname == "composer_generate_variants":
                            variants = generate_all_platform_variants(
                                str(args.get("title") or ""),
                                str(args.get("body_md") or ""),
                                list(args.get("tags") or []),
                                PLATFORM_SPECS,
                                platforms=args.get("platforms"),
                                use_llm=bool(args.get("use_llm", False)),
                            )
                            out = {"count": len(variants), "variants": variants}
                        elif tname == "composer_preview_platform":
                            out = render_platform_preview(args)
                        elif tname == "composer_preflight_audit":
                            out = run_preflight_audit(str(args.get("title") or ""), str(args.get("body_md") or ""), list(args.get("tags") or []), list(args.get("platforms") or ["independent_site"]))
                        elif tname == "composer_creative_alchemy":
                            out = run_creative_alchemy(str(args.get("title") or ""), str(args.get("body_md") or ""), audience=str(args.get("audience") or "b2b"))
                        elif tname == "composer_visual_prompt":
                            out = build_visual_prompt(str(args.get("title") or ""), list(args.get("tags") or []), platform=str(args.get("platform") or "midjourney"), aspect=str(args.get("aspect") or "3:4"))
                        elif tname == "composer_research_citations":
                            out = research_citations(str(args.get("query") or ""), limit=int(args.get("limit") or 5))
                        elif tname == "composer_kb_search":
                            out = kb_search(str(args.get("query") or ""), limit=int(args.get("limit") or 6))
                        elif tname == "composer_mcg_analyze":
                            out = mcg_core.evaluate_content_mcg(
                                str(args.get("title") or ""),
                                str(args.get("body_md") or ""),
                                tags=list(args.get("tags") or []),
                                platform=str(args.get("platform") or "xiaohongshu"),
                                industry_focus=str(args.get("industry_focus") or ""),
                            )
                        else:
                            return self._send_json(404, {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": "unknown tool"}})
                    except ValueError as e:
                        return self._send_json(400, {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": str(e)}})
                    return self._send_json(200, {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}], "data": out}})
            self._send_json(404, {"error": "not found"})

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser(description="M1 via54 Omni-Composer standalone server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8101)
    parser.add_argument("--db", default="./data/composer.db")
    parser.add_argument("--hub-url", default=os.environ.get("VIA54_HUB_URL", ""))
    args = parser.parse_args()

    app = ComposerApp(Path(args.db), hub_url=args.hub_url)
    class HighConcurrencyHTTPServer(ThreadingHTTPServer):
        request_queue_size = 64
        daemon_threads = True
        allow_reuse_address = True
    srv = HighConcurrencyHTTPServer((args.host, args.port), make_handler(app))
    print(f"[composer] standalone server listening on http://{args.host}:{args.port} (hub={args.hub_url or 'standalone'})", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
