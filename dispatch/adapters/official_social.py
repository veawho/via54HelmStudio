"""
L1 Official Social API Payload Builders & Optional Postiz Bridge.
Prepares platform-native official API envelopes (WeChat OA Draft, X API v2, Reddit OAuth,
YouTube/TikTok/Facebook Graph, and self-hosted Postiz Public API bridge).
"""
from __future__ import annotations

import json
import os
import urllib.request
from typing import Any, Dict, List


def prepare_official_social_payload(
    platform: str,
    title: str,
    body_md: str,
    tags: List[str],
    utm_url: str = "",
    scheduled_at: str = "",
) -> Dict[str, Any]:
    tag_line = " ".join(f"#{t.lstrip('#')}" for t in tags[:5])
    if platform == "wechat_oa_draft":
        return {
            "endpoint": "https://api.weixin.qq.com/cgi-bin/draft/add",
            "payload": {
                "articles": [
                    {
                        "title": title[:64],
                        "digest": body_md[:120],
                        "content": body_md,
                        "content_source_url": utm_url,
                        "need_open_comment": 1,
                    }
                ]
            },
        }
    if platform == "x_oauth":
        text = f"{title[:120]}\n\n{utm_url}\n{tag_line}".strip()[:280]
        return {"endpoint": "https://api.x.com/2/tweets", "payload": {"text": text}}
    if platform == "reddit_oauth":
        return {
            "endpoint": "https://oauth.reddit.com/api/submit",
            "payload": {"kind": "self", "title": title[:300], "text": f"{body_md}\n\n{utm_url}".strip(), "sr": "selfhosted"},
        }
    if platform == "postiz_bridge":
        base = os.environ.get("POSTIZ_BASE_URL", "http://127.0.0.1:5000").rstrip("/")
        return {
            "endpoint": f"{base}/api/public/v1/posts",
            "payload": {
                "type": "schedule" if scheduled_at else "now",
                "date": scheduled_at or None,
                "shortLink": False,
                "posts": [{"content": f"{title}\n\n{body_md[:500]}\n{utm_url}\n{tag_line}".strip()}],
            },
        }
    return {
        "endpoint": f"official://{platform}/publish",
        "payload": {"title": title, "description": body_md, "tags": tags, "utm_url": utm_url, "scheduled_at": scheduled_at},
    }


def dispatch_to_postiz_live(prepared: Dict[str, Any]) -> Dict[str, Any]:
    api_key = os.environ.get("POSTIZ_API_KEY", "").strip()
    if not api_key:
        raise ValueError("POSTIZ_API_KEY env var is required for live Postiz bridge execution")
    raw = json.dumps(prepared["payload"], ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        prepared["endpoint"],
        data=raw,
        headers={"Content-Type": "application/json", "Authorization": api_key},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return {"http_status": resp.status, "body": resp.read().decode("utf-8", errors="ignore")[:400]}
