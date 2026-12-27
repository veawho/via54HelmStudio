/**
 * via54OmniHub v0.4 Background Zero-Click Auto-Sync Companion (Service Worker)
 * - Runs on chrome.alarms every N minutes (default 15m) inside user's own local browser.
 * - Uses native browser credentials ("include") strictly on official creator studio read-only endpoints.
 * - NEVER reads, exports, or transmits any cookie/password; only pushes sanitized metrics & comments to via54OmniHub.
 */
const DEFAULT_CFG = {
  hub_base: "http://127.0.0.1:8100",
  auto_sync: true,
  interval_min: 15,
};

const PLATFORM_PROBES = [
  {
    platform: "xiaohongshu",
    name: "小红书",
    url: "https://creator.xiaohongshu.com/api/galaxy/creator/data/note_stats/new?page=1&page_size=10&sort_by=time&sort_order=desc",
    extract: (d) => {
      const notes = d?.data?.note_infos || d?.data?.notes || [];
      return notes.slice(0, 10).map((n) => ({
        post_title: n.title || n.display_title || "小红书笔记",
        post_url: n.note_id ? `https://www.xiaohongshu.com/explore/${n.note_id}` : "https://creator.xiaohongshu.com/",
        views: Number(n.imp_count || n.read_count || n.views || 0),
        clicks: Number(n.read_count || n.click_count || 0),
        likes: Number(n.like_count || n.likes || 0),
        favorites: Number(n.collect_count || n.favorites || 0),
        comments_count: Number(n.comment_count || n.comments || 0),
        shares: Number(n.share_count || n.shares || 0),
      }));
    },
  },
  {
    platform: "douyin",
    name: "抖音",
    url: "https://creator.douyin.com/janus/douyin/creator/pc/work_list?status=0&count=10&max_cursor=0&scene=star_atlas&device_platform=android",
    extract: (d) => {
      const items = d?.aweme_list || d?.data?.aweme_list || [];
      return items.slice(0, 10).map((w) => {
        const st = w.statistics || {};
        return {
          post_title: (w.desc || "抖音作品").slice(0, 80),
          post_url: w.aweme_id ? `https://www.douyin.com/video/${w.aweme_id}` : "https://creator.douyin.com/",
          views: Number(st.play_count || 0),
          likes: Number(st.digg_count || 0),
          favorites: Number(st.collect_count || 0),
          comments_count: Number(st.comment_count || 0),
          shares: Number(st.share_count || 0),
        };
      });
    },
  },
  {
    platform: "bilibili",
    name: "B站",
    url: "https://member.bilibili.com/x/web/archives?status=pubed&pn=1&ps=10",
    extract: (d) => {
      const arcs = d?.data?.arc_audits || [];
      return arcs.slice(0, 10).map((row) => {
        const a = row.Archive || {};
        const st = row.stat || {};
        return {
          post_title: a.title || a.bvid || "B站稿件",
          post_url: a.bvid ? `https://www.bilibili.com/video/${a.bvid}` : "https://member.bilibili.com/",
          views: Number(st.view || 0),
          likes: Number(st.like || 0),
          favorites: Number(st.favorite || 0),
          comments_count: Number(st.reply || 0),
          shares: Number(st.share || 0),
          clicks: Number(st.coin || 0),
        };
      });
    },
  },
  {
    platform: "zhihu",
    name: "知乎",
    url: "https://www.zhihu.com/api/v4/creator/analysis/content/overview?content_type=all&limit=10&offset=0",
    extract: (d) => {
      const items = d?.data || [];
      return items.slice(0, 10).map((it) => ({
        post_title: (it.title || "知乎内容").slice(0, 80),
        post_url: it.url || "https://www.zhihu.com/creator",
        views: Number(it.read_count || it.play_count || it.pv || 0),
        likes: Number(it.voteup_count || it.reaction_count || 0),
        favorites: Number(it.collect_count || 0),
        comments_count: Number(it.comment_count || 0),
        shares: Number(it.share_count || 0),
      }));
    },
  },
  {
    platform: "wechat_channels",
    name: "微信视频号",
    url: "https://channels.weixin.qq.com/cgi-bin/mmfinderassistant-bin/post/post_list",
    method: "POST",
    body: { pageSize: 10, currentPage: 1 },
    extract: (d) => {
      const list = d?.data?.list || [];
      return list.slice(0, 10).map((it) => ({
        post_title: (it.desc?.description || "视频号作品").slice(0, 80),
        post_url: "https://channels.weixin.qq.com/platform/post/list",
        views: Number(it.readCount || 0),
        likes: Number(it.likeCount || 0),
        favorites: Number(it.favCount || 0),
        comments_count: Number(it.commentCount || 0),
        shares: Number(it.forwardCount || 0),
      }));
    },
  },
  {
    platform: "kuaishou",
    name: "快手",
    url: "https://cp.kuaishou.com/rest/cp/works/v2/video/pc/photo/list",
    method: "POST",
    body: { page: 1, pageSize: 10 },
    extract: (d) => {
      const list = d?.data?.list || [];
      return list.slice(0, 10).map((it) => ({
        post_title: (it.caption || "快手作品").slice(0, 80),
        post_url: it.photoId ? `https://www.kuaishou.com/short-video/${it.photoId}` : "https://cp.kuaishou.com/",
        views: Number(it.playCount || 0),
        likes: Number(it.likeCount || 0),
        favorites: Number(it.collectCount || 0),
        comments_count: Number(it.commentCount || 0),
        shares: Number(it.shareCount || 0),
      }));
    },
  },
];

