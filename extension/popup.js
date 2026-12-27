const DEFAULT_HUB = "http://127.0.0.1:8100";
const PLAT_NAMES = {
  xiaohongshu: "小红书",
  douyin: "抖音",
  wechat_channels: "微信视频号",
  bilibili: "B站",
  kuaishou: "快手",
  zhihu: "知乎",
};

let hubBase = DEFAULT_HUB;
let lastExtracted = null;

function switchTab(id) {
  ["auto", "dispatch", "page"].forEach((t) => {
    document.getElementById("tab-" + t).classList.toggle("active", t === id);
    document.getElementById("pane-" + t).classList.toggle("hidden", t !== id);
  });
  if (id === "dispatch") loadPendingTickets();
  if (id === "page") loadContentOptions();
}

document.getElementById("tab-auto").onclick = () => switchTab("auto");
document.getElementById("tab-dispatch").onclick = () => switchTab("dispatch");
document.getElementById("tab-page").onclick = () => switchTab("page");

function renderSyncSummary(sum) {
  const box = document.getElementById("plat-status");
  if (!sum) {
    box.innerHTML = '<div style="color:#64748B;">尚未运行后台同步，点击上方「立即全平台同步」开始。</div>';
    return;
  }
  document.getElementById("last-run").textContent = sum.last_run ? new Date(sum.last_run).toLocaleTimeString("zh-CN") : "—";
  const plats = sum.platforms || {};
  box.innerHTML = Object.entries(PLAT_NAMES).map(([k, name]) => {
    const st = plats[k] || "unknown";
    const badge = st === "ok"
      ? '<span class="badge ok">已连通 · 自动同步中</span>'
      : '<span class="badge warn">请在本机浏览器登录后台</span>';
    return `<div class="plat-row"><strong>${name}</strong>${badge}</div>`;
  }).join("");
}

function initAutoPane() {
  chrome.storage.local.get(["via54_cfg", "via54_sync_summary"], (res) => {
    const cfg = { hub_base: DEFAULT_HUB, auto_sync: true, interval_min: 15, ...(res.via54_cfg || {}) };
    hubBase = cfg.hub_base.replace(/\/+$/, "");
    document.getElementById("hubBase").value = hubBase;
    document.getElementById("autoSync").checked = !!cfg.auto_sync;
    document.getElementById("intervalMin").value = String(cfg.interval_min || 15);
    renderSyncSummary(res.via54_sync_summary);
  });
}

document.getElementById("btn-save-cfg").onclick = () => {
  const cfg = {
    hub_base: (document.getElementById("hubBase").value.trim() || DEFAULT_HUB).replace(/\/+$/, ""),
    auto_sync: document.getElementById("autoSync").checked,
    interval_min: Number(document.getElementById("intervalMin").value || 15),
  };
  hubBase = cfg.hub_base;
  chrome.runtime.sendMessage({ type: "VIA54_UPDATE_CFG", cfg }, () => {
    document.getElementById("auto-msg").textContent = "已保存定时同步配置";
  });
};

document.getElementById("btn-sync-now").onclick = () => {
  const msg = document.getElementById("auto-msg");
  msg.textContent = "正在静默同步 6 大创作者后台…";
  chrome.runtime.sendMessage({ type: "VIA54_RUN_AUTO_SYNC_NOW" }, (resp) => {
    if (resp?.ok) {
      renderSyncSummary(resp.summary);
      msg.textContent = `同步完成：回传 ${resp.summary.synced_posts} 条作品最新数据`;
    } else {
      msg.textContent = "同步失败，请检查工作台地址是否可达";
    }
  });
};

async function loadPendingTickets() {
  const listEl = document.getElementById("list");
  const tokInput = document.getElementById("pairToken");
  chrome.storage.local.get(["via54_pair_token"], (res) => { tokInput.value = res.via54_pair_token || ""; });
  tokInput.onchange = () => chrome.storage.local.set({ via54_pair_token: tokInput.value.trim() });

  try {
    const res = await fetch(`${hubBase}/m/dispatch/api/v1/tickets?status=pending_human_publish`);
    const data = await res.json();
    const tickets = data.tickets || [];
    if (!tickets.length) {
      listEl.innerHTML = '<div class="card" style="color:#64748B;">暂无待确认的 L2 发布工单。</div>';
      return;
    }
    listEl.innerHTML = "";
    for (const t of tickets) {
      const div = document.createElement("div");
      div.className = "card";
      div.innerHTML = `
        <div><strong>[${t.platform}]</strong> ${t.title}</div>
        <div style="color:#64748B;font-size:11px;margin:3px 0;">${t.ticket_id}</div>
        <input placeholder="发布后粘贴线上外链 URL" data-url="${t.ticket_id}" />
        <button class="act" data-prefill="${t.ticket_id}" style="margin-right:6px;">1. 预填编辑器</button>
        <button class="act ok" data-receipt="${t.ticket_id}">2. 提交回执</button>
      `;
      div.querySelector(`[data-prefill="${t.ticket_id}"]`).onclick = async () => {
        const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
        if (tab?.id) chrome.tabs.sendMessage(tab.id, { type: "VIA54_PREFILL_TICKET", ticket: t });
      };
      div.querySelector(`[data-receipt="${t.ticket_id}"]`).onclick = async () => {
        const extUrl = div.querySelector(`[data-url="${t.ticket_id}"]`).value.trim();
        if (!extUrl) return;
        const headers = { "Content-Type": "application/json" };
        if (tokInput.value.trim()) headers["X-Via54-Pair-Token"] = tokInput.value.trim();
        await fetch(`${hubBase}/m/dispatch/api/v1/tickets/${t.ticket_id}/receipt`, {
          method: "POST", headers, body: JSON.stringify({ external_url: extUrl }),
        });
        loadPendingTickets();
      };
      listEl.appendChild(div);
    }
  } catch (err) {
    listEl.innerHTML = `<div class="card" style="color:#DC2626;">连接失败 (${hubBase}): ${err.message}</div>`;
  }
}

