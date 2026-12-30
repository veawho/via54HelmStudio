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


def _extract_urls(text: str) -> List[str]:
    return list(dict.fromkeys(re.findall(r"https?://[^\s)\]>\"']+", text or "", re.I)))


def _strip_urls_and_offsite(text: str) -> str:
    s = re.sub(r"\[([^\]]+)\]\(https?://[^)]+\)", r"\1", text or "")
    s = re.sub(r"https?://[^\s)\]>\"']+", "", s)
    s = re.sub(r"(?:加微|加v|vx|wx|威信|微信联系|私聊领|公众号搜索|微信号)[:：\s]*[A-Za-z0-9_-]*", "", s, flags=re.I)
    return re.sub(r"[ \t]{2,}", " ", s).strip()


def _extract_cards(body_md: str, fallback: str) -> List[str]:
    bullets = _extract_bullets(body_md)
    if len(bullets) >= 3:
        return [b[:160] for b in bullets[:5]]
    paras = [
        re.sub(r"[#*_`]+", "", p).strip()
        for p in re.split(r"\n\s*\n", body_md.strip())
        if p.strip() and not p.strip().startswith("#")
    ]
    if len(paras) >= 3:
        return [p[:160] for p in paras[:5]]
    sents = [s.strip() for s in re.split(r"[。！？!?]+", fallback or body_md) if len(s.strip()) >= 8]
    if len(sents) >= 3:
        return [s[:140] for s in sents[:4]]
    return [fallback[:120], "核心实测数据与对比明细", "收藏这份避坑清单，按步骤对照核查"]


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
    urls = _extract_urls(body_md)
    clean_bluf = _strip_urls_and_offsite(bluf) or bluf
    clean_body = _strip_urls_and_offsite(body_md)
    cards = [_strip_urls_and_offsite(c) for c in _extract_cards(body_md, clean_bluf) if _strip_urls_and_offsite(c)]
    variants: Dict[str, Dict[str, Any]] = {}

    for key in chosen:
        spec = platform_specs.get(key)
        if not spec:
            continue
        t_max = int(spec["title_max"])
        b_max = int(spec["body_max"])
        tag_max = int(spec["tag_max"])
        p_tags = clean_tags[:tag_max]
        algo_tip = ""

        llm_out = _optional_llm_rewrite(spec["name"], title, body_md, t_max, b_max) if use_llm else None
        if llm_out:
            v_title, v_body, engine = llm_out["title"], llm_out["body"], "llm_adapted"
        else:
            engine = "deterministic_native_rules"
            if key == "xiaohongshu":
                # Enforce hard <=20 char hook title + scannable emoji bullet layout
                short_core = re.sub(r"[：:｜|].*$", "", title).strip() or title
                v_title = short_core[:t_max]
                pts = "\n".join(f"✅ {_strip_urls_and_offsite(b)}" for b in bullets[:4]) if bullets else clean_bluf[:240]
                v_body = f"先说结论👇\n{clean_bluf[:180]}\n\n核心实测要点：\n{pts}\n\n" + " ".join(f"#{t}" for t in p_tags)
                algo_tip = "CES 2026：标题 ≤20 字 + 活人感实测 + 零站外导流"
            elif key == "kuaishou":
                # OneRec-V2 Multi-Card Swipe Note: >=3 cards, zero raw URL/WeChat redirect, colloquial Real-Sense
                v_title = (re.sub(r"[：:｜|].*$", "", title).strip() or title)[:min(28, t_max)]
                card_lines = [f"{i+1}. 【第{i+1}卡】{c}" for i, c in enumerate(cards[:4])]
                if len(card_lines) < 3:
                    card_lines.append(f"{len(card_lines)+1}. 【清单卡】老铁们先收藏备用，照着步骤一步步对照排查。")
                v_body = (
                    "\n".join(card_lines)
                    + "\n\n老铁们先点个收藏备用，你遇到过类似问题吗？评论区说说情况！\n"
                    + " ".join(f"#{t}" for t in p_tags)
                )
                algo_tip = "OneRec-V2 快手图文：已拆为多卡滑卡结构并剥离正文外链/微信导流（链接改放置顶评论）"
            elif key == "tiktok":
                # TikTok Photo Mode Carousel (2.9x Saves) + Search SEO Caption + Link-in-Bio (no raw URL)
                v_title = title[:min(70, t_max)]
                slide_lines = [f"Slide 1: {clean_bluf[:140]}"]
                for i, c in enumerate(cards[:3], start=2):
                    slide_lines.append(f"Slide {i}: {c}")
                slide_lines.append(f"Slide {len(slide_lines)+1}: Save this checklist for your next audit! Full details -> Link in bio.")
                v_body = (
                    "\n".join(slide_lines)
                    + "\n\nWhich part surprised you most? Drop a comment below!\n"
                    + " ".join(f"#{t}" for t in p_tags)
                )
                algo_tip = "TikTok Photo Mode（2.9× 收藏率）：已拆分页滑卡 + 剥离 Caption 裸链改 Link-in-Bio + Search SEO 标签"
            elif key == "x":
                # X Thread 1/N + Main-Post Zero-URL (avoids -14 demotion) -> Link-in-Reply + 75x Author-Reply prompt
                v_title = title[:min(110, t_max)]
                t_parts = [f"{title[:160]}\n\n{clean_bluf[:95]} 🧵"]
                for c in cards[:3]:
                    t_parts.append(c[:245])
                t_parts.append("Bookmark this breakdown. Honest question: what worked best in your real-world test? Drop your take below 👇")
                tot = len(t_parts)
                thread_txt = "\n\n".join(f"{i+1}/{tot} {p}" for i, p in enumerate(t_parts))
                reply_block = f"\n\n--- 1st Reply:\nFull breakdown & links: {urls[0]}" if urls else "\n\n--- 1st Reply:\n(Paste full reference URL here to avoid X main-post link demotion)"
                v_body = f"{thread_txt}\n{' '.join('#' + t for t in p_tags[:2])}{reply_block}"
                algo_tip = "X Heavy Ranker / Grok：已拆为 1/N 串推、主帖零外链（规避 -14 降权）并附 1st Reply 位与 75× 反问钩子"
            elif key == "facebook":
                # Meta WHALE/Andromeda Native Long-Post + Link-in-Comments (avoids -12 link-card demotion) + Sends-per-Reach
                v_title = title[:min(75, t_max)]
                pts = "\n".join(f"• {c}" for c in cards[:4])
                fb_body = f"{clean_bluf[:240]}\n\n{pts}\n\nSave or share this checklist with your team or friends who need it. What has been your real experience? Share in the comments!"
                if urls:
                    fb_body += f"\n\nLink in comments:\n{urls[0]}"
                else:
                    fb_body += "\n\nLink in comments:\n(Post full article link in the 1st comment to avoid Meta link-card reach drop)"
                v_body = fb_body + ("\n\n" + " ".join(f"#{t}" for t in p_tags[:3]) if p_tags else "")
                algo_tip = "Meta WHALE / Andromeda：已剥离主帖外链卡片（规避 -12 降权）改 Link-in-Comments + Sends-per-Reach 转发钩子"
            elif key in ("douyin", "wechat_channels"):
                v_title = title[:t_max]
                hook = clean_bluf[:110]
                v_body = f"[前3秒钩子] {hook}\n[正文口播要点] " + ("；".join(cards[:3]) if cards else clean_bluf[:260]) + "\n" + " ".join(f"#{t}" for t in p_tags)
                algo_tip = "前 3 秒认知反差钩子 + 收藏/转发触发"
            elif key == "reddit":
                # Strip promotional buzzwords for Reddit community norms
                v_title = re.sub(r"(实测指南|全网|震惊|必看)", "", title).strip()[:t_max] or title[:t_max]
                v_body = f"Sharing our technical breakdown and field notes:\n\n{body_md}\n\nHappy to share exact benchmarks or answer questions in the comments."
                algo_tip = "Anti-Shill 去营销语态 + 实测复盘 + 开放讨论"
            elif key in ("zhihu", "juejin"):
                v_title = title[:t_max]
                v_body = f"> **TL;DR / 结论先行**：{bluf}\n\n{body_md}"
                algo_tip = "Answer-First 结论先行 + 结构化实证基准"
            elif key == "wechat_oa":
                v_title = title[:t_max]
                v_body = body_md
                algo_tip = "完读率 + 划线收藏 + 微信搜一搜权威信源"
            else:
                v_title = title[:t_max]
                v_body = body_md[:b_max]
                algo_tip = spec.get("article_format", "")

        eff_body_limit = max(b_max, 2500) if key == "x" else b_max
        variants[key] = {
            "platform": key,
            "platform_name": spec["name"],
            "article_format": spec.get("article_format", ""),
            "algo_tip": algo_tip,
            "tier": spec["tier"],
            "aspect": spec["aspect"],
            "engine": engine,
            "title": v_title[:t_max],
            "title_len": len(v_title[:t_max]),
            "title_limit": t_max,
            "body": v_body[:eff_body_limit],
            "tags": p_tags,
        }
    return variants
