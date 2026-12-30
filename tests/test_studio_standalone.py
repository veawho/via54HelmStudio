import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "composer"))
sys.path.insert(0, str(ROOT / "shared"))

import server as composer_server
import variant_engine


class TestVia54HelmStudioStandalone(unittest.TestCase):
    def test_draft_approval_and_variants(self):
        with tempfile.TemporaryDirectory() as td:
            app = composer_server.ComposerApp(Path(td) / "composer.db")
            try:
                saved = app.save_content({
                    "brand_id": "demo_cn",
                    "title": "实测 30 天全链路增长复盘",
                    "body": "## 直接给结论\n采用 14 端原生变体分发后，完播与引用率提升 38%。",
                    "tags": ["增长", "GEO"],
                })
                cid = saved["content_id"]
                appr = app.update_approval(cid, {"status": "approved", "reviewer": "qa", "note": "合规通过"})
                self.assertEqual(appr["approval_status"], "approved")
                v = variant_engine.generate_all_platform_variants(
                    saved["title"], saved.get("body_md") or "## 直接给结论\n实测复盘提升 38%。", ["增长", "GEO"], composer_server.PLATFORM_SPECS, ["xiaohongshu", "zhihu"], use_llm=False
                )
                self.assertIn("xiaohongshu", v)
                self.assertIn("zhihu", v)

                # Verify 2026 article variants, previews & preflight rules for Kuaishou, TikTok, X, Facebook
                v4 = variant_engine.generate_all_platform_variants(
                    "We audited 72 pages and fixed AI crawler blocks in 2026",
                    "We tested 72 pages and cut WAF errors from 8.1% to 0%.\n- 23.6% of sites block AI bots\n- Answer-First tables boost extraction 4x\n- Read full report: https://via54.net/guide\n- Save this checklist",
                    ["GEO", "SEO", "AISearch", "Benchmark"],
                    composer_server.PLATFORM_SPECS,
                    ["kuaishou", "tiktok", "x", "facebook"],
                    use_llm=False,
                )
                self.assertIn("1st Reply", v4["x"]["body"])
                self.assertNotIn("https://", v4["x"]["body"].split("--- 1st Reply:")[0])
                self.assertIn("Link in comments:", v4["facebook"]["body"])
                self.assertNotIn("https://", v4["facebook"]["body"].split("Link in comments:")[0])
                self.assertIn("Slide 1:", v4["tiktok"]["body"])
                self.assertNotIn("https://", v4["tiktok"]["body"])
                self.assertIn("第1卡", v4["kuaishou"]["body"])
                self.assertNotIn("https://", v4["kuaishou"]["body"])

                audit = composer_server.run_preflight_audit(
                    "AI Search Audit",
                    "Check full report at https://via54.net/guide and 加微信 vx123",
                    ["GEO"],
                    ["x", "facebook", "tiktok", "kuaishou"],
                )
                scopes = {i["scope"] for i in audit["issues"]}
                self.assertTrue({"x", "facebook", "tiktok", "kuaishou"}.issubset(scopes))
            finally:
                app.conn.close()


if __name__ == "__main__":
    unittest.main()
