// Injected into the page before each still: swaps customer names, phone numbers and emails for fictional
// ones, hides the cursor and scrollbars, and keeps watching so client-side navigation stays masked.
// Re-injecting replaces the previous observer, so it is safe to run before every shot.
//
// Before injecting, set the swaps for this org (window.__mask.extra) and, for a before/after pair, the
// phone numbers both sides must share (window.__mask.phones). Copy this file per video and fill NAMES;
// keep the filled copy under tmp/, never in the skill or a repository.
//
// Free text that reveals a client's business (notes, descriptions) is replaced per shot with
// window.__mask.text("first words of the text", "fictional text").
(() => {
  const M = (window.__mask = window.__mask || {});
  M.obs?.disconnect();
  // [pattern, replacement], applied in order: longer names before the shorter names they contain.
  // Examples only: replace them with this org's real names on the left and fictional ones on the right.
  const NAMES = [
    [/Acme News \| Daily/g, "Example Media | Daily"],
    [/Acme News/g, "Example Media"],
    [/acmenews\.com/gi, "examplemedia.example"],
  ];
  M.names = [...NAMES, ...(M.extra || [])];
  M.org = M.org || "Example Media";
  M.title = M.title || null;
  M.phones = M.phones || new Map();
  // Keyed by the last 10 digits so "+15550100100" and "(555) 010-0100" get the same fake number.
  const phone = (s) => {
    const key = s.replace(/\D/g, "").slice(-10);
    if (!M.phones.has(key)) M.phones.set(key, `555 010 ${String(142 + 37 * M.phones.size).padStart(4, "0")}`);
    return M.phones.get(key);
  };
  const PHONE = /(?<![\w.])(\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}(?!\d)/g;
  const EMAIL = /[\w.+-]+@[\w-]+(\.[\w-]+)+/g;
  M.swap = (v) => {
    let o = v;
    for (const [re, to] of M.names) o = o.replace(re, to);
    return o
      .replace(EMAIL, (e) => (e.endsWith("example.com") ? e : "alex@example.com"))
      .replace(PHONE, (s) => (/^555 010 \d{4}$/.test(s.trim()) ? s : phone(s)));
  };
  M.run = () => {
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    let n;
    while ((n = w.nextNode())) {
      const v = M.swap(n.nodeValue);
      if (v !== n.nodeValue) n.nodeValue = v;
    }
    document.querySelectorAll("input, textarea").forEach((el) => {
      const v = M.swap(el.value);
      if (v !== el.value) el.value = v;
    });
    document.querySelectorAll("[title],[aria-label],[placeholder]").forEach((el) => {
      for (const a of ["title", "aria-label", "placeholder"]) {
        const v = el.getAttribute(a);
        if (v && M.swap(v) !== v) el.setAttribute(a, M.swap(v));
      }
    });
    // An org switcher shows the org's initial in an avatar: make it follow the fictional name.
    const initial = M.org[0];
    document.querySelectorAll("span, div").forEach((el) => {
      if (el.childElementCount === 0 && /^[A-Z]$/.test(el.textContent) && el.textContent !== initial &&
          el.closest("button, [role=button], [aria-haspopup]")?.textContent.includes(M.org)) el.textContent = initial;
    });
    if (M.title) document.title = M.title;
  };
  M.css = (id, css) => {
    let s = document.getElementById(id);
    if (!s) { s = document.createElement("style"); s.id = id; document.head.appendChild(s); }
    s.textContent = css;
  };
  // Replaces the text of every text node whose own text starts with `startsWith`; returns how many.
  M.text = (startsWith, to) => {
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    let n, hit = 0;
    while ((n = w.nextNode())) if (n.nodeValue.trim().startsWith(startsWith)) { n.nodeValue = to; hit++; }
    return hit;
  };
  M.css("showcase-css", "*{cursor:none!important} ::-webkit-scrollbar{display:none} *{scrollbar-width:none}");
  let busy = false;
  M.obs = new MutationObserver(() => {
    if (busy) return;
    busy = true;
    setTimeout(() => { M.run(); busy = false; }, 30);
  });
  M.obs.observe(document.body, { childList: true, subtree: true, characterData: true });
  M.run();
  return "ok";
})();
