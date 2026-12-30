"""
L1 Official Social API Payload Builders & Optional Postiz Bridge.
Prepares platform-native official API envelopes (WeChat OA Draft, X API v2, Reddit OAuth,
YouTube/TikTok/Facebook Graph, and self-hosted Postiz Public API bridge).
"""
from __future__ import annotations

import json
import os
import re
import urllib.request
from typing import Any, Dict, List


def _strip_urls(text: str) -> str:
    s = re.sub(r"\[([^\]]+)\]\(https?://[^)]+\)", r"\1", text or "")
    s = re.sub(r"https?://[^\s)\]>\"']+", "", s)
    return re.sub(r"[ \t]{2,}", " ", s).strip()


def prepare_official_social_payload(
    platform: str,
    title: str,
    body_md: str,
    tags: List[str],
    utm_url: str = "",
    scheduled_at: str = "",
) -> Dict[str, Any]:
    tag_line = " ".join(f"#{t.lstrip('#')}" for t in tags[:5])
    clean_body = _strip_urls(body_md)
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
        # 2026 X Heavy Ranker / Grok: keep main tweet 100% URL-free (avoids -14 link demotion); put URL in 1st Reply
        x_tags = " ".join(f"#{t.lstrip('#')}" for t in tags[:2])
        main_text = f"{title[:110]}\n\n{clean_body[:130]}\n{x_tags}".strip()[:280]
        out: Dict[str, Any] = {
            "endpoint": "https://api.x.com/2/tweets",
            "link_strategy": "link_in_reply",
            "payload": {"text": main_text},
        }
        if utm_url:
            out["reply_payload"] = {
                "endpoint": "https://api.x.com/2/tweets",
                "payload": {
                    "text": f"Full breakdown & benchmarks:\n{utm_url}"[:280],
                    "reply": {"in_reply_to_tweet_id": "<main_tweet_id>"},
                },
            }
        return out
    if platform == "facebook_oauth":
        # 2026 Meta WHALE / Andromeda: native long post WITHOUT outbound link-card (-12 demotion); URL in 1st comment
        fb_tags = " ".join(f"#{t.lstrip('#')}" for t in tags[:3])
        msg = f"{title[:75]}\n\n{clean_body[:2400]}\n\n{fb_tags}".strip()
        out_fb: Dict[str, Any] = {
            "endpoint": "https://graph.facebook.com/v21.0/{page_id}/feed",
            "link_strategy": "link_in_comments",
            "payload": {"message": msg},
        }
        if utm_url:
            out_fb["first_comment_payload"] = {
                "endpoint": "https://graph.facebook.com/v21.0/{post_id}/comments",
                "payload": {"message": f"Full guide & references: {utm_url}"},
            }
        return out_fb
    if platform == "tiktok_oauth":
        # 2026 TikTok Photo Mode Carousel (2.9x saves) + Search SEO caption WITHOUT raw URL (Link-in-Bio)
        tt_tags = " ".join(f"#{t.lstrip('#')}" for t in tags[:6])
        desc = f"{clean_body[:1800]}\n\nFull checklist -> Link in bio.\n{tt_tags}".strip()[:2200]
        return {
            "endpoint": "https://open.tiktokapis.com/v2/post/publish/content/init/",
            "link_strategy": "link_in_bio",
            "payload": {
                "post_mode": "DIRECT_POST",
                "media_type": "PHOTO",
                "post_info": {
                    "title": title[:70],
                    "description": desc,
                    "privacy_level": "PUBLIC_TO_EVERYONE",
                    "disable_comment": False,
                },
            },
        }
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
