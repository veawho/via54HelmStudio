"""
One-Click 14-Platform Variant & Optional LLM Adaptation Engine for M1 Omni-Composer.
Adapts 1 canonical Markdown draft into native title/body/tag/CTA packages for every CN & Global platform.
Uses deterministic offline transformation by default; optionally upgrades via OpenAI-compatible API
when VIA54_LLM_BASE_URL and VIA54_LLM_API_KEY env vars are supplied.
"""
from __future__ import annotations

import json
import os
import re
import urllib.request
from typing import Any, Dict, List


def _first_paragraph(md: str) -> str:
    for p in re.split(r"\n\s*\n", md.strip()):
        s = p.strip()
        if s and not s.startswith("#"):
            return re.sub(r"[*_`]+", "", s)
    return md.strip()[:160]


def _extract_bullets(md: str) -> List[str]:
    out = []
    for ln in md.splitlines():
        s = ln.strip()
        if s.startswith("- ") or s.startswith("* ") or re.match(r"^\d+\.\s+", s):
            out.append(re.sub(r"^[-*]\s+|^\d+\.\s+", "", s).strip())
    return out


def _optional_llm_rewrite(platform_name: str, title: str, body: str, max_title: int, max_body: int) -> Dict[str, str] | None:
    prompt = (
        f"Adapt the following article for {platform_name}. "
        f"Return strict JSON with keys 'title' (<= {max_title} chars) and 'body' (<= {max_body} chars), native platform tone.\n"
        f"Original Title: {title}\nOriginal Body:\n{body[:1800]}"
    )
    # 1) Prefer Hub v3.0 unified BYOK LLM Gateway if available (zero duplicate keys across modules)
    hub_url = os.environ.get("VIA54_HUB_URL", "http://127.0.0.1:8100").rstrip("/")
    if hub_url:
        try:
            gw_payload = json.dumps({"prompt": prompt, "max_tokens": 900, "json_mode": True}).encode("utf-8")
            req = urllib.request.Request(
                f"{hub_url}/api/v1/llm/complete",
                data=gw_payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=18) as r:
                gw = json.loads(r.read().decode("utf-8"))
                if gw.get("ok") and gw.get("content"):
                    parsed = json.loads(gw["content"])
                    if isinstance(parsed, dict) and parsed.get("title") and parsed.get("body"):
                        return {"title": str(parsed["title"])[:max_title], "body": str(parsed["body"])[:max_body]}
        except Exception:
            pass

    # 2) Standalone fallback via direct environment variables
    base = os.environ.get("VIA54_LLM_BASE_URL", "").rstrip("/")
    key = os.environ.get("VIA54_LLM_API_KEY", "").strip()
    model = os.environ.get("VIA54_LLM_MODEL", "gpt-4o-mini")
    if not base or not key:
        return None
    payload = json.dumps(
        {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "response_format": {"type": "json_object"},
            "temperature": 0.4,
        }
    ).encode("utf-8")
    try:
        req = urllib.request.Request(
            f"{base}/chat/completions",
            data=payload,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15) as r:
            res = json.loads(r.read().decode("utf-8"))
            txt = res["choices"][0]["message"]["content"]
            parsed = json.loads(txt)
            if isinstance(parsed, dict) and parsed.get("title") and parsed.get("body"):
                return {"title": str(parsed["title"])[:max_title], "body": str(parsed["body"])[:max_body]}
    except Exception:
        return None
    return None


def generate_all_platform_variants(
    title: str,
    body_md: str,
    tags: List[str],
    platform_specs: Dict[str, Dict[str, Any]],
    platforms: List[str] | None = None,
    use_llm: bool = False,
) -> Dict[str, Dict[str, Any]]:
    chosen = platforms or list(platform_specs.keys())
    bluf = _first_paragraph(body_md)
    bullets = _extract_bullets(body_md)
    clean_tags = [t.strip().lstrip("#") for t in tags if t.strip()]
    variants: Dict[str, Dict[str, Any]] = {}

    for key in chosen:
        spec = platform_specs.get(key)
        if not spec:
            continue
        t_max = int(spec["title_max"])
        b_max = int(spec["body_max"])
        tag_max = int(spec["tag_max"])
        p_tags = clean_tags[:tag_max]

        llm_out = _optional_llm_rewrite(spec["name"], title, body_md, t_max, b_max) if use_llm else None
        if llm_out:
            v_title, v_body, engine = llm_out["title"], llm_out["body"], "llm_adapted"
        else:
            engine = "deterministic_native_rules"
            if key == "xiaohongshu":
                # Enforce hard <=20 char hook title + scannable emoji bullet layout
                short_core = re.sub(r"[：:｜|].*$", "", title).strip() or title
                v_title = short_core[:t_max]
                pts = "\n".join(f"✅ {b}" for b in bullets[:4]) if bullets else bluf[:240]
                v_body = f"先说结论👇\n{bluf[:180]}\n\n核心实测要点：\n{pts}\n\n" + " ".join(f"#{t}" for t in p_tags)
            elif key in ("douyin", "wechat_channels", "kuaishou", "tiktok"):
                v_title = title[:t_max]
                hook = bluf[:110]
                v_body = f"[前3秒钩子] {hook}\n[正文口播要点] " + ("；".join(bullets[:3]) if bullets else bluf[:260]) + "\n" + " ".join(f"#{t}" for t in p_tags)
            elif key == "x":
                v_title = title[:t_max]
                v_body = f"{title[:100]}\n\n{bluf[:135]}\n" + " ".join(f"#{t}" for t in p_tags[:2])
            elif key == "reddit":
                # Strip promotional buzzwords for Reddit community norms
                v_title = re.sub(r"(实测指南|全网|震惊|必看)", "", title).strip()[:t_max] or title[:t_max]
                v_body = f"Sharing our technical breakdown and field notes:\n\n{body_md}\n\nHappy to share exact benchmarks or answer questions in the comments."
            elif key in ("zhihu", "juejin"):
                v_title = title[:t_max]
                v_body = f"> **TL;DR / 结论先行**：{bluf}\n\n{body_md}"
            elif key == "wechat_oa":
                v_title = title[:t_max]
                v_body = body_md
            else:
                v_title = title[:t_max]
                v_body = body_md[:b_max]

        variants[key] = {
            "platform": key,
            "platform_name": spec["name"],
            "tier": spec["tier"],
            "aspect": spec["aspect"],
            "engine": engine,
            "title": v_title[:t_max],
            "title_len": len(v_title[:t_max]),
            "title_limit": t_max,
            "body": v_body[:b_max],
            "tags": p_tags,
        }
    return variants
