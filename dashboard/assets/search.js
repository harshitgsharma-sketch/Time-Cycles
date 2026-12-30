// Site-wide search and the site map shared by every page, including the separate dashboards in sibling folders.
// tcSearch(input, base): attaches a results list to an <input>. base is the site root relative to the page ("" or "../").
// It loads data/hub.js and assets/glossary.js on first use if the page doesn't have them yet.
(function () {
  const PAGES = [
    { t: "Findings", h: "index.html", d: "What holds up, what doesn't, the ten areas", k: "home front door start" },
    { t: "Where we are now", h: "now.html", d: "Today's readings with how far to trust each", k: "current today reading signal" },
    { t: "What works for an Indian investor", h: "guide.html", d: "The short list, plus a tax and costs calculator", k: "guide india investor tax cost stcg ltcg stt calculator sip" },
    { t: "All claims", h: "claims.html", d: "Search and filter every tested claim", k: "search filter list" },
    { t: "Cycle map", h: "map.html", d: "Every cycle on one time scale", k: "timeline period scale" },
    { t: "Ten new tests", h: "lab.html", d: "December 2026 pre-registered studies", k: "lab expiry tax fake gurus studies" },
    { t: "Cycle Court", h: "court.html", d: "Test your own timing claim on the Sensex", k: "court try test claim" },
    { t: "Forward ledger", h: "ledger.html", d: "Predictions made before the fact, then scored", k: "predictions forecasts track record timestamp" },
    { t: "Creator track records", h: "creators.html", d: "Every scored market creator on one board, with the CSV", k: "youtube gurus forecasters astrologers calls hickson sharad jai madaan track record" },
    { t: "Real cycle or noise?", h: "noise.html", d: "Interactive: why chart cycles fool the eye, and the strict bar", k: "explainer noise random walk spectrum strict bar quiz" },
    { t: "Nifty 50: 36 years", h: "nifty.html", d: "NSE data vs Hurst, Gann and the planets", k: "nifty deep dive hurst gann planets" },
    { t: "Period Patterns", h: "period-patterns/", d: "Does one week, month, quarter or year predict the next?", k: "dashboard week month quarter year stocks momentum", dive: 1 },
    { t: "Nifty Horizons", h: "nifty-horizons/", d: "Holding-period odds and how one period relates to the next", k: "dashboard holding period odds", dive: 1 },
    { t: "Seasons and Turns", h: "seasons-turns/", d: "Best and worst months, weeks and years; turning points", k: "dashboard seasonality months turning points", dive: 1 },
    { t: "Nifty Long Run", h: "nifty-long-run/", d: "29 signals vs the next 3–5 years; only valuation survives", k: "dashboard valuation pb dividend yield 3 5 years", dive: 1 },
    { t: "Nifty Calendar (earlier version)", h: "nifty-calendar/", d: "Weekly to yearly Nifty patterns; superseded by Period Patterns", k: "dashboard calendar weekday month", dive: 1 },
    { t: "Stock Calendar (earlier version)", h: "stock-calendar/", d: "Calendar patterns in five NSE stocks; superseded by Period Patterns", k: "dashboard stocks calendar", dive: 1 },
    { t: "Glossary", h: "glossary.html", d: "Plain-language definitions", k: "terms definitions" },
    { t: "What changed & data dates", h: "changes.html", d: "Verdict history and how fresh each dataset is", k: "changes history freshness stale data dates" },
  ];
  window.TC_PAGES = PAGES;

  const loaded = {};
  function load(src) {
    if (!loaded[src]) loaded[src] = new Promise(res => {
      const s = document.createElement("script");
      s.src = src; s.onload = res; s.onerror = res;
      document.head.appendChild(s);
    });
    return loaded[src];
  }
  const e = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const VLAB = { supported: "Holds up", mixed: "Partly holds", "not supported": "Doesn't hold", descriptive: "Untestable" };

  function index(base) {
    const H = window.HUB || { areas: [], claims: [], now: [] };
    const out = [];
    for (const p of PAGES) out.push({ kind: p.dive ? "Dashboard" : "Page", title: p.t, sub: p.d, href: base + p.h, text: `${p.t} ${p.d} ${p.k}` });
    for (const a of H.areas) out.push({ kind: "Area", title: `${a.num}. ${a.title}`, sub: a.question, href: base + a.href, text: `${a.title} ${a.question} ${a.takeaway || ""}` });
    for (const c of H.claims) out.push({ kind: VLAB[c.verdict] || c.verdict, verdict: c.verdict, title: c.claim, sub: c.area_title + (c.market && c.market !== "Global" ? ` · ${c.market}` : ""),
      href: base + c.href, text: `${c.claim} ${c.takeaway || ""} ${c.evidence || ""} ${c.area_title} ${c.market || ""}` });
    for (const n of H.now || []) out.push({ kind: "Reading", title: `${n.label}: ${n.value}`, sub: n.area_title, href: base + n.href, text: `${n.label} ${n.note || ""}` });
    for (const g of window.GLOSSARY || []) out.push({ kind: "Term", title: g.term, sub: g.def, href: base + "glossary.html#" + g.term.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, ""),
      text: `${g.term} ${(g.aliases || []).join(" ")} ${g.def}` });
    for (const it of out) { it.lt = it.title.toLowerCase(); it.lx = it.text.toLowerCase(); }
    return out;
  }

  // Every word must appear; title hits rank above body hits, pages and areas above claims on ties.
  const ORDER = { Page: 0, Dashboard: 0, Area: 1, Reading: 2, Term: 3 };
  window.tcRank = function (items, q) {
    const words = q.toLowerCase().split(/\s+/).filter(Boolean);
    if (!words.length) return [];
    const hits = [];
    for (const it of items) {
      if (!words.every(w => it.lx.includes(w) || it.lt.includes(w))) continue;
      let s = 0;
      for (const w of words) s += it.lt.startsWith(w) ? 6 : it.lt.includes(w) ? 4 : 1;
      hits.push([s - (ORDER[it.kind] ?? 2) * 0.1, it]);
    }
    return hits.sort((a, b) => b[0] - a[0]).map(h => h[1]);
  };

  let uid = 0;
  window.tcSearch = function (input, base = "") {
    const id = `tc-results-${++uid}`;
    const box = document.createElement("div");
    box.className = "tc-results"; box.id = id; box.setAttribute("role", "listbox"); box.hidden = true;
    input.after(box);
    input.setAttribute("role", "combobox"); input.setAttribute("aria-controls", id); input.setAttribute("aria-expanded", "false");
    input.setAttribute("aria-autocomplete", "list"); input.autocomplete = "off";
    let items = null, cur = -1, shown = [];
    const ready = () => items ? Promise.resolve() : Promise.all([
      window.HUB ? null : load(base + "data/hub.js"), window.GLOSSARY ? null : load(base + "assets/glossary.js"),
    ]).then(() => { items = index(base); });
    const close = () => { box.hidden = true; input.setAttribute("aria-expanded", "false"); cur = -1; };
    const mark = () => box.querySelectorAll("[role=option]").forEach((o, i) => {
      o.setAttribute("aria-selected", i === cur);
      if (i === cur) { input.setAttribute("aria-activedescendant", o.id); o.scrollIntoView({ block: "nearest" }); }
    });
    function show() {
      const q = input.value.trim();
      if (!q) return close();
      shown = tcRank(items, q).slice(0, 8);
      const all = `${base}claims.html?q=${encodeURIComponent(q)}`;
      box.innerHTML = (shown.length ? shown.map((it, i) => `<a role="option" id="${id}-${i}" href="${e(it.href)}" class="tc-hit${it.verdict ? " v-" + it.verdict.replace(/ /g, "-") : ""}">
          <span class="k">${e(it.kind)}</span><b>${e(it.title)}</b><span class="s">${e(it.sub)}</span></a>`).join("")
        : `<p class="tc-none">Nothing matches “${e(q)}”.</p>`) +
        `<a class="tc-all" href="${all}">Search claim text for “${e(q)}” →</a>`;
      box.hidden = false; input.setAttribute("aria-expanded", "true"); cur = -1;
    }
    input.addEventListener("focus", () => ready());
    input.addEventListener("input", () => ready().then(show));
    input.addEventListener("keydown", ev => {
      if (ev.key === "Escape") { close(); return; }
      if (box.hidden) return;
      if (ev.key === "ArrowDown" || ev.key === "ArrowUp") {
        ev.preventDefault();
        cur = Math.max(-1, Math.min(shown.length - 1, cur + (ev.key === "ArrowDown" ? 1 : -1))); mark();
      } else if (ev.key === "Enter") {
        ev.preventDefault();
        location.href = cur >= 0 ? shown[cur].href : `${base}claims.html?q=${encodeURIComponent(input.value.trim())}`;
      }
    });
    document.addEventListener("click", ev => { if (ev.target !== input && !box.contains(ev.target)) close(); });
  };
})();
