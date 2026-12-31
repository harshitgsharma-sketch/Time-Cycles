// Cycle Court in the browser: the same test as research/cycle_court.py, with every possible shift instead of 2,000 random ones.
(function () {
  const D = window.COURT, N = D.ret_bp.length, R = D.ret_bp;
  const SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"];
  const NAK = ["Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni", "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha", "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada", "Revati"];
  const named = (a, from = 0) => a.map((l, i) => [i + from, l]);
  const range = (a, b) => Array.from({ length: Math.abs(b - a) + 1 }, (_, i) => { const v = a + (b > a ? i : -i); return [v, String(Math.abs(v))]; });
  // key: [group, label, values or null for yes/no, sentence for the chosen values]
  const F = {
    weekday: ["Calendar", "Day of the week", named(["Mon", "Tue", "Wed", "Thu", "Fri"])],
    month: ["Calendar", "Month", named(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)],
    dom: ["Calendar", "Date in the month", range(1, 31)],
    tdom: ["Calendar", "Trading day of the month, from the start", range(1, 12)],
    tdom_end: ["Calendar", "Trading day of the month, from the end (1 = last)", range(-1, -10)],
    tom: ["Calendar", "Turn of the month (last trading day and first three)", null],
    year: ["Calendar", "Year", range(+D.from.slice(0, 4), +D.to.slice(0, 4))],
    exp_k: ["Events", "Trading days since monthly expiry (0 = expiry day)", range(0, 20)],
    budget: ["Events", "Union Budget day", null],
    pre_budget: ["Events", "The five trading days before the Budget", null],
    rbi: ["Events", "RBI policy day", null],
    fomc_next: ["Events", "Day after a Fed decision", null],
    cpi_next: ["Events", "Day after US inflation data", null],
    diwali_window: ["Events", "Diwali window (two sessions before to five after)", null],
    full_moon: ["Moon", "Full moon day", null],
    new_moon: ["Moon", "New moon day", null],
    eclipse: ["Moon", "Eclipse day", null],
    moon_phase: ["Moon", "Moon phase", named(["Just after new", "Waxing crescent", "After first quarter", "Just before full", "Just after full", "Waning gibbous", "After last quarter", "Just before new"])],
    nakshatra: ["Moon", "Moon's nakshatra", named(NAK)],
  };
  for (const p of ["sun", "mercury", "venus", "mars", "jupiter", "saturn", "rahu"]) F[p + "_sign"] = ["Planets", `${p[0].toUpperCase() + p.slice(1)}'s sign`, named(SIGNS)];
  for (const p of ["mercury", "venus", "mars", "jupiter", "saturn"]) F[p + "_retro"] = ["Planets", `${p[0].toUpperCase() + p.slice(1)} is retrograde`, null];
  const PRESETS = [
    ["Day after expiry", "up", ["exp_k", [1]]], ["Turn of the month", "up", ["tom", [1]]], ["Diwali", "up", ["diwali_window", [1]]],
    ["Mercury retrograde", "down", ["mercury_retro", [1]]], ["Full moon", "down", ["full_moon", [1]]], ["Eclipses", "down", ["eclipse", [1]]],
    ["Sell in May", "down", ["month", [5, 6, 7, 8, 9, 10]]], ["Monday blues", "down", ["weekday", [0]]], ["Santa rally", "up", ["month", [12]]],
    ["Jupiter strong", "up", ["jupiter_sign", [8, 11, 3]]], ["Pre-Budget rally", "up", ["pre_budget", [1]]], ["Moon in Rohini", "up", ["nakshatra", [3]]],
  ];
  const DIRS = [["up", "stronger"], ["down", "weaker"], ["either", "different"]];
  const $ = id => document.getElementById(id);
  let S = { dir: "up", c: [["exp_k", [1]], null] };
  // C7: the claim lives in the URL (?claim=dir.key-v-v.key-v), so any verdict can be shared as a link.
  const encode = s => [s.dir, ...s.c.filter(Boolean).map(([k, v]) => [k, ...v].join("-"))].join(".");
  function decode(t) {
    const [dir, ...cs] = String(t || "").split(".");
    if (!DIRS.some(d => d[0] === dir) || !cs.length || cs.length > 2) return null;
    const c = cs.map(x => { const [k, ...v] = x.split("-"); return F[k] ? [k, v.map(Number).filter(Number.isFinite)] : null; });
    if (c.some(x => !x || !x[1].length)) return null;
    return { dir, c: [c[0], c[1] || null] };
  }
  const fromUrl = decode(new URLSearchParams(location.search).get("claim"));
  if (fromUrl) S = fromUrl;
  // A claim in words, for the verdict card and the page title.
  function sentence(s) {
    const part = ([k, v]) => { const f = F[k]; if (!f[2]) return f[1]; const labs = Object.fromEntries(f[2]); return `${f[1]}: ${v.map(x => labs[x] ?? x).join(", ")}`; };
    const p = PRESETS.find(p => !s.c[1] && p[1] === s.dir && JSON.stringify(p[2]) === JSON.stringify(s.c[0]));
    const what = s.c.filter(Boolean).map(part).join(" + ");
    return { name: p ? p[0] : what, detail: what, dir: s.dir === "up" ? "stronger" : s.dir === "down" ? "weaker" : "different" };
  }

  // ---------------------------------------------------------------- the test
  const mean = a => a.reduce((x, y) => x + y, 0) / a.length;
  function judge(mask, dir) {  // mask: indices of the claim's days, all >= 1 (day 0 has no return)
    const n = mask.length, m = N - 1 - n;
    if (n < 10 || m < 10) return { few: true, n };
    let total = 0; for (let i = 1; i < N; i++) total += R[i];
    const stat = idx => { let s = 0; for (const i of idx) s += R[i]; return s / idx.length - (total - s) / (N - 1 - idx.length); };
    const eff = stat(mask), null_ = [];
    const lo = Math.min(252, N >> 2);
    for (let k = lo; k < N - lo; k++) {
      let s = 0; for (const i of mask) s += R[(i + k) % N];  // R[0] = 0
      null_.push(s / n - (total - s) / m);
    }
    const mu = mean(null_), sd = Math.sqrt(mean(null_.map(x => (x - mu) ** 2)));
    const g = null_.filter(x => x >= eff).length, l = null_.filter(x => x <= eff).length, a = Math.abs(eff - mu);
    const cnt = dir === "up" ? g : dir === "down" ? l : null_.filter(x => Math.abs(x - mu) >= a).length;
    const p = (cnt + 1) / (null_.length + 1);
    const part = (from, to) => {
      let s = 0, k = 0, t = 0, q = 0; const set = new Set(mask);
      for (let i = Math.max(1, from); i < to; i++) set.has(i) ? (s += R[i], k++) : (t += R[i], q++);
      return { eff: k >= 5 && q ? s / k - t / q : null, k };
    };
    const half = N >> 1, h = [part(1, half).eff, part(half, N).eff];
    const want = dir === "up" ? 1 : dir === "down" ? -1 : Math.sign(eff);
    const same = h.every(x => x != null && Math.sign(x) === want), signed = Math.sign(eff) === want;
    const bound = a + 1.96 * sd;
    const v = p < .05 && same && Math.abs(eff) >= 2.5 ? "holds" : p < .05 && signed ? "partly" : bound < 5 ? "out" : "unproven";
    const y0 = +D.from.slice(0, 4), eras = [];
    for (let y = Math.floor(y0 / 5) * 5; y <= +D.to.slice(0, 4); y += 5) {
      const from = D.dates.findIndex(d => d >= `${y}`), to = D.dates.findIndex(d => d >= `${y + 5}`);
      const e = part(from, to < 0 ? N : to); eras.push({ label: `${Math.max(y, y0)}–${String(Math.min(y + 4, +D.to.slice(0, 4))).slice(2)}`, ...e });
    }
    return { n, eff, p, sd, mu, null_, h, bound, v, eras };
  }
  window.courtJudge = (c, dir) => judge(days(c), dir);
  function days(c) {
    const cs = c.filter(x => x && x[1].length).map(([k, v]) => [D.f[k], new Set(v)]), out = [];
    if (!cs.length) return out;
    for (let i = 1; i < N; i++) if (cs.every(([col, set]) => set.has(col[i]))) out.push(i);
    return out;
  }

  // ---------------------------------------------------------------- controls
  const groups = [...new Set(Object.values(F).map(f => f[0]))];
  function controls() {
    $("presets").innerHTML = PRESETS.map((p, i) => `<button type="button" data-i="${i}" aria-pressed="${!S.c[1] && S.dir === p[1] && JSON.stringify(S.c[0]) === JSON.stringify(p[2])}">${p[0]}</button>`).join("");
    $("presets").querySelectorAll("button").forEach(b => b.onclick = () => { const p = PRESETS[b.dataset.i]; S = { dir: p[1], c: [[p[2][0], [...p[2][1]]], null] }; update(); });
    $("dir").innerHTML = DIRS.map(([k, l]) => `<button type="button" data-d="${k}" aria-pressed="${S.dir === k}">${l}</button>`).join("");
    $("dir").querySelectorAll("button").forEach(b => b.onclick = () => { S.dir = b.dataset.d; update(); });
    [0, 1].forEach(i => {
      const el = $("c" + i), cur = S.c[i], f = cur && F[cur[0]];
      const leg = el.querySelector("legend").outerHTML;
      el.innerHTML = leg + `<select class="filter" aria-label="${i ? "Second condition" : "Condition"}">${i ? `<option value="">Nothing else</option>` : ""}${groups.map(g =>
        `<optgroup label="${g}">${Object.entries(F).filter(e => e[1][0] === g).map(([k, x]) => `<option value="${k}" ${cur && cur[0] === k ? "selected" : ""}>${x[1]}</option>`).join("")}</optgroup>`).join("")}</select>` +
        (f && f[2] ? `<div class="vals" role="group" aria-label="${f[1]}">${f[2].map(([v, l]) => `<button type="button" data-v="${v}" aria-pressed="${cur[1].includes(v)}">${l}</button>`).join("")}</div>` : "");
      el.querySelector("select").onchange = e => { const k = e.target.value; S.c[i] = k ? [k, F[k][2] ? [F[k][2][0][0]] : [1]] : null; update(`#c${i} select`); };
      el.querySelectorAll(".vals button").forEach(b => b.onclick = () => {
        const v = +b.dataset.v, a = S.c[i][1];
        S.c[i][1] = a.includes(v) ? a.filter(x => x !== v) : [...a, v].sort((x, y) => x - y);
        update(`#c${i} [data-v="${v}"]`);
      });
    });
  }

  // ---------------------------------------------------------------- verdict
  const V = { holds: ["v-supported", "Holds up"], partly: ["v-mixed", "Partly"], out: ["v-not-supported", "Ruled out"], unproven: ["v-none", "Not proven"] };
  const pct = bp => `${bp < 0 ? "−" : "+"}${Math.abs(bp / 100).toFixed(2)}%`;
  const KEY = "tc-court-tries";
  let tries = []; try { tries = JSON.parse(sessionStorage.getItem(KEY)) || []; } catch (e) {}
  function verdict() {
    const r = judge(days(S.c), S.dir), out = $("verdict");
    $("charts").hidden = !!r.few;
    if (r.few) {
      out.innerHTML = `<div class="verdict-block v-none"><span class="vpill v-none">Can't be tried</span><p class="take">${r.n ? `Only ${r.n} days match.` : "No days match."}</p><div class="ev">The court needs at least 10. Pick more values or drop the second condition.</div></div>`;
      return;
    }
    history.replaceState(null, "", `${location.pathname}?claim=${encode(S)}`);
    const id = JSON.stringify([S.dir, S.c.filter(Boolean)]);
    if (!tries.includes(id)) { tries.push(id); try { sessionStorage.setItem(KEY, JSON.stringify(tries)); } catch (e) {} }
    const k = tries.length, [cls, label] = V[r.v], want = S.dir === "up" ? 1 : S.dir === "down" ? -1 : Math.sign(r.eff);
    const take = r.v === "holds" ? `These days really have been ${r.eff > 0 ? "stronger" : "weaker"}: ${pct(r.eff)} a day compared with other days.`
      : r.v === "partly" ? `There's something here, but it isn't steady: ${pct(r.eff)} a day compared with other days.`
      : Math.sign(r.eff) !== want ? `The claim points the wrong way: these days did ${pct(r.eff)} a day compared with others.`
      : r.v === "out" ? `Nothing worth trading: ${pct(r.eff)} a day, and it can't be much more than ${pct(r.bound).slice(1)}.`
      : `The gap of ${pct(r.eff)} a day is the size luck makes.`;
    const strict = r.p < .05 && k > 1 && r.p > .05 / k;
    const luck = r.p < .001 ? "Luck beats it less than once in 1,000 tries" : `Luck does this well ${r.p < .01 ? (100 * r.p).toFixed(1) : Math.round(100 * r.p)}% of the time`;
    out.innerHTML = `<div class="verdict-block ${cls}"><span class="vpill ${cls}">${label}</span><p class="take">${take}</p>
      <div class="ev">${r.n.toLocaleString("en-GB")} days since ${D.from.slice(0, 4)}. ${luck} (p = ${r.p.toFixed(r.p < .01 ? 4 : 2)}). First half of the history ${r.h[0] == null ? "too few days" : pct(r.h[0])}, second half ${r.h[1] == null ? "too few days" : pct(r.h[1])}.
      ${r.v === "unproven" ? `An effect of up to ${pct(r.bound).slice(1)} a day could still be hiding.` : ""}</div>
      <p class="tries">${k === 1 ? "This is the first claim you've tried. Each extra try gives luck another chance." :
        `You've tried <b>${k} claims</b> this visit. With that many, expect about ${(k * .05).toFixed(k < 20 ? 1 : 0)} to pass by luck, so a fair pass mark is now p below ${(.05 / k).toFixed(4)}.${strict ? " <b>This one doesn't clear it.</b>" : ""}`}</p>
      <div class="share"><button type="button" id="card-btn">Download verdict card (PNG)</button><button type="button" id="link-btn">Copy link to this claim</button><span id="share-msg" class="sub" aria-live="polite"></span></div></div>`;
    $("card-btn").onclick = () => verdictCard(r, label, cls, take);
    $("link-btn").onclick = () => { try { navigator.clipboard.writeText(location.href); $("share-msg").textContent = "Link copied"; } catch (e) { $("share-msg").textContent = location.href; } };
    draw(r);
  }
  function draw(r) {
    const s = [...r.null_].sort((a, b) => a - b), lo = s[Math.floor(s.length * .002)], hi = s[Math.floor(s.length * .998)];
    const pad = Math.max(hi - lo, 1) * .08, range_ = [Math.min(lo, r.eff) - pad, Math.max(hi, r.eff) + pad].map(x => x / 100);
    const base = baseLayout(), opt = { displayModeBar: false, responsive: true };
    Plotly.react("h1", resolveColors([{ type: "histogram", x: r.null_.map(x => x / 100), nbinsx: 60, marker: { color: "--muted@0.45" }, hovertemplate: "%{x}%: %{y} shifts<extra></extra>" }]),
      mergeLayout(base, resolveColors({ showlegend: false, margin: { t: 24 }, xaxis: { title: { text: "Extra return per day, %" }, range: range_ }, yaxis: { showticklabels: false, title: { text: "How often" } },
        shapes: [{ type: "line", x0: r.eff / 100, x1: r.eff / 100, yref: "paper", y0: 0, y1: 1, line: { color: "--accent", width: 2.5 } }],
        annotations: [{ x: r.eff / 100, y: 1, yref: "paper", yanchor: "bottom", xanchor: r.eff / 100 > (range_[0] + range_[1]) / 2 ? "right" : "left", showarrow: false, text: `this claim ${pct(r.eff)}`, font: { color: "--accent", size: 12 } }] })), opt);
    Plotly.react("h2", resolveColors([{ type: "bar", x: r.eras.map(e => e.label), y: r.eras.map(e => e.eff == null ? null : e.eff / 100), customdata: r.eras.map(e => e.k), marker: { color: "--accent" }, hovertemplate: "%{x}: %{y:.2f}%, %{customdata} days<extra></extra>" }]),
      mergeLayout(base, resolveColors({ showlegend: false, xaxis: { type: "category" }, yaxis: { title: { text: "Extra return per day, %" }, zeroline: true, zerolinecolor: "--muted" } })), opt);
  }
  // C7: a 1200×630 PNG of the verdict, drawn on a canvas in the browser. Nothing is uploaded.
  function verdictCard(r, label, cls, take) {
    const W = 1200, H = 630, cv = document.createElement("canvas"); cv.width = W; cv.height = H;
    const g = cv.getContext("2d"), css = getComputedStyle(document.documentElement);
    const col = { "v-supported": "#23774a", "v-mixed": "#9a6c06", "v-not-supported": "#b0352b", "v-none": "#5d6673" }[cls] || "#5d6673";
    const font = (w, s) => `${w} ${s}px -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Roboto, sans-serif`;
    const wrap = (text, x, y, maxW, lh, maxLines) => {
      const words = text.split(/\s+/); let line = "", n = 0;
      for (let i = 0; i < words.length; i++) {
        const t = line ? line + " " + words[i] : words[i];
        if (g.measureText(t).width > maxW && line) {
          if (++n === maxLines) { g.fillText(line.replace(/\s*\S*$/, "") + " …", x, y); return y + lh; }
          g.fillText(line, x, y); y += lh; line = words[i];
        } else line = t;
      }
      if (line) { g.fillText(line, x, y); y += lh; }
      return y;
    };
    g.fillStyle = "#f6f7f9"; g.fillRect(0, 0, W, H);
    g.fillStyle = "#16233a"; g.fillRect(0, 0, W, 76);
    g.fillStyle = "#e8edf5"; g.font = font(700, 30); g.fillText("Time Cycles · Cycle Court", 56, 49);
    const s = sentence(S);
    g.fillStyle = "#5d6673"; g.font = font(500, 26); g.fillText(`Claim: the Sensex is ${s.dir} on`, 56, 140);
    g.fillStyle = "#18202b"; g.font = font(700, 46); let y = wrap(s.name, 56, 196, W - 112, 54, 2);
    if (s.detail !== s.name) { g.fillStyle = "#5d6673"; g.font = font(400, 24); y = wrap(s.detail, 56, y, W - 112, 30, 1); }
    y += 18;
    g.font = font(700, 30); const pw = g.measureText(label).width + 48;
    g.fillStyle = col; g.beginPath(); g.roundRect ? g.roundRect(56, y, pw, 54, 27) : g.rect(56, y, pw, 54); g.fill();
    g.fillStyle = "#fff"; g.fillText(label, 80, y + 37);
    g.fillStyle = "#18202b"; g.font = font(500, 30); wrap(take.replace(/<[^>]+>/g, ""), 56 + pw + 28, y + 37, W - 112 - pw - 28, 38, 2);
    y += 110;
    g.fillStyle = "#5d6673"; g.font = font(400, 24);
    const half = x => x == null ? "too few days" : pct(x);
    g.fillText(`${r.n.toLocaleString("en-GB")} days, ${D.from.slice(0, 4)}–${D.to.slice(0, 4)} · luck p = ${r.p.toFixed(r.p < .01 ? 4 : 2)} · halves ${half(r.h[0])} / ${half(r.h[1])}`, 56, Math.min(y, H - 90));
    g.fillStyle = "#2550b8"; g.font = font(600, 22);
    g.fillText("Try your own claim: harshitgsharma-sketch.github.io/Time-Cycles/court.html", 56, H - 40);
    g.fillStyle = "#5d6673"; g.font = font(400, 18); g.textAlign = "right"; g.fillText("Research tool, not trading advice", W - 56, H - 40); g.textAlign = "left";
    cv.toBlob(b => {
      const a = document.createElement("a"); a.href = URL.createObjectURL(b);
      a.download = `cycle-court-${encode(S).replace(/[^a-z0-9.-]/gi, "_").slice(0, 60)}.png`;
      document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    }, "image/png");
  }
  window.courtCard = () => document.getElementById("card-btn") && document.getElementById("card-btn").click();

  function update(focus) { controls(); if (typeof focus === "string") { const f = document.querySelector(focus); if (f) f.focus(); } verdict(); }

  shell("court");
  update();
  $("foot").innerHTML = `Sensex daily closes, ${fmtMonth(D.from)} to ${fmtMonth(D.to)}. Everything runs in your browser. Research tool, not trading advice.`;
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => location.reload());
})();
