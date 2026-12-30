/**
 * via54Helm L2 Safe Prefill Content Script
 * Strictly pre-fills title & body in creator editors; NEVER auto-clicks the final Publish button
 * and NEVER reads or exfiltrates document.cookie / passwords.
 */
chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (!msg || msg.type !== "VIA54_PREFILL_TICKET" || !msg.ticket) return;
  const { title, body_md, tags } = msg.ticket;

  const titleSelectors = [
    'input[placeholder*="标题"]',
    'textarea[placeholder*="标题"]',
    'input[placeholder*="Title" i]',
    'textarea[placeholder*="Title" i]',
    '.title-input input',
    'input[name="title"]',
  ];
  const bodySelectors = [
    '[data-testid="tweetTextarea_0"]',
    '[contenteditable="true"]',
    'textarea[placeholder*="正文"]',
    'textarea[placeholder*="Caption" i]',
    'textarea[placeholder*="Write" i]',
    '.ql-editor',
    '.ProseMirror',
  ];

  let filledTitle = false;
  for (const sel of titleSelectors) {
    const el = document.querySelector(sel);
    if (el) {
      el.focus();
      el.value = title || "";
      el.dispatchEvent(new Event("input", { bubbles: true }));
      filledTitle = true;
      break;
    }
  }

  let filledBody = false;
  const tagTail = (tags || []).length ? "\n\n" + tags.map((t) => `#${t}`).join(" ") : "";
  const fullBody = (body_md || "") + tagTail;
  for (const sel of bodySelectors) {
    const el = document.querySelector(sel);
    if (el) {
      el.focus();
      if ("value" in el) {
        el.value = fullBody;
      } else {
        el.innerText = fullBody;
      }
      el.dispatchEvent(new Event("input", { bubbles: true }));
      filledBody = true;
      break;
    }
  }
  sendResponse({ ok: true, filledTitle, filledBody, note: "请人工复核排版与封面后手动点击发布，并回传链接。" });
});
