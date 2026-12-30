#!/usr/bin/env python3
"""
M2/M3: via54 Channel Dispatcher & Site Connector.
- L1 Official API & Independent Site Adapters (WordPress/Halo/via54Brand/Webhook/OAuth/Postiz Bridge) with SSRF guard
- L2 Chrome MV3 Browser-Handoff Ticket Queue (ZERO cloud password/cookie storage enforced at HTTP 422)
- Dynamic llms.txt & sitemap.xml generator for connected websites
"""
from __future__ import annotations

import argparse
import ipaddress
import json
import os
import secrets
import socket
import sqlite3
import threading
import urllib.request
import uuid
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Tuple
from urllib.parse import urlencode, urlparse

from adapters.official_social import prepare_official_social_payload
from adapters.sites import (
    build_halo_payload,
    build_via54brand_v2_post,
    build_wordpress_payload,
    execute_live_site_delivery,
    export_via54brand_post_file,
    sign_enterprise_webhook,
)

STATIC_DIR = Path(__file__).resolve().parent / "static"
SHARED_DIR = Path(__file__).resolve().parent.parent / "shared"

FORBIDDEN_CREDENTIAL_KEYS = {
    "password",
    "passwd",
    "cookie",
    "cookies",
    "raw_cookie",
    "session_cookie",
    "auth_cookie",
    "wechat_password",
}

