/**
 * via54OmniHub v0.5 E-Commerce Seller Dashboard & Product Page Read-Only Extractor
 * Strictly reads visible DOM text on official seller dashboards upon user click.
 * Zero credential access, zero automated clicking, zero network interception.
 */
(() => {
  const HOST_TO_ECOM = [
    ["taobao.com", "taobao_tmall"],
    ["tmall.com", "taobao_tmall"],
    ["jd.com", "jd"],
    ["pinduoduo.com", "pinduoduo"],
    ["jinritemai.com", "douyin_shop"],
    ["ark.xiaohongshu.com", "xhs_shop"],
    ["store.weixin.qq.com", "wechat_shop"],
    ["amazon.", "amazon"],
    ["tiktokglobalshop.com", "tiktok_shop"],
    ["shopee.", "shopee"],
    ["meituan.com", "meituan_health"],
    ["ele.me", "eleme_health"],
  ];

  function detectEcomPlatform() {
    const h = (location.hostname || "").toLowerCase();
    for (const [domain, plat] of HOST_TO_ECOM) {
      if (h.includes(domain)) return plat;
    }
    return "custom_dtc";
  }

  function parseNumber(raw) {
    if (!raw) return 0;
    const clean = String(raw).replace(/[¥￥$,，\s]/g, "");
    const m = clean.match(/^(\d+(?:\.\d+)?)(万|w|W|k|K)?$/);
    if (!m) return 0;
    let num = parseFloat(m[1]);
    const unit = m[2] || "";
    if (unit === "万" || unit === "w" || unit === "W") num *= 10000;
    else if (unit === "k" || unit === "K") num *= 1000;
    return Math.round(num * 100) / 100;
  }

  function extractMetric(pageText, keywords) {
    for (const kw of keywords) {
      const r1 = new RegExp(`${kw}[数额量]?[：:\\s\\n]{0,8}[¥￥$]?(\\d+(?:,\\d+)*(?:\\.\\d+)?(?:万|w|W|k|K)?)`);
      const m1 = pageText.match(r1);
      if (m1) return parseNumber(m1[1]);
      const r2 = new RegExp(`[¥￥$]?(\\d+(?:,\\d+)*(?:\\.\\d+)?(?:万|w|W|k|K)?)[\\s\\n]{1,4}${kw}`);
      const m2 = pageText.match(r2);
      if (m2) return parseNumber(m2[1]);
    }
    return 0;
  }

  chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
    if (!msg) return;
    if (msg.type === "VIA54_EXTRACT_ECOM_SELLER") {
      const bodyText = (document.body?.innerText || "").slice(0, 40000);
      const platform = detectEcomPlatform();
      const payload = {
        platform,
        store_name: (document.title || platform).slice(0, 50),
        product_url: location.href,
        product_title: (document.querySelector("h1, h2")?.innerText || document.title || "电商店铺概览").trim().slice(0, 80),
        source_mode: "chrome_seller_companion",
        uv: Math.round(extractMetric(bodyText, ["访客数", "商品访客", "UV", "Sessions", "Page Views"])),
        pv: Math.round(extractMetric(bodyText, ["浏览量", "商详浏览", "PV", "Page Views"])),
        add_to_cart: Math.round(extractMetric(bodyText, ["加购人数", "加购件数", "加购", "Add to Cart"])),
        orders_count: Math.round(extractMetric(bodyText, ["支付订单数", "成交订单", "订单数", "Orders", "Units ordered"])),
        gmv_rmb: extractMetric(bodyText, ["支付金额", "成交金额", "销售额", "GMV", "Ordered product sales"]),
      };
      sendResponse({ ok: true, payload });
    }
  });
})();
