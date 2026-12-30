"""
Dynamic Brand Cover Renderer (Pure-Stdlib SVG) for M1 Omni-Composer.
Generates pixel-exact aspect-ratio covers for 3:4 (Xiaohongshu), 9:16 (Douyin/TikTok/Channels),
16:9 (YouTube/Bilibili/Site OG), and 2.35:1 (WeChat Official Account).
"""
from __future__ import annotations

import html
import re
from typing import Dict, List, Tuple

ASPECT_DIMENSIONS: Dict[str, Tuple[int, int]] = {
    "3:4": (720, 960),
    "9:16": (720, 1280),
    "16:9": (1280, 720),
    "2.35:1": (900, 383),
    "1.91:1": (1200, 630),
}

THEMES: Dict[str, Tuple[str, str, str, str]] = {
    "editorial": ("#0f172a", "#1e3a8a", "#38bdf8", "#f8fafc"),
    "warm": ("#450a0a", "#9f1239", "#fbbf24", "#fff7ed"),
    "minimal": ("#f8fafc", "#e2e8f0", "#0284c7", "#0f172a"),
    "cyber": ("#090d16", "#312e81", "#a855f7", "#e2e8f0"),
}


def wrap_cjk_lines(text: str, max_units: int, max_lines: int = 4) -> List[str]:
    """Word-aware wrapper for mixed CJK + English titles (never splits ASCII words mid-word)."""
    tokens = re.findall(r"[A-Za-z0-9_@#%+:./-]+|\s+|.", text.strip())
    lines: List[str] = []
    buf = ""
    units = 0
    for tok in tokens:
        if not buf and tok.isspace():
            continue
        tu = sum(2 if ord(c) > 127 else 1 for c in tok)
        if units + tu > max_units and buf:
            lines.append(buf.rstrip())
            if len(lines) >= max_lines:
                return lines
            if tok.isspace():
                buf = ""
                units = 0
            else:
                buf = tok
                units = tu
        else:
            buf += tok
            units += tu
    if buf.strip() and len(lines) < max_lines:
        lines.append(buf.rstrip())
    return lines or ["via54Helm"]


def render_cover_svg(
    title: str,
    subtitle: str = "",
    tags: List[str] | None = None,
    aspect: str = "3:4",
    theme: str = "editorial",
    platform_label: str = "via54Helm",
    show_safe_zone: bool = False,
) -> str:
    w, h = ASPECT_DIMENSIONS.get(aspect, (1280, 720))
    c1, c2, accent, fg = THEMES.get(theme, THEMES["editorial"])
    is_tall = h > w
    is_wide_banner = (w / h) > 2.0

    font_size = 54 if is_tall else (44 if is_wide_banner else 56)
    max_units = 20 if is_tall else (34 if is_wide_banner else 30)
    clean_title = title.strip().rstrip("：:，,、")
    lines = wrap_cjk_lines(clean_title, max_units=max_units, max_lines=3 if is_wide_banner else 4)

    start_y = int(h * (0.34 if is_tall else (0.42 if is_wide_banner else 0.38)))
    line_step = int(font_size * 1.32)
    pad_x = int(w * 0.08)

    title_svg = []
    for idx, ln in enumerate(lines):
        y = start_y + idx * line_step
        title_svg.append(
            f'<text x="{pad_x}" y="{y}" fill="{fg}" font-size="{font_size}" font-weight="800" '
            f'font-family="PingFang SC, Microsoft YaHei, Segoe UI, sans-serif">{html.escape(ln)}</text>'
        )

    sub_y = start_y + len(lines) * line_step + 24
    sub_svg = ""
    if subtitle and not is_wide_banner:
        sub_svg = (
            f'<text x="{pad_x}" y="{sub_y}" fill="{fg}" opacity="0.78" font-size="24" '
            f'font-family="PingFang SC, Microsoft YaHei, sans-serif">{html.escape(subtitle[:42])}</text>'
        )

    tag_pills = []
    tx = pad_x
    ty = h - int(h * (0.28 if aspect == "9:16" else 0.14))
    for tg in (tags or [])[:4]:
        lbl = f"#{tg.lstrip('#')}"
        pw = max(92, len(lbl) * 20 + 26)
        if tx + pw > w - pad_x:
            break
        tag_pills.append(
            f'<rect x="{tx}" y="{ty - 26}" width="{pw}" height="38" rx="19" fill="{accent}" fill-opacity="0.18" stroke="{accent}" stroke-opacity="0.6"/>'
            f'<text x="{tx + 14}" y="{ty}" fill="{fg}" font-size="19" font-weight="600" font-family="PingFang SC, sans-serif">{html.escape(lbl)}</text>'
        )
        tx += pw + 12

    safe_overlay = ""
    if show_safe_zone and aspect == "9:16":
        safe_overlay = (
            f'<rect x="32" y="{int(h*0.12)}" width="{w-130}" height="{int(h*0.64)}" rx="18" '
            f'fill="none" stroke="#22c55e" stroke-width="3" stroke-dasharray="10 8"/>'
            f'<text x="48" y="{int(h*0.12)+32}" fill="#86efac" font-size="18" font-family="sans-serif">9:16 Safe Zone (No UI Overlap)</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{c1}"/>
      <stop offset="100%" stop-color="{c2}"/>
    </linearGradient>
  </defs>
  <rect width="{w}" height="{h}" fill="url(#bg)"/>
  <circle cx="{int(w*0.88)}" cy="{int(h*0.14)}" r="{int(min(w,h)*0.22)}" fill="{accent}" fill-opacity="0.12"/>
  <rect x="{pad_x}" y="{int(h*0.08)}" width="240" height="36" rx="18" fill="{accent}" fill-opacity="0.22"/>
  <text x="{pad_x + 18}" y="{int(h*0.08) + 24}" fill="{fg}" font-size="18" font-weight="700" font-family="Segoe UI, PingFang SC, sans-serif">{html.escape(platform_label)} · {html.escape(aspect)}</text>
  {"".join(title_svg)}
  {sub_svg}
  {"".join(tag_pills)}
  {safe_overlay}
</svg>'''