ADAPTER_CATALOG: Dict[str, Dict[str, str]] = {
    # L1 Sites
    "site_via54brand": {"name": "via54Brand 静态站", "tier": "l1_official_api", "kind": "site", "desc": "输出双语 JSON/Markdown + llms.txt + sitemap.xml"},
    "site_wordpress_rest": {"name": "WordPress REST", "tier": "l1_official_api", "kind": "site", "desc": "独立站 WP REST API v2 文章推送"},
    "site_halo_api": {"name": "Halo CMS API", "tier": "l1_official_api", "kind": "site", "desc": "Halo 2.x 开源建站内容接口"},
    "site_webhook": {"name": "大型官网 Webhook", "tier": "l1_official_api", "kind": "site", "desc": "通用 HMAC 签名 Headless API / 企业站接入"},
    # L1/L2 E-Commerce Storefronts (Independent + CN + Global)
    "ecom_shopify": {"name": "Shopify 独立站", "tier": "l1_official_api", "kind": "ecommerce", "desc": "Shopify 独立站商品 SEO/GEO + pulse.js + Order Webhook"},
    "ecom_woocommerce": {"name": "WooCommerce 独立站", "tier": "l1_official_api", "kind": "ecommerce", "desc": "WooCommerce 商详体检 + Order Webhook"},
    "ecom_shopline": {"name": "SHOPLINE / 店匠", "tier": "l1_official_api", "kind": "ecommerce", "desc": "跨境独立站商详体检 + pulse.js + 通用 Webhook"},
    "ecom_taobao_tmall": {"name": "淘宝 / 天猫店铺", "tier": "l2_browser_handoff", "kind": "ecommerce", "desc": "生意参谋 Chrome 伴侣只读同步 + AI 购物推荐雷达"},
    "ecom_jd": {"name": "京东店铺", "tier": "l2_browser_handoff", "kind": "ecommerce", "desc": "京东商智 Chrome 伴侣只读同步 + AI 购物推荐雷达"},
    "ecom_pinduoduo": {"name": "拼多多店铺", "tier": "l2_browser_handoff", "kind": "ecommerce", "desc": "拼多多商家后台 Chrome 伴侣只读同步"},
    "ecom_douyin_shop": {"name": "抖音小店", "tier": "l2_browser_handoff", "kind": "ecommerce", "desc": "抖店罗盘伴侣 / 抖店开放平台 API"},
    "ecom_xhs_shop": {"name": "小红书店铺", "tier": "l2_browser_handoff", "kind": "ecommerce", "desc": "小红书千帆伴侣 + 笔记种草归因"},
    "ecom_wechat_shop": {"name": "微信小店", "tier": "l2_browser_handoff", "kind": "ecommerce", "desc": "微信小店助手 + 视频号/公众号联动"},
    "ecom_amazon": {"name": "Amazon 店铺", "tier": "l1_official_api", "kind": "ecommerce", "desc": "Listing/A+ 体检 + Amazon SP-API / Seller Central"},
    "ecom_tiktok_shop": {"name": "TikTok Shop", "tier": "l1_official_api", "kind": "ecommerce", "desc": "Partner API / 卖家后台 + 短视频带货归因"},
    "ecom_shopee": {"name": "Shopee 店铺", "tier": "l2_browser_handoff", "kind": "ecommerce", "desc": "Seller Centre 伴侣 + 商品页 SEO/GEO 体检"},
    "ecom_meituan_health": {"name": "美团买药 / 闪购门店", "tier": "l2_browser_handoff", "kind": "ecommerce", "desc": "美团医药/牵牛花伴侣 + 30 分钟即时零售 GEO 监测"},
    "ecom_eleme_health": {"name": "饿了么买药门店", "tier": "l2_browser_handoff", "kind": "ecommerce", "desc": "饿了么零售医药商家伴侣 + 即时送药 GEO 监测"},
    # L1 Official Social APIs
    "wechat_oa_draft": {"name": "微信公众号草稿箱", "tier": "l1_official_api", "kind": "article", "desc": "官方草稿箱 API（需公众号 AppID/Secret）"},
    "youtube_oauth": {"name": "YouTube Data API", "tier": "l1_official_api", "kind": "video", "desc": "官方 OAuth 视频/Shorts 发布"},
    "tiktok_oauth": {"name": "TikTok Content API", "tier": "l1_official_api", "kind": "social", "desc": "官方 OAuth Photo Mode 图文滑卡 / 视频投稿（零正文裸链 · Link-in-Bio）"},
    "facebook_oauth": {"name": "Facebook Graph API", "tier": "l1_official_api", "kind": "social", "desc": "公共主页原生长帖 Graph 发布（自动拆 Link-in-Comments 规避外链降权）"},
    "x_oauth": {"name": "X API v2", "tier": "l1_official_api", "kind": "social", "desc": "官方 OAuth 推文/Thread 发布（自动拆 Link-in-Reply 规避主帖外链降权）"},
    "reddit_oauth": {"name": "Reddit OAuth API", "tier": "l1_official_api", "kind": "community", "desc": "官方 OAuth Subreddit 投稿"},
    "postiz_bridge": {"name": "Postiz 自托管桥接", "tier": "l1_official_api", "kind": "bridge", "desc": "复用现有自托管 Postiz 海外官方渠道"},
    # L2 Browser-Handoff (Zero Server Cookie/Password)
    "xiaohongshu": {"name": "小红书", "tier": "l2_browser_handoff", "kind": "social", "desc": "Chrome 扩展预填 3:4 图文/Tag，人工确认发布后回传链接"},
    "douyin": {"name": "抖音", "tier": "l2_browser_handoff", "kind": "video", "desc": "Chrome 扩展预填标题/话题，人工确认发布回执"},
    "wechat_channels": {"name": "微信视频号", "tier": "l2_browser_handoff", "kind": "video", "desc": "创作者后台预填工单，避免云端风控"},
    "kuaishou": {"name": "快手", "tier": "l2_browser_handoff", "kind": "social", "desc": "Chrome 扩展预填快手图文多卡笔记 / 短视频工单（零正文外链硬导流）"},
    "bilibili": {"name": "B站 (Bilibili)", "tier": "l2_browser_handoff", "kind": "video", "desc": "专栏/视频投稿预填工单与外链回传"},
    "zhihu": {"name": "知乎", "tier": "l2_browser_handoff", "kind": "article", "desc": "知乎专栏 Markdown 预填 + 人工终审"},
    "juejin": {"name": "掘金", "tier": "l2_browser_handoff", "kind": "article", "desc": "掘金技术文章 Markdown 预填 + 人工终审"},
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def validate_public_http_url(url_str: str, allow_private: bool = False, resolve_dns: bool = False) -> Tuple[bool, str]:
    parsed = urlparse(url_str)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False, "URL must use http(s) with valid hostname"
    if allow_private:
        return True, ""
    host = parsed.hostname.lower()
    if host in ("localhost", "127.0.0.1", "::1", "0.0.0.0", "169.254.169.254") or host.endswith(".local") or host.endswith(".internal"):
        return False, f"SSRF Guard: private/loopback host {host!r} blocked"
    try:
        ip_obj = ipaddress.ip_address(host)
        if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_reserved or ip_obj.is_multicast:
            return False, f"SSRF Guard: non-public IP {host!r} blocked"
    except ValueError:
        if resolve_dns:
            fake_ip_net = ipaddress.ip_network("198.18.0.0/15")
            try:
                for res in socket.getaddrinfo(host, None):
                    ip_str = res[4][0]
                    ip_obj = ipaddress.ip_address(ip_str)
                    if ip_obj.version == 4 and ip_obj in fake_ip_net:
                        continue
                    if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_reserved:
                        return False, f"SSRF Guard: hostname {host!r} resolves to non-public IP {ip_str}"
            except socket.gaierror:
                pass
    return True, ""


def detect_forbidden_credentials(obj: Any, path: str = "") -> List[str]:
    hits: List[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            kl = str(k).lower()
            cur = f"{path}.{k}" if path else str(k)
            if kl in FORBIDDEN_CREDENTIAL_KEYS:
                hits.append(cur)
            hits.extend(detect_forbidden_credentials(v, cur))
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            hits.extend(detect_forbidden_credentials(item, f"{path}[{i}]"))
    return hits


def init_db(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS sites (
            site_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            adapter TEXT NOT NULL,
            base_url TEXT NOT NULL,
            description TEXT DEFAULT '',
            created_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS deliveries (
            ticket_id TEXT PRIMARY KEY,
            publication_id TEXT NOT NULL,
            content_id TEXT NOT NULL,
            campaign_id TEXT NOT NULL,
            platform TEXT NOT NULL,
            tier TEXT NOT NULL,
            status TEXT NOT NULL,
            title TEXT NOT NULL,
            body_md TEXT NOT NULL,
            tags_json TEXT NOT NULL,
            utm_url TEXT DEFAULT '',
            external_url TEXT DEFAULT '',
            site_id TEXT DEFAULT '',
            scheduled_at TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    cols = {r[1] for r in conn.execute("PRAGMA table_info(deliveries)").fetchall()}
    if "scheduled_at" not in cols:
        conn.execute("ALTER TABLE deliveries ADD COLUMN scheduled_at TEXT DEFAULT ''")
    if "brand_id" not in cols:
        conn.execute("ALTER TABLE deliveries ADD COLUMN brand_id TEXT DEFAULT ''")
    scols = {r[1] for r in conn.execute("PRAGMA table_info(sites)").fetchall()}
    if "brand_id" not in scols:
        conn.execute("ALTER TABLE sites ADD COLUMN brand_id TEXT DEFAULT ''")
    for tid, camp, title, ext_u in conn.execute("SELECT ticket_id, campaign_id, title, external_url FROM deliveries WHERE COALESCE(brand_id,'')=''").fetchall():
        b = infer_brand_id(camp, title, ext_u)
        if b:
            conn.execute("UPDATE deliveries SET brand_id=? WHERE ticket_id=?", (b, tid))
    for sid, nm, burl, desc in conn.execute("SELECT site_id, name, base_url, description FROM sites WHERE COALESCE(brand_id,'')=''").fetchall():
        b = infer_brand_id(nm, burl, desc)
        if b:
            conn.execute("UPDATE sites SET brand_id=? WHERE site_id=?", (b, sid))
    conn.commit()
    return conn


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


class DispatchApp:
    def __init__(
        self,
        db_path: Path,
        hub_url: str = "",
        allow_private: bool = False,
        require_pair_token: bool = False,
        brand_export_dir: str = "",
    ) -> None:
        self.conn = init_db(db_path)
        self.db_lock = threading.RLock()
        self.hub_url = hub_url.rstrip("/")
        self.allow_private = allow_private
        self.require_pair_token = require_pair_token
        self.pair_token = f"v54pair_{secrets.token_hex(12)}"
        self.brand_export_dir = Path(brand_export_dir) if brand_export_dir else (db_path.parent / "via54brand_exports")

    def rotate_pair_token(self) -> str:
        self.pair_token = f"v54pair_{secrets.token_hex(12)}"
        return self.pair_token

    def emit_hub_event(self, ev_type: str, canonical: Dict[str, str], data: Dict[str, Any]) -> bool:
        if not self.hub_url:
            return False
        payload = json.dumps(
            {
                "specversion": "1.0",
                "source": "dispatch",
                "type": ev_type,
                "time": utc_now(),
                "canonical": canonical,
                "data": data,
            }
        ).encode("utf-8")
        try:
            req = urllib.request.Request(
                f"{self.hub_url}/api/v1/events",
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=4) as resp:
                return 200 <= resp.status < 300
        except Exception:
            return False

    def register_site(self, body: Dict[str, Any]) -> Dict[str, Any]:
        name = str(body.get("name") or "").strip()
        adapter = str(body.get("adapter") or "site_via54brand")
        base_url = str(body.get("base_url") or "").strip().rstrip("/")
        if not name or not base_url:
            raise ValueError("name and base_url are required")
        ok, msg = validate_public_http_url(base_url, allow_private=self.allow_private)
        if not ok:
            raise PermissionError(msg)
        site_id = str(body.get("site_id") or f"site_{uuid.uuid4().hex[:8]}")
        desc = str(body.get("description") or "")
        brand_id = str(body.get("brand_id") or "").strip()
        if not brand_id or brand_id == "all":
            brand_id = infer_brand_id(name, base_url, desc)
        now = utc_now()
        with self.db_lock:
            self.conn.execute(
                "INSERT OR REPLACE INTO sites (site_id, name, adapter, base_url, description, created_at, brand_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (site_id, name, adapter, base_url, desc, now, brand_id),
            )
            self.conn.commit()
        return {"site_id": site_id, "brand_id": brand_id, "name": name, "adapter": adapter, "base_url": base_url, "created_at": now}

    def list_sites(self, brand_id: str = "") -> List[Dict[str, Any]]:
        bf = brand_id.strip() if brand_id and brand_id != "all" else ""
        with self.db_lock:
            if bf:
                cur = self.conn.execute("SELECT site_id, name, adapter, base_url, description, created_at, brand_id FROM sites WHERE brand_id=? ORDER BY created_at DESC", (bf,))
            else:
                cur = self.conn.execute("SELECT site_id, name, adapter, base_url, description, created_at, brand_id FROM sites ORDER BY created_at DESC")
            rows = cur.fetchall()
        return [
            {"site_id": r[0], "name": r[1], "adapter": r[2], "base_url": r[3], "description": r[4], "created_at": r[5], "brand_id": r[6] or ""}
            for r in rows
        ]

    def build_site_llms_txt(self, site_id: str) -> str:
        row = self.conn.execute("SELECT name, base_url, description FROM sites WHERE site_id=?", (site_id,)).fetchone()
        if not row:
            raise KeyError("site not found")
        name, base_url, desc = row
        cur = self.conn.execute(
            "SELECT title, external_url, body_md FROM deliveries WHERE site_id=? AND status='published' ORDER BY updated_at DESC LIMIT 50",
            (site_id,),
        )
        lines = [f"# {name}", "", f"> {desc or 'Official GEO-ready site connected via via54Helm'}", "", "## Published Articles"]
        for title, ext_url, body_md in cur.fetchall():
            first_line = next((l.strip() for l in body_md.splitlines() if l.strip() and not l.startswith("#")), "")[:120]
            lines.append(f"- [{title}]({ext_url or base_url}): {first_line}")
        return "\n".join(lines) + "\n"

    def build_site_sitemap_xml(self, site_id: str) -> str:
        row = self.conn.execute("SELECT base_url FROM sites WHERE site_id=?", (site_id,)).fetchone()
        if not row:
            raise KeyError("site not found")
        base_url = row[0]
        cur = self.conn.execute(
            "SELECT external_url, updated_at FROM deliveries WHERE site_id=? AND status='published' ORDER BY updated_at DESC LIMIT 200",
            (site_id,),
        )
        items = [f"  <url><loc>{base_url}/</loc><lastmod>{utc_now()[:10]}</lastmod></url>"]
        for ext_url, updated_at in cur.fetchall():
            if ext_url:
                items.append(f"  <url><loc>{ext_url}</loc><lastmod>{updated_at[:10]}</lastmod></url>")
        return '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(items) + "\n</urlset>\n"

    def create_dispatch(self, body: Dict[str, Any]) -> Dict[str, Any]:
        # Hard Security Gate: forbid external passwords/cookies on server
        bad_keys = detect_forbidden_credentials(body)
        if bad_keys:
            raise PermissionError(f"Zero-Credential Policy Violation: forbidden secret fields {bad_keys} rejected")

        platform = str(body.get("platform") or "")
        spec = ADAPTER_CATALOG.get(platform)
        if not spec:
            raise ValueError(f"unsupported platform adapter: {platform}")
        content_id = str(body.get("content_id") or f"cnt_{uuid.uuid4().hex[:8]}")
        campaign_id = str(body.get("campaign_id") or "cmp_default")
        title = str(body.get("title") or "").strip()
        body_md = str(body.get("body_md") or "")
        tags = [str(t).strip().lstrip("#") for t in (body.get("tags") or []) if str(t).strip()]
        target_url = str(body.get("target_url") or "")
        site_id = str(body.get("site_id") or "")
        scheduled_at = str(body.get("scheduled_at") or "").strip()
        mode = str(body.get("mode") or "dry_run")
        if not title:
            raise ValueError("title is required")

        ticket_id = f"tkt_{uuid.uuid4().hex[:10]}"
        pub_id = f"pub_{platform}_{uuid.uuid4().hex[:8]}"
        tier = spec["tier"]
        utm_url = ""
        if target_url:
            sep = "&" if "?" in target_url else "?"
            utm_url = target_url + sep + urlencode(
                {"utm_source": platform, "utm_medium": spec["kind"], "utm_campaign": campaign_id, "utm_content": f"{content_id}__{pub_id}"}
            )

        now = utc_now()
        external_url = ""
        adapter_envelope: Dict[str, Any] = {}
        exported_file = ""

        is_future_schedule = bool(scheduled_at and scheduled_at > now)
        if is_future_schedule:
            status = "scheduled"
        else:
            status = "pending_human_publish" if tier == "l2_browser_handoff" else "published"

        if tier == "l1_official_api":
            if platform == "site_via54brand":
                v2_post = build_via54brand_v2_post(content_id, title, body_md, tags)
                adapter_envelope = {"format": "via54brand_v2_json", "slug": v2_post["slug"], "schema_version": 2}
                if not is_future_schedule:
                    out_p = export_via54brand_post_file(v2_post, self.brand_export_dir)
                    exported_file = str(out_p)
            elif platform == "site_wordpress_rest":
                adapter_envelope = build_wordpress_payload(title, body_md)
            elif platform == "site_halo_api":
                adapter_envelope = build_halo_payload(content_id, title, body_md, tags)
            elif platform == "site_webhook":
                wh_payload = {"event": "site.publish", "content_id": content_id, "publication_id": pub_id, "title": title, "body_md": body_md, "tags": tags}
                wh_headers = sign_enterprise_webhook(json.dumps(wh_payload, ensure_ascii=False).encode("utf-8"), str(body.get("webhook_secret") or "via54-dev-secret"))
                adapter_envelope = {"payload": wh_payload, "signature_header": wh_headers["X-Via54-Signature-256"]}
            else:
                adapter_envelope = prepare_official_social_payload(platform, title, body_md, tags, utm_url=utm_url, scheduled_at=scheduled_at)

            if site_id:
                row = self.conn.execute("SELECT base_url FROM sites WHERE site_id=?", (site_id,)).fetchone()
                if row:
                    external_url = f"{row[0].rstrip('/')}/posts/{content_id}"
                    if mode == "live" and not is_future_schedule and platform in ("site_wordpress_rest", "site_halo_api", "site_webhook"):
                        ok, msg = validate_public_http_url(row[0], allow_private=self.allow_private, resolve_dns=True)
                        if not ok:
                            raise PermissionError(msg)
                        adapter_envelope["live_result"] = execute_live_site_delivery(platform, row[0], adapter_envelope.get("payload", adapter_envelope))
            if not external_url:
                external_url = f"https://{platform}.example.invalid/p/{pub_id}" if mode == "dry_run" else (target_url or f"https://via54.net/p/{pub_id}")

        brand_id = str(body.get("brand_id") or "").strip()
        if not brand_id or brand_id == "all":
            brand_id = infer_brand_id(campaign_id, title, target_url, external_url)
        with self.db_lock:
            self.conn.execute(
                """
                INSERT INTO deliveries (ticket_id, publication_id, content_id, campaign_id, platform, tier, status, title, body_md, tags_json, utm_url, external_url, site_id, scheduled_at, created_at, updated_at, brand_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (ticket_id, pub_id, content_id, campaign_id, platform, tier, status, title, body_md, json.dumps(tags, ensure_ascii=False), utm_url, external_url, site_id, scheduled_at, now, now, brand_id),
            )
            self.conn.commit()

        hub_emitted = False
        if status == "published":
            ev_type = "site.published" if spec["kind"] == "site" else "post.published"
            hub_emitted = self.emit_hub_event(
                ev_type,
                {"campaign_id": campaign_id, "content_id": content_id, "publication_id": pub_id},
                {"platform": platform, "tier": tier, "url": external_url, "utm_url": utm_url, "title": title, "mode": mode},
            )

        return {
            "ticket_id": ticket_id,
            "publication_id": pub_id,
            "content_id": content_id,
            "campaign_id": campaign_id,
            "platform": platform,
            "tier": tier,
            "status": status,
            "scheduled_at": scheduled_at,
            "utm_url": utm_url,
            "external_url": external_url,
            "exported_file": exported_file,
            "adapter_envelope": adapter_envelope,
            "hub_event_emitted": hub_emitted,
        }

    def tick_scheduler(self, now_iso: str = "") -> Dict[str, Any]:
        ref_now = now_iso or utc_now()
        cur = self.conn.execute(
            "SELECT ticket_id, publication_id, content_id, campaign_id, platform, tier, title, utm_url, external_url FROM deliveries WHERE status='scheduled' AND scheduled_at != '' AND scheduled_at <= ?",
            (ref_now,),
        )
        due = cur.fetchall()
        promoted: List[str] = []
        for tid, pub_id, cid, camp, plat, tier, title, utm_url, ext_url in due:
            new_status = "pending_human_publish" if tier == "l2_browser_handoff" else "published"
            self.conn.execute("UPDATE deliveries SET status=?, updated_at=? WHERE ticket_id=?", (new_status, ref_now, tid))
            promoted.append(tid)
            if new_status == "published":
                spec = ADAPTER_CATALOG.get(plat, {})
                ev_type = "site.published" if spec.get("kind") == "site" else "post.published"
                self.emit_hub_event(
                    ev_type,
                    {"campaign_id": camp, "content_id": cid, "publication_id": pub_id},
                    {"platform": plat, "tier": tier, "url": ext_url, "utm_url": utm_url, "title": title, "triggered_by": "scheduler"},
                )
        self.conn.commit()
        return {"checked_at": ref_now, "promoted_count": len(promoted), "promoted_tickets": promoted}

    def summary(self, brand_id: str = "") -> Dict[str, Any]:
        bf = brand_id.strip() if brand_id and brand_id != "all" else ""
        with self.db_lock:
            if bf:
                total = (self.conn.execute("SELECT COUNT(*) FROM deliveries WHERE brand_id=?", (bf,)).fetchone() or (0,))[0]
                pub = (self.conn.execute("SELECT COUNT(*) FROM deliveries WHERE status='published' AND brand_id=?", (bf,)).fetchone() or (0,))[0]
                pend = (self.conn.execute("SELECT COUNT(*) FROM deliveries WHERE status='pending_human_publish' AND brand_id=?", (bf,)).fetchone() or (0,))[0]
                sched = (self.conn.execute("SELECT COUNT(*) FROM deliveries WHERE status='scheduled' AND brand_id=?", (bf,)).fetchone() or (0,))[0]
                sites = (self.conn.execute("SELECT COUNT(*) FROM sites WHERE brand_id=?", (bf,)).fetchone() or (0,))[0]
            else:
                total = (self.conn.execute("SELECT COUNT(*) FROM deliveries").fetchone() or (0,))[0]
                pub = (self.conn.execute("SELECT COUNT(*) FROM deliveries WHERE status='published'").fetchone() or (0,))[0]
                pend = (self.conn.execute("SELECT COUNT(*) FROM deliveries WHERE status='pending_human_publish'").fetchone() or (0,))[0]
                sched = (self.conn.execute("SELECT COUNT(*) FROM deliveries WHERE status='scheduled'").fetchone() or (0,))[0]
                sites = (self.conn.execute("SELECT COUNT(*) FROM sites").fetchone() or (0,))[0]
        return {"deliveries_total": total, "published": pub, "pending_l2_handoff": pend, "scheduled": sched, "connected_sites": sites, "adapters": len(ADAPTER_CATALOG)}

    def submit_receipt(self, ticket_id: str, body: Dict[str, Any]) -> Dict[str, Any]:
        bad_keys = detect_forbidden_credentials(body)
        if bad_keys:
            raise PermissionError(f"Zero-Credential Policy Violation: {bad_keys}")
        external_url = str(body.get("external_url") or "").strip()
        if not external_url:
            raise ValueError("external_url is required in handoff receipt")
        row = self.conn.execute(
            "SELECT publication_id, content_id, campaign_id, platform, tier, title, utm_url FROM deliveries WHERE ticket_id=?",
            (ticket_id,),
        ).fetchone()
        if not row:
            raise KeyError("ticket not found")
        pub_id, content_id, campaign_id, platform, tier, title, utm_url = row
        now = utc_now()
        self.conn.execute(
            "UPDATE deliveries SET status='published', external_url=?, updated_at=? WHERE ticket_id=?",
            (external_url, now, ticket_id),
        )
        self.conn.commit()
        hub_emitted = self.emit_hub_event(
            "post.published",
            {"campaign_id": campaign_id, "content_id": content_id, "publication_id": pub_id},
            {"platform": platform, "tier": tier, "url": external_url, "utm_url": utm_url, "title": title, "handoff_confirmed_by": "human_chrome_extension"},
        )
        return {
            "ticket_id": ticket_id,
            "publication_id": pub_id,
            "status": "published",
            "external_url": external_url,
            "hub_event_emitted": hub_emitted,
        }

    def list_tickets(self, status_filter: str = "", brand_id: str = "") -> List[Dict[str, Any]]:
        bf = brand_id.strip() if brand_id and brand_id != "all" else ""
        clauses: List[str] = []
        params: List[Any] = []
        if status_filter:
            clauses.append("status=?")
            params.append(status_filter)
        if bf:
            clauses.append("brand_id=?")
            params.append(bf)
        where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        with self.db_lock:
            cur = self.conn.execute(
                f"SELECT ticket_id, publication_id, content_id, campaign_id, platform, tier, status, title, body_md, tags_json, utm_url, external_url, updated_at, brand_id FROM deliveries {where} ORDER BY updated_at DESC LIMIT 100",
                params,
            )
            rows = cur.fetchall()
        return [
            {
                "ticket_id": r[0],
                "publication_id": r[1],
                "content_id": r[2],
                "campaign_id": r[3],
                "platform": r[4],
                "tier": r[5],
                "status": r[6],
                "title": r[7],
                "body_md": r[8],
                "tags": json.loads(r[9]),
                "utm_url": r[10],
                "external_url": r[11],
                "updated_at": r[12],
                "brand_id": r[13] or "",
            }
            for r in rows
        ]


def make_handler(app: DispatchApp):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            return

        def _send_json(self, code: int, data: Any) -> None:
            raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _send_text(self, code: int, text: str, ctype: str = "text/plain; charset=utf-8") -> None:
            raw = text.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _read_json(self) -> Dict[str, Any]:
            length = int(self.headers.get("Content-Length") or "0")
            raw = self.rfile.read(length) if length > 0 else b"{}"
            return json.loads(raw.decode("utf-8"))

        def do_OPTIONS(self) -> None:
            self.send_response(HTTPStatus.NO_CONTENT)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.end_headers()

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            if path == "/health":
                return self._send_json(200, {"status": "ok", "module": "dispatch", "adapters": len(ADAPTER_CATALOG)})
            if path == "/manifest.json":
                return self._send_json(
                    200,
                    {
                        "schema_version": "1.0",
                        "id": "dispatch",
                        "name": "M2/M3 渠道分发与网站接入",
                        "description": "L1 官方API/独立站(llms.txt+sitemap) + L2 Chrome扩展零密码预填回执工单。",
                        "version": "0.1.0",
                        "category": "distribution",
                        "standalone": True,
                        "risk_tier": "l2_browser_handoff",
                        "ui": {
                            "mount_mode": "subpath_proxy",
                            "base_path": "/m/dispatch/",
                            "nav_items": [{"label": "分发与站点接入", "path": "/", "icon": "send"}],
                            "dashboard_widgets": [{"id": "dispatch_summary", "title": "M2/M3 分发与站点状态", "endpoint": "/api/v1/summary", "refresh_sec": 60}],
                        },
                        "mcp": {"transport": "streamable-http", "endpoint": "/mcp", "policy": "human_approval_required"},
                        "events": {"publishes": ["post.published", "site.published"], "subscribes": ["content.ready"]},
                    },
                )
            qs_map = {}
            for part in parsed.query.split("&"):
                if "=" in part:
                    k, v = part.split("=", 1)
                    qs_map[k] = v.strip()
            qs_brand = qs_map.get("brand_id", "")
            if path == "/api/v1/summary":
                return self._send_json(200, app.summary(qs_brand))
            if path == "/api/v1/pairing/status":
                return self._send_json(200, {"require_pair_token": app.require_pair_token, "token_prefix": app.pair_token[:12] + "..."})
            if path == "/api/v1/adapters":
                return self._send_json(200, {"count": len(ADAPTER_CATALOG), "adapters": ADAPTER_CATALOG})
            if path == "/api/v1/sites":
                sites = app.list_sites(qs_brand)
                return self._send_json(200, {"count": len(sites), "sites": sites})
            if path.startswith("/api/v1/sites/") and path.endswith("/llms.txt"):
                sid = path[len("/api/v1/sites/") : -len("/llms.txt")]
                try:
                    return self._send_text(200, app.build_site_llms_txt(sid), "text/markdown; charset=utf-8")
                except KeyError:
                    return self._send_json(404, {"error": "site not found"})
            if path.startswith("/api/v1/sites/") and path.endswith("/sitemap.xml"):
                sid = path[len("/api/v1/sites/") : -len("/sitemap.xml")]
                try:
                    return self._send_text(200, app.build_site_sitemap_xml(sid), "application/xml; charset=utf-8")
                except KeyError:
                    return self._send_json(404, {"error": "site not found"})
            if path == "/api/v1/tickets":
                status_filter = qs_map.get("status", "")
                items = app.list_tickets(status_filter, qs_brand)
                return self._send_json(200, {"count": len(items), "tickets": items})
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
                return self._send_text(200, (STATIC_DIR / "index.html").read_text(encoding="utf-8"), "text/html; charset=utf-8")
            self._send_json(404, {"error": "not found"})

        def do_POST(self) -> None:
            path = urlparse(self.path).path
            try:
                body = self._read_json()
            except Exception:
                return self._send_json(400, {"error": "invalid json"})

            if path == "/api/v1/sites":
                try:
                    return self._send_json(201, app.register_site(body))
                except PermissionError as e:
                    return self._send_json(403, {"error": str(e)})
                except ValueError as e:
                    return self._send_json(400, {"error": str(e)})
            if path == "/api/v1/dispatch":
                try:
                    return self._send_json(201, app.create_dispatch(body))
                except PermissionError as e:
                    return self._send_json(422, {"error": str(e)})
                except ValueError as e:
                    return self._send_json(400, {"error": str(e)})
            if path == "/api/v1/scheduler/tick":
                return self._send_json(200, app.tick_scheduler(str(body.get("now_iso") or "")))
            if path == "/api/v1/pairing/rotate":
                tok = app.rotate_pair_token()
                return self._send_json(200, {"pair_token": tok})
            if path.startswith("/api/v1/tickets/") and path.endswith("/receipt"):
                if app.require_pair_token and self.headers.get("X-Via54-Pair-Token") != app.pair_token:
                    return self._send_json(401, {"error": "invalid or missing X-Via54-Pair-Token"})
                tid = path[len("/api/v1/tickets/") : -len("/receipt")]
                try:
                    return self._send_json(200, app.submit_receipt(tid, body))
                except PermissionError as e:
                    return self._send_json(422, {"error": str(e)})
                except KeyError:
                    return self._send_json(404, {"error": "ticket not found"})
                except ValueError as e:
                    return self._send_json(400, {"error": str(e)})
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
                                        "name": "dispatch_list_adapters",
                                        "description": "List all 18 L1/L2 site and social platform channel adapters.",
                                        "inputSchema": {"type": "object", "properties": {}},
                                    },
                                    {
                                        "name": "dispatch_list_sites",
                                        "description": "List all connected independent/enterprise websites (with llms.txt & sitemap.xml support).",
                                        "inputSchema": {"type": "object", "properties": {}},
                                    },
                                    {
                                        "name": "dispatch_register_site",
                                        "description": "Register a website (via54Brand, WordPress REST, Halo CMS, or Enterprise Webhook) with SSRF protection.",
                                        "inputSchema": {
                                            "type": "object",
                                            "properties": {
                                                "name": {"type": "string"},
                                                "base_url": {"type": "string"},
                                                "adapter": {"type": "string"},
                                                "description": {"type": "string"},
                                            },
                                            "required": ["name", "base_url"],
                                        },
                                    },
                                    {
                                        "name": "dispatch_publish",
                                        "description": "Publish content to an L1 site/official API (e.g. site_via54brand, wechat_oa_draft, x_oauth, reddit_oauth, youtube_oauth) OR create a safe L2 Chrome browser-handoff ticket (xiaohongshu, douyin, bilibili, kuaishou, wechat_channels, zhihu, juejin). Enforces zero cloud password/cookie storage.",
                                        "inputSchema": {
                                            "type": "object",
                                            "properties": {
                                                "platform": {"type": "string"},
                                                "content_id": {"type": "string"},
                                                "campaign_id": {"type": "string"},
                                                "title": {"type": "string"},
                                                "body_md": {"type": "string"},
                                                "tags": {"type": "array", "items": {"type": "string"}},
                                                "target_url": {"type": "string"},
                                                "site_id": {"type": "string"},
                                                "scheduled_at": {"type": "string"},
                                                "mode": {"type": "string", "enum": ["dry_run", "live"]},
                                            },
                                            "required": ["platform", "title"],
                                        },
                                    },
                                    {
                                        "name": "dispatch_create_handoff_ticket",
                                        "description": "Create an L2 human-in-the-loop Chrome handoff ticket (zero credential storage).",
                                        "inputSchema": {"type": "object", "properties": {"platform": {"type": "string"}, "title": {"type": "string"}, "body_md": {"type": "string"}}},
                                    },
                                    {
                                        "name": "dispatch_list_tickets",
                                        "description": "List dispatch tickets (optionally filtered by status: pending_human_publish, scheduled, published).",
                                        "inputSchema": {"type": "object", "properties": {"status": {"type": "string"}}},
                                    },
                                    {
                                        "name": "dispatch_submit_receipt",
                                        "description": "Confirm an L2 browser-handoff ticket with its live published external_url and emit post.published attribution event.",
                                        "inputSchema": {
                                            "type": "object",
                                            "properties": {
                                                "ticket_id": {"type": "string"},
                                                "external_url": {"type": "string"},
                                            },
                                            "required": ["ticket_id", "external_url"],
                                        },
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
                        if tname == "dispatch_list_adapters":
                            out = ADAPTER_CATALOG
                        elif tname == "dispatch_list_sites":
                            sites = app.list_sites()
                            out = {"count": len(sites), "sites": sites}
                        elif tname == "dispatch_register_site":
                            out = app.register_site(args)
                        elif tname in ("dispatch_publish", "dispatch_create_handoff_ticket"):
                            out = app.create_dispatch(args)
                        elif tname == "dispatch_list_tickets":
                            tickets = app.list_tickets(str(args.get("status") or ""))
                            out = {"count": len(tickets), "tickets": tickets}
                        elif tname == "dispatch_submit_receipt":
                            tid = str(args.get("ticket_id") or "")
                            out = app.submit_receipt(tid, args)
                        else:
                            return self._send_json(404, {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": "unknown tool"}})
                    except PermissionError as e:
                        return self._send_json(422, {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32003, "message": str(e)}})
                    except KeyError as e:
                        return self._send_json(404, {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32004, "message": str(e)}})
                    except ValueError as e:
                        return self._send_json(400, {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": str(e)}})
                    return self._send_json(200, {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}], "data": out}})
            self._send_json(404, {"error": "not found"})

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser(description="M2/M3 via54 Channel Dispatcher & Site Connector")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8102)
    parser.add_argument("--db", default="./data/dispatch.db")
    parser.add_argument("--hub-url", default=os.environ.get("VIA54_HUB_URL", ""))
    parser.add_argument("--allow-private-targets", action="store_true")
    parser.add_argument("--require-pair-token", action="store_true")
    parser.add_argument("--brand-export-dir", default="")
    args = parser.parse_args()

    app = DispatchApp(
        Path(args.db),
        hub_url=args.hub_url,
        allow_private=args.allow_private_targets,
        require_pair_token=args.require_pair_token,
        brand_export_dir=args.brand_export_dir,
    )
    class HighConcurrencyHTTPServer(ThreadingHTTPServer):
        request_queue_size = 64
        daemon_threads = True
        allow_reuse_address = True
    srv = HighConcurrencyHTTPServer((args.host, args.port), make_handler(app))
    print(f"[dispatch] standalone server listening on http://{args.host}:{args.port}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
