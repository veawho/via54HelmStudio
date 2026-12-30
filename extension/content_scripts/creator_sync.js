/**
 * via54Helm Creator Center Visible Stats & Comment Extractor (Read-Only)
 * Strictly reads visible DOM text on official creator dashboards upon user click.
 * Zero credential access, zero automated clicking, zero network interception.
 */
(() => {
  const HOST_TO_PLATFORM = [
    ["xiaohongshu.com", "xiaohongshu"],
    ["douyin.com", "douyin"],
    ["channels.weixin.qq.com", "wechat_channels"],
    ["mp.weixin.qq.com", "wechat_oa"],
    ["kuaishou.com", "kuaishou"],
    ["bilibili.com", "bilibili"],
    ["zhihu.com", "zhihu"],
    ["juejin.cn", "juejin"],
    ["tiktok.com", "tiktok"],
    ["x.com", "x"],
    ["twitter.com", "x"],
    ["facebook.com", "facebook"],
    ["youtube.com", "youtube"],
    ["reddit.com", "reddit"],
  ];

  function detectPlatform() {
    const h = (location.hostname || "").toLowerCase();
    for (const [domain, plat] of HOST_TO_PLATFORM) {
      if (h.includes(domain)) return plat;
    }
    return "unknown";
  }

  function parseCnNumber(raw) {
    if (!raw) return 0;
    const clean = String(raw).replace(/[,，\s]/g, "");
    const m = clean.match(/^(\d+(?:\.\d+)?)(万|w|W|k|K)?$/);
    if (!m) return 0;
    let num = parseFloat(m[1]);
    const unit = m[2] || "";
    if (unit === "万" || unit === "w" || unit === "W") num *= 10000;
    else if (unit === "k" || unit === "K") num *= 1000;
    return Math.round(num);
  }

  function extractMetricFromText(pageText, keywords) {
    for (const kw of keywords) {
      // Pattern 1: "曝光 1.2万" or "点赞：96"
      const r1 = new RegExp(`${kw}[量数]?[：:\\s\\n]{0,6}(\\d+(?:\\.\\d+)?(?:万|w|W|k|K)?)`);
      const m1 = pageText.match(r1);
      if (m1) return parseCnNumber(m1[1]);
      // Pattern 2: "1,280\n阅读"
      const r2 = new RegExp(`(\\d+(?:,\\d+)*(?:\\.\\d+)?(?:万|w|W|k|K)?)[\\s\\n]{1,4}${kw}`);
      const m2 = pageText.match(r2);
      if (m2) return parseCnNumber(m2[1]);
    }
    return 0;
  }

  function extractVisibleComments() {
    const selectors = [
      '[class*="comment-item"]',
      '[class*="commentItem"]',
      '[data-e2e*="comment"]',
      ".comment-list li",
      ".reply-item",
    ];
    const seen = new Set();
    const out = [];
    for (const sel of selectors) {
      const nodes = document.querySelectorAll(sel);
      for (const node of nodes) {
        const raw = (node.innerText || "").trim();
        if (!raw || raw.length < 4 || raw.length > 300) continue;
        const lines = raw.split(/\n+/).map((s) => s.trim()).filter(Boolean);
        const author = lines.length >= 2 ? lines[0].slice(0, 32) : "创作者后台访客";
        const text = (lines.length >= 2 ? lines.slice(1).join(" ") : lines[0]).slice(0, 240);
        const key = `${author}|${text}`;
        if (seen.has(key)) continue;
        seen.add(key);
        out.push({ author, text });
        if (out.length >= 30) return out;
      }
    }
    return out;
  }

  chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
    if (!msg || msg.type !== "VIA54_EXTRACT_CREATOR_STATS") return;
    const bodyText = (document.body?.innerText || "").slice(0, 30000);
    const titleEl = document.querySelector("h1, h2, [class*='title']");
    const postTitle = ((titleEl?.innerText || document.title || "").trim()).slice(0, 80);

    const payload = {
      platform: detectPlatform(),
      post_title: postTitle,
      post_url: location.href,
      source_mode: "chrome_extension",
      views: extractMetricFromText(bodyText, ["曝光", "观看", "播放", "阅读", "浏览", "Views", "Impressions", "Reach"]),
      likes: extractMetricFromText(bodyText, ["点赞", "获赞", "赞同", "赞", "Likes", "Reactions", "Upvotes"]),
      favorites: extractMetricFromText(bodyText, ["收藏", "Bookmarks", "Saves"]),
      comments_count: extractMetricFromText(bodyText, ["评论", "Comments", "Replies"]),
      shares: extractMetricFromText(bodyText, ["分享", "转发", "Shares", "Reposts", "Retweets"]),
      comments: extractVisibleComments(),
    };
    sendResponse({ ok: true, payload });
  });
})();