async function loadContentOptions() {
  const sel = document.getElementById("sync-cid");
  try {
    const d = await fetch(`${hubBase}/api/v1/attribution`).then((r) => r.json());
    const list = d.contents || [];
    if (list.length) sel.innerHTML = list.map((c) => `<option value="${c.content_id}">${(c.title || c.content_id).slice(0, 28)}</option>`).join("");
  } catch {}
}

document.getElementById("btn-extract").onclick = async () => {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab?.id) return;
  chrome.tabs.sendMessage(tab.id, { type: "VIA54_EXTRACT_CREATOR_STATS" }, (resp) => {
    const preview = document.getElementById("extract-preview");
    if (chrome.runtime.lastError || !resp?.ok) {
      preview.textContent = "当前标签页不是受支持的创作者后台页面。";
      return;
    }
    lastExtracted = resp.payload;
    preview.textContent = `已采集 [${lastExtracted.platform}] 《${lastExtracted.post_title}》，提取 ${(lastExtracted.comments || []).length} 条评论。`;
    document.getElementById("m-views").textContent = String(lastExtracted.views || 0);
    document.getElementById("m-likes").textContent = String(lastExtracted.likes || 0);
    document.getElementById("m-favs").textContent = String(lastExtracted.favorites || 0);
    document.getElementById("m-cmts").textContent = String(lastExtracted.comments_count || 0);
    document.getElementById("metrics-grid").classList.remove("hidden");
    document.getElementById("btn-push-sync").classList.remove("hidden");
  });
};

document.getElementById("btn-push-sync").onclick = async () => {
  if (!lastExtracted) return;
  const st = document.getElementById("sync-status");
  const r = await fetch(`${hubBase}/m/pulse-analytics/api/v1/engagement/ingest`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...lastExtracted, content_id: document.getElementById("sync-cid").value || "" }),
  }).then((x) => x.json());
  st.textContent = r.error ? `失败：${r.error}` : `已同步，新增 ${r.comments_captured} 条评论、转入 ${r.leads_forwarded} 条线索`;
};

document.getElementById("btn-ecom-seller").onclick = async () => {
  const st = document.getElementById("ecom-status");
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab?.id) return;
  chrome.tabs.sendMessage(tab.id, { type: "VIA54_EXTRACT_ECOM_SELLER" }, async (resp) => {
    if (chrome.runtime.lastError || !resp?.ok) {
      st.textContent = "请先打开生意参谋 / 京东商智 / 抖店罗盘 / 千帆 / Amazon 卖家后台页面。";
      return;
    }
    const r = await fetch(`${hubBase}/m/pulse-analytics/api/v1/ecom/seller/ingest`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...resp.payload, content_id: document.getElementById("sync-cid").value || "" }),
    }).then((x) => x.json());
    st.textContent = r.error ? `失败：${r.error}` : `已回传 [${r.platform}] UV ${r.uv} · 订单 ${r.orders_count} · GMV ¥${r.gmv_rmb}`;
  });
};

document.getElementById("btn-ecom-audit").onclick = async () => {
  const st = document.getElementById("ecom-status");
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab?.id) return;
  st.textContent = "正在提取当前商品页 HTML 并执行电商 SEO / GEO 诊断…";
  try {
    const [{ result }] = await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      func: () => ({
        url: location.href,
        title: document.title || "",
        html: document.documentElement.outerHTML.slice(0, 350000),
      }),
    });
    const r = await fetch(`${hubBase}/m/geo-lab/api/v1/ecom/pages`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ product_url: result.url, title: result.title, html: result.html, audit_now: true }),
    }).then((x) => x.json());
    st.textContent = r.error ? `失败：${r.error}` : `已入池并体检 [${r.platform_name}] SEO ${r.seo_score} 分 · AI 购物 GEO ${r.geo_score} 分`;
  } catch (err) {
    st.textContent = `无法读取当前页面：${err.message}`;
  }
};

initAutoPane();
