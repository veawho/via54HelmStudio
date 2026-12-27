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
            finally:
                app.conn.close()


if __name__ == "__main__":
    unittest.main()
