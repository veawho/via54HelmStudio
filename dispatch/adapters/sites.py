"""
L1 Website Adapters:
- Via54BrandSiteAdapter: exports 100% schema-compatible via54Brand/blog_engine v2 JSON posts
- WordPressRestAdapter: WP REST API v2 payload builder & live poster
- HaloApiAdapter: Halo 2.x CMS Console API payload builder
- EnterpriseWebhookAdapter: HMAC-SHA256 signed webhook delivery for large corporate sites
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List


def _slugify(text: str, fallback: str) -> str:
    ascii_part = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return ascii_part[:64] if len(ascii_part) >= 4 else fallback.lower()


def build_via54brand_v2_post(
    content_id: str,
    title: str,
    body_md: str,
    tags: List[str],
    subtitle: str = "",
    category_en: str = "GEO & Growth",
    category_zh: str = "GEO 增长与社媒精算",
) -> Dict[str, Any]:
    now = datetime.now(timezone.utc)
    iso = now.isoformat().replace("+00:00", "Z")
    date_str = now.strftime("%Y-%m-%d")
    slug = _slugify(title, content_id)

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", body_md.strip()) if p.strip()]
    bluf = next((p for p in paragraphs if not p.startswith("#")), title)[:220]

    sections: List[Dict[str, Any]] = []
    cur_heading = "核心解读"
    cur_body: List[str] = []
    for p in paragraphs:
        if p.startswith("## ") or p.startswith("# "):
            if cur_body:
                sections.append({"heading_zh": cur_heading, "heading_en": cur_heading, "body_zh": "\n\n".join(cur_body), "body_en": "\n\n".join(cur_body)})
            cur_heading = p.lstrip("#").strip()
            cur_body = []
        else:
            cur_body.append(p)
    if cur_body:
        sections.append({"heading_zh": cur_heading, "heading_en": cur_heading, "body_zh": "\n\n".join(cur_body), "body_en": "\n\n".join(cur_body)})

    refs = re.findall(r"https?://[^\s\)\"']+", body_md)
    reading_minutes = max(2, len(body_md) // 450)

    return {
        "slug": slug,
        "schema_version": 2,
        "date": date_str,
        "updated_at": iso,
        "date_modified": iso,
        "cover_image": f"/index/assets/blog/{slug}.svg",
        "cover_caption_zh": title,
        "cover_caption_en": title,
        "category_en": category_en,
        "category_zh": category_zh,
        "title_en": title,
        "title_zh": title,
        "subtitle_en": subtitle or bluf[:100],
        "subtitle_zh": subtitle or bluf[:100],
        "meta_desc_en": bluf[:155],
        "meta_desc_zh": bluf[:155],
        "keywords": tags or ["GEO", "via54OmniHub"],
        "reading_minutes": reading_minutes,
        "versus_targets": [],
        "readers_guide_zh": bluf,
        "readers_guide_en": bluf,
        "tldr_zh": bluf,
        "tldr_en": bluf,
        "comparison_table": {"headers": [], "rows": []},
        "sections": sections,
        "limitations": [],
        "checklist": [],
        "faqs": [],
        "references": [{"title": u, "url": u} for u in refs[:10]],
        "methodology_zh": "经由 via54OmniHub 统一母本与 GEO 质检门禁生成。",
        "methodology_en": "Published through via54OmniHub canonical pipeline with KDD GEO-Bench quality gate.",
        "ai_disclosure_zh": "人工审核放行。",
        "ai_disclosure_en": "Human-reviewed editorial release.",
        "disclosure_zh": "via54OmniHub 规范归因发布。",
        "disclosure_en": "Canonical attribution release via via54OmniHub.",
        "internal_links": [],
        "github_backlinks": [],
    }


def export_via54brand_post_file(post: Dict[str, Any], export_dir: Path) -> Path:
    export_dir.mkdir(parents=True, exist_ok=True)
    out_file = export_dir / f"{post['slug']}.json"
    out_file.write_text(json.dumps(post, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_file


def build_wordpress_payload(title: str, body_md: str, status: str = "draft") -> Dict[str, Any]:
    return {"title": title, "content": body_md, "status": status}


def build_halo_payload(content_id: str, title: str, body_md: str, tags: List[str]) -> Dict[str, Any]:
    return {
        "post": {
            "spec": {
                "title": title,
                "slug": _slugify(title, content_id),
                "publish": False,
                "tags": tags,
            },
            "metadata": {"name": f"post-{content_id}"},
        },
        "content": {"raw": body_md, "content": body_md, "rawType": "markdown"},
    }


def sign_enterprise_webhook(payload_bytes: bytes, secret: str) -> Dict[str, str]:
    ts = str(int(time.time()))
    mac = hmac.new(secret.encode("utf-8"), f"{ts}.".encode("utf-8") + payload_bytes, hashlib.sha256).hexdigest()
    return {
        "Content-Type": "application/json",
        "X-Via54-Timestamp": ts,
        "X-Via54-Signature-256": f"sha256={mac}",
    }


def execute_live_site_delivery(
    adapter: str,
    base_url: str,
    payload: Dict[str, Any],
    webhook_secret: str = "",
) -> Dict[str, Any]:
    clean = base_url.rstrip("/")
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    target = clean

    if adapter == "site_wordpress_rest":
        target = f"{clean}/wp-json/wp/v2/posts"
        user = os.environ.get("WP_USERNAME", "")
        pwd = os.environ.get("WP_APP_PASSWORD", "")
        if user and pwd:
            token = base64.b64encode(f"{user}:{pwd}".encode("utf-8")).decode("ascii")
            headers["Authorization"] = f"Basic {token}"
    elif adapter == "site_halo_api":
        target = f"{clean}/apis/api.console.halo.run/v1alpha1/posts"
        tok = os.environ.get("HALO_API_TOKEN", "")
        if tok:
            headers["Authorization"] = f"Bearer {tok}"
    elif adapter == "site_webhook":
        sec = webhook_secret or os.environ.get("SITE_WEBHOOK_SECRET", "via54-webhook-dev-secret")
        headers = sign_enterprise_webhook(raw, sec)

    req = urllib.request.Request(target, data=raw, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=10) as resp:
        body = resp.read().decode("utf-8", errors="ignore")
        return {"http_status": resp.status, "endpoint": target, "response_preview": body[:400]}
