// Shared top bar for the separate dashboards (period-patterns/, nifty-horizons/, ...), published one folder below the
// main site. Adds a way home, the other dashboards and site search. Self-contained: these pages don't load site.css.
// Each dashboard includes it with <script src="../assets/frontdoor.js" defer></script>; if it can't load (a folder
// opened on its own), the page works exactly as before.
(function () {
  const BASE = "../";
  const here = location.pathname.split("/").filter(Boolean).slice(-2, -1)[0] || "";
  const css = `
  .tc-bar { position: sticky; top: 0; z-index: 50; display: flex; flex-wrap: wrap; align-items: center; gap: 6px 18px; padding: 8px 18px;
    background: #16233a; color: #e8edf5; font: 14px/1.4 -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Roboto, sans-serif; }
  .tc-bar a { color: #e8edf5; text-decoration: none; opacity: .85; }
  .tc-bar a:hover { opacity: 1; text-decoration: underline; text-underline-offset: 3px; }
  .tc-bar .home { font-weight: 700; opacity: 1; display: inline-flex; gap: 8px; align-items: center; }
  .tc-bar details { position: relative; }
  .tc-bar summary { cursor: pointer; opacity: .85; list-style: none; }
  .tc-bar summary::-webkit-details-marker { display: none; }
  .tc-bar summary::after { content: " ▾"; font-size: 11px; }
  .tc-bar .menu { position: absolute; top: calc(100% + 8px); left: 0; min-width: 280px; background: #fff; color: #18202b; border-radius: 10px;
    box-shadow: 0 8px 28px rgba(5,10,20,.25); padding: 4px; display: grid; }
  .tc-bar .menu a { color: #18202b; opacity: 1; padding: 7px 10px; border-radius: 7px; }
  .tc-bar .menu a:hover { background: #eef1f4; text-decoration: none; }
  .tc-bar .menu a[aria-current] { font-weight: 650; }
  .tc-bar .menu span { display: block; font-size: 12.5px; color: #5d6673; }
  .tc-bar .tc-search { position: relative; margin-left: auto; }
  .tc-bar input { font: inherit; padding: 5px 10px; border-radius: 7px; border: 1px solid #1f2f4b; background: #1f2f4b; color: #e8edf5; width: 240px; max-width: 60vw; }
  .tc-bar input::placeholder { color: #9aa8bf; }
  .tc-bar .tc-results { position: absolute; right: 0; top: calc(100% + 6px); width: min(420px, 90vw); max-height: 70vh; overflow-y: auto; background: #fff; color: #18202b;
    border-radius: 10px; box-shadow: 0 8px 28px rgba(5,10,20,.25); padding: 4px; }
  .tc-bar .tc-results a { display: grid; gap: 1px; padding: 8px 10px; border-radius: 7px; color: #18202b; opacity: 1; }
  .tc-bar .tc-results a:hover, .tc-bar .tc-results a[aria-selected="true"] { background: #eef1f4; text-decoration: none; }
  .tc-bar .tc-results .k { font-size: 11.5px; font-weight: 600; color: #5d6673; text-transform: uppercase; letter-spacing: .04em; }
  .tc-bar .tc-results .s { font-size: 13px; color: #5d6673; }
  .tc-bar .tc-results .tc-none { margin: 8px 10px; color: #5d6673; }
  .tc-bar .tc-results .tc-all { border-top: 1px solid #dde2e8; color: #2550b8; font-weight: 500; }
  .tc-bar .sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
  @media print { .tc-bar { display: none; } }`;

  function build() {
    const st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);
    const dives = (window.TC_PAGES || []).filter(p => p.dive);
    const bar = document.createElement("nav");
    bar.className = "tc-bar"; bar.setAttribute("aria-label", "Time Cycles site");
    bar.innerHTML = `<a class="home" href="${BASE}index.html"><svg width="18" height="18" viewBox="0 0 22 22" aria-hidden="true"><path d="M1 11c2.5-6 5-6 7.5 0s5 6 7.5 0 3.5-4 5-2" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>Time Cycles</a>
      <a href="${BASE}now.html">Where we are now</a>
      <a href="${BASE}guide.html">For Indian investors</a>
      <a href="${BASE}claims.html">All claims</a>
      <details><summary>Dashboards</summary><div class="menu">${dives.map(p =>
        `<a href="${BASE}${p.h}"${p.h === here + "/" ? ' aria-current="page"' : ""}>${p.t}<span>${p.d}</span></a>`).join("")}</div></details>
      <div class="tc-search"><label class="sr" for="tc-bar-q">Search Time Cycles</label><input id="tc-bar-q" type="search" placeholder="Search Time Cycles…"></div>`;
    document.body.prepend(bar);
    window.tcSearch(bar.querySelector("input"), BASE);
    document.addEventListener("click", ev => { const d = bar.querySelector("details"); if (d.open && !d.contains(ev.target)) d.open = false; });
  }

  const s = document.createElement("script");
  s.src = BASE + "assets/search.js?v=2";
  s.onload = () => (document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", build) : build());
  document.head.appendChild(s);
})();
