#!/usr/bin/env python3
"""
Open-Core HTTP/Sibling Client for private via54MCG Algorithm Engine.
- Contains ZERO proprietary psychology lexicons, platform weights, or GEO calibration formulas.
- Resolution order:
  1. Remote private via54MCG service via VIA54_MCG_URL (default http://127.0.0.1:8107)
  2. Optional local private sibling repository (../via54MCG) if co-deployed privately
  3. Open structural baseline fallback (for standalone public OSS mode)
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sys
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

ALGO_VERSION = "open-baseline-1.1"
CALIBRATED_AT = "open-core-stub"

PLATFORM_ALGO_PROFILES: Dict[str, Dict[str, Any]] = {
    "independent_site": {"name": "Independent Site / Blog", "article_format": "SSR Deep Blog / GEO Pillar", "tier": "open_baseline"},
    "xiaohongshu": {"name": "Xiaohongshu", "article_format": "3:4 Graphic Note", "tier": "open_baseline"},
    "douyin": {"name": "Douyin", "article_format": "Graphic Carousel / Short Script", "tier": "open_baseline"},
    "kuaishou": {"name": "Kuaishou", "article_format": "Kuaishou Multi-Card Note", "tier": "open_baseline"},
    "wechat_oa": {"name": "WeChat OA", "article_format": "WeChat Long Article", "tier": "open_baseline"},
    "wechat_channels": {"name": "WeChat Channels", "article_format": "Social Feed Graphic / Short", "tier": "open_baseline"},
    "bilibili": {"name": "Bilibili", "article_format": "Bilibili Column / Review Script", "tier": "open_baseline"},
    "zhihu": {"name": "Zhihu", "article_format": "Expert Answer / Column", "tier": "open_baseline"},
    "juejin": {"name": "Juejin", "article_format": "Developer Benchmark Article", "tier": "open_baseline"},
    "tiktok": {"name": "TikTok", "article_format": "Photo Mode Carousel / Search Caption", "tier": "open_baseline"},
    "x": {"name": "X (Twitter)", "article_format": "X Articles / Thread (Link-in-Reply)", "tier": "open_baseline"},
    "facebook": {"name": "Facebook", "article_format": "Native Long Post (Link-in-Comments)", "tier": "open_baseline"},
    "youtube": {"name": "YouTube", "article_format": "Long-Form Script / Community Post", "tier": "open_baseline"},
    "reddit": {"name": "Reddit", "article_format": "Community Long Post (Anti-Shill)", "tier": "open_baseline"},
}

_LOCAL_MCG_MOD = None
_LOCAL_MCG_CHECKED = False


def _load_optional_private_sibling():
    global _LOCAL_MCG_MOD, _LOCAL_MCG_CHECKED
    if _LOCAL_MCG_CHECKED:
        return _LOCAL_MCG_MOD
    _LOCAL_MCG_CHECKED = True
    # Only auto-load if explicitly co-deployed with private via54MCG sibling
    for up in Path(__file__).resolve().parents[:4]:
        cand = up / "via54MCG" / "mcg_core" / "engine.py"
        if cand.exists():
            pkg_root = str(up / "via54MCG")
            if pkg_root not in sys.path:
                sys.path.insert(0, pkg_root)
            try:
                import mcg_core as _m  # type: ignore

                _LOCAL_MCG_MOD = _m
                return _LOCAL_MCG_MOD
            except Exception:
                return None
    return None


def _http_mcg(path: str, payload: Optional[Dict[str, Any]] = None, timeout: float = 2.0) -> Optional[Dict[str, Any]]:
    base = os.environ.get("VIA54_MCG_URL", "").strip().rstrip("/")
    if not base:
        return None
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        if payload is not None:
            req = urllib.request.Request(
                f"{base}{path}",
                data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
        else:
            req = urllib.request.Request(f"{base}{path}", method="GET")
        with opener.open(req, timeout=timeout) as resp:
            if 200 <= resp.status < 300:
                return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None
    return None


def compute_weights_sha256() -> str:
    priv = _load_optional_private_sibling()
    if priv is not None:
        return priv.compute_weights_sha256()
    return hashlib.sha256(b"via54-open-baseline-1.1").hexdigest()[:16]


def evaluate_content_mcg(
    title: str,
    body: str,
    tags: Optional[List[str]] = None,
    platform: str = "independent_site",
    industry_focus: str = "",
    has_jsonld: bool = False,
    has_llms_txt: bool = False,
) -> Dict[str, Any]:
    remote = _http_mcg(
        "/api/v1/analyze",
        {
            "title": title,
            "body": body,
            "tags": list(tags or []),
            "platform": platform,
            "industry_focus": industry_focus,
            "has_jsonld": has_jsonld,
            "has_llms_txt": has_llms_txt,
        },
    )
    if remote:
        remote["engine_source"] = "remote private via54MCG"
        return remote
    priv = _load_optional_private_sibling()
    if priv is not None:
        res = priv.evaluate_content_mcg(
            title,
            body,
            tags=tags,
            platform=platform,
            industry_focus=industry_focus,
            has_jsonld=has_jsonld,
            has_llms_txt=has_llms_txt,
        )
        res["engine_source"] = "co-deployed private via54MCG"
        return res

    # Open structural hygiene baseline (no proprietary weights)
    txt = f"{title}\n{body}".strip()
    length_ok = 8 <= len(title.strip()) <= 64
    has_headings = bool(re.search(r"(?m)^#{1,3}\s+", body))
    has_list_or_table = bool(re.search(r"(?m)^(\s*[-*]\s+|\|.*\|)", body))
    num_cnt = len(re.findall(r"\d+(?:\.\d+)?%?", body))
    has_link = bool(re.search(r"https?://", body))

    struct_score = min(100, 40 + (15 if length_ok else 0) + (15 if has_headings else 0) + (15 if has_list_or_table else 0) + (15 if num_cnt >= 2 else 5))
    geo_score = min(100, 35 + (25 if num_cnt >= 2 else 5) + (20 if has_link else 5) + (10 if has_jsonld else 0) + (10 if has_list_or_table else 0))
    composite = round(struct_score * 0.5 + geo_score * 0.5, 1)
    recs: List[str] = []
    if not length_ok:
        recs.append("Keep title concise (8–64 chars) for clear indexing.")
    if not has_headings or not has_list_or_table:
        recs.append("Add clear headings (##) and structured bullets/tables.")
    if num_cnt < 2:
        recs.append("Include concrete quantitative figures with verifiable sources.")
    recs.append("Mount private via54MCG service (VIA54_MCG_URL) for full psychology, platform-fit, and 2026 GEO calibration.")

    return {
        "algo_version": ALGO_VERSION,
        "engine_source": "open-baseline-stub",
        "mcg_composite": composite,
        "psychology": {
            "psych_score": struct_score,
            "slop_hits": [],
            "dimensions": {
                "real_sense_authenticity": {"score": struct_score, "label": "Open Structural Baseline"},
            },
        },
        "platform_fit": {"platform": platform, "fit_score": struct_score},
        "geo_2026": {"geo_2026_score": geo_score},
        "recommendations": recs,
        "char_count": len(txt),
    }


def compute_medium_decay_curves(days: int = 30) -> Dict[str, Any]:
    remote = _http_mcg(f"/api/v1/decay?days={int(days)}")
    if remote:
        return remote
    priv = _load_optional_private_sibling()
    if priv is not None:
        return priv.compute_medium_decay_curves(days)
    d = max(7, min(90, int(days)))
    xs = list(range(0, d + 1))
    return {
        "algo_version": ALGO_VERSION,
        "engine_source": "open-baseline-stub",
        "days": d,
        "curves": {
            "short_video": [round(math.exp(-t / 3.0), 4) for t in xs],
            "social_note": [round(math.exp(-t / 7.0), 4) for t in xs],
            "long_article": [round(math.exp(-t / 21.0), 4) for t in xs],
            "geo_citation": [round(math.exp(-t / 14.0), 4) for t in xs],
        },
    }


def compute_drift_and_cadence_status() -> Dict[str, Any]:
    remote = _http_mcg("/api/v1/drift")
    if remote:
        return remote
    priv = _load_optional_private_sibling()
    if priv is not None:
        return priv.compute_drift_and_cadence_status()
    return {
        "algo_version": ALGO_VERSION,
        "engine_source": "open-baseline-stub",
        "calibrated_at": CALIBRATED_AT,
        "weights_sha256": compute_weights_sha256(),
        "status": "open_baseline",
        "note": "Mount private via54MCG service for live 4-tier concept drift monitoring.",
    }


def get_platform_profiles() -> Dict[str, Any]:
    remote = _http_mcg("/api/v1/platforms")
    if remote:
        return remote
    priv = _load_optional_private_sibling()
    if priv is not None:
        return {
            "algo_version": priv.ALGO_VERSION,
            "calibrated_at": priv.CALIBRATED_AT,
            "weights_sha256": priv.compute_weights_sha256(),
            "platforms": priv.PLATFORM_ALGO_PROFILES,
        }
    return {
        "algo_version": ALGO_VERSION,
        "calibrated_at": CALIBRATED_AT,
        "weights_sha256": compute_weights_sha256(),
        "platforms": PLATFORM_ALGO_PROFILES,
    }