async function getConfig() {
  return new Promise((resolve) => {
    chrome.storage.local.get(["via54_cfg"], (res) => resolve({ ...DEFAULT_CFG, ...(res.via54_cfg || {}) }));
  });
}

async function scheduleAlarm() {
  const cfg = await getConfig();
  await chrome.alarms.clear("via54_auto_sync");
  if (cfg.auto_sync) {
    chrome.alarms.create("via54_auto_sync", { periodInMinutes: Math.max(5, Number(cfg.interval_min || 15)) });
  }
}

async function runBackgroundAutoSync() {
  const cfg = await getConfig();
  const hubBase = String(cfg.hub_base || DEFAULT_CFG.hub_base).replace(/\/+$/, "");
  const ingestUrl = `${hubBase}/m/pulse-analytics/api/v1/engagement/ingest`;
  const hbUrl = `${hubBase}/m/pulse-analytics/api/v1/companion/heartbeat`;

  const statusMap = {};
  let syncedPosts = 0;
  let needsLoginCount = 0;

  for (const p of PLATFORM_PROBES) {
    try {
      const fetchOpts = {
        method: p.method || "GET",
        credentials: "include",
        headers: { Accept: "application/json" },
      };
      if (p.body) {
        fetchOpts.headers["Content-Type"] = "application/json";
        fetchOpts.body = JSON.stringify(p.body);
      }
      const resp = await fetch(p.url, fetchOpts);
      if (!resp.ok || resp.status === 401 || resp.status === 403) {
        statusMap[p.platform] = "needs_login";
        needsLoginCount++;
        continue;
      }
      const data = await resp.json();
      const rows = p.extract(data) || [];
      if (!rows.length && (data?.code === -101 || data?.errCode || data?.status_code === 8)) {
        statusMap[p.platform] = "needs_login";
        needsLoginCount++;
        continue;
      }
      statusMap[p.platform] = "ok";
      for (const row of rows) {
        await fetch(ingestUrl, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            ...row,
            platform: p.platform,
            source_mode: "chrome_companion_auto",
          }),
        }).catch(() => {});
        syncedPosts++;
      }
    } catch {
      statusMap[p.platform] = "needs_login";
      needsLoginCount++;
    }
  }

  // Send companion heartbeat to via54OmniHub
  try {
    await fetch(hbUrl, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ platforms: statusMap, interval_min: cfg.interval_min }),
    });
  } catch {}

  const summary = {
    last_run: new Date().toISOString(),
    synced_posts: syncedPosts,
    platforms: statusMap,
  };
  chrome.storage.local.set({ via54_sync_summary: summary });

  if (syncedPosts > 0) {
    chrome.action.setBadgeBackgroundColor({ color: "#059669" });
    chrome.action.setBadgeText({ text: String(syncedPosts) });
  } else if (needsLoginCount > 0) {
    chrome.action.setBadgeBackgroundColor({ color: "#D97706" });
    chrome.action.setBadgeText({ text: "!" });
  } else {
    chrome.action.setBadgeText({ text: "" });
  }
  return summary;
}

chrome.runtime.onInstalled.addListener(() => {
  scheduleAlarm();
});

chrome.runtime.onStartup.addListener(() => {
  scheduleAlarm();
});

chrome.alarms.onAlarm.addListener((alarm) => {
  if (alarm.name === "via54_auto_sync") {
    runBackgroundAutoSync();
  }
});

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (!msg) return;
  if (msg.type === "VIA54_RUN_AUTO_SYNC_NOW") {
    runBackgroundAutoSync().then((res) => sendResponse({ ok: true, summary: res }));
    return true;
  }
  if (msg.type === "VIA54_UPDATE_CFG") {
    chrome.storage.local.set({ via54_cfg: msg.cfg }, () => {
      scheduleAlarm().then(() => sendResponse({ ok: true }));
    });
    return true;
  }
});
