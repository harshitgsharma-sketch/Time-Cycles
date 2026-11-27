// Shared renderer: turns an AREA spec (written by cycles/page.py) into cards and Plotly charts.
(function () {
  const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();

  function hexToRgba(hex, a) {
    const h = hex.replace("#", "");
    const n = parseInt(h.length === 3 ? h.split("").map(c => c + c).join("") : h, 16);
    return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
  }
  // Replace "--token" / "--token@0.2" strings with real colors, recursively.
  function resolve(o) {
    if (typeof o === "string" && o.startsWith("--")) {
      const [tok, a] = o.split("@");
      const c = css(tok);
      return a ? hexToRgba(c, parseFloat(a)) : c;
    }
    if (Array.isArray(o)) return o.map(resolve);
    if (o && typeof o === "object") { const r = {}; for (const k in o) r[k] = resolve(o[k]); return r; }
    return o;
  }

  function baseLayout() {
    const grid = css("--line");
    return {
      paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)",
      font: { family: "-apple-system, BlinkMacSystemFont, Segoe UI, Inter, sans-serif", size: 12, color: css("--muted") },
      margin: { l: 52, r: 16, t: 8, b: 40 }, showlegend: true, barmode: "group",
      legend: { orientation: "h", y: 1.1, x: 0, font: { color: css("--ink") } },
      xaxis: { gridcolor: grid, zeroline: false, linecolor: grid, automargin: true },
      yaxis: { gridcolor: grid, zeroline: false, linecolor: grid, automargin: true },
      yaxis2: { overlaying: "y", side: "right", showgrid: false, zeroline: false, automargin: true },
      hoverlabel: { bgcolor: css("--card"), bordercolor: grid, font: { color: css("--ink") } },
    };
  }
  function merge(a, b) {
    const out = Object.assign({}, a);
    for (const k in b) out[k] = (b[k] && typeof b[k] === "object" && !Array.isArray(b[k]) && a[k]) ? merge(a[k], b[k]) : b[k];
    return out;
  }
  const esc = s => String(s).replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
  function cell(v) {
    if (v && typeof v === "object" && "pill" in v) return `<span class="pill ${v.tone || "none"}">${esc(v.pill)}</span>`;
    if (typeof v === "number") return Math.abs(v) >= 100 ? v.toLocaleString("en-GB", { maximumFractionDigits: 0 }) : (Math.round(v * 100) / 100).toString();
    return v == null ? "–" : esc(v);
  }

  window.renderPanels = function (panels, grid) {
    grid.innerHTML = "";
    panels.forEach((p, i) => {
      const card = document.createElement("section");
      card.className = "card" + (p.wide ? " wide" : "");
      card.innerHTML = `<h2><span class="num">${i + 1}</span>${esc(p.title)}</h2>` + (p.help ? `<p class="help">${esc(p.help)}</p>` : "");
      grid.appendChild(card);
      if (p.kind === "chart") {
        const div = document.createElement("div");
        div.className = "chart"; div.style.height = (p.height || 320) + "px";
        card.appendChild(div);
        Plotly.newPlot(div, resolve(p.traces), merge(baseLayout(), resolve(p.layout || {})), { displayModeBar: false, responsive: true });
      } else if (p.kind === "table") {
        const head = p.columns.map(c => `<th>${esc(c)}</th>`).join("");
        const body = p.rows.map(r => `<tr>${r.map(v => `<td>${cell(v)}</td>`).join("")}</tr>`).join("");
        card.insertAdjacentHTML("beforeend", `<div class="tbl"><table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>`);
      } else if (p.kind === "tiles") {
        card.insertAdjacentHTML("beforeend", `<div class="tiles">${p.items.map(t =>
          `<div class="tile"><b class="${t.tone || ""}">${esc(t.value)}</b><span>${esc(t.label)}</span></div>`).join("")}</div>`);
      } else if (p.kind === "note") {
        card.insertAdjacentHTML("beforeend", `<div class="html">${p.html}</div>`);
      }
    });
  };

  window.STATUS_LABEL = {
    "supported": "Supported", "mixed": "Mixed evidence", "not supported": "Not supported",
    "descriptive": "Descriptive only", "method": "Method", "error": "Data error",
  };
  window.statusClass = s => (s || "none").replace(" ", "-");
})();
