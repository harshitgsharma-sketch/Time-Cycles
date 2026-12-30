// B6 calculator: buy-and-hold an index fund vs a timing strategy, after trading costs and Indian tax.
// A year-by-year model; tcSimulate is pure so tests/test_guide_calc.py can run it under node.
(function (root) {
  // All rates as fractions. Returns final wealth and what went where for both investors.
  function simulate(o) {
    const k = 1 + (o.cess || 0);
    const stcg = o.stcg * k, ltcg = o.ltcg * k, slab = o.slab * k;
    // --- holder: price growth unrealised, dividends taxed yearly, LTCG on sale at the end.
    let W = o.amount, basis = o.amount, holdTax = 0;
    for (let y = 0; y < o.years; y++) {
      const div = W * o.d;
      W *= 1 + o.p;
      const t = div * slab;
      W += div - t; basis += div - t; holdTax += t;             // dividends reinvested at today's price
      if (o.harvest && y < o.years - 1) basis += Math.min(Math.max(W - basis, 0), o.exempt); // sell and rebuy: gain up to the exemption is tax-free
    }
    const gain = Math.max(W - basis, 0), ltcgTax = Math.max(gain - o.exempt, 0) * ltcg;
    const hold = { final: W - ltcgTax, tax: holdTax + ltcgTax, costs: 0, pre: o.amount * Math.pow(1 + o.p + o.d, o.years) };
    // --- strategy: income (cash interest while out, dividends while in) at slab; market gains as STCG yearly.
    let S = o.amount, carry = 0, stTax = 0, costs = 0, pre = o.amount;
    const income = (1 - o.f) * o.c + o.f * o.d;
    const market = o.rs - income;                               // the rest of the pre-cost return is price gains
    for (let y = 0; y < o.years; y++) {
      const cost = S * o.n * (o.cb + o.cs);
      const inc = S * income, mk = S * market - cost;
      const t1 = inc * slab;
      let net = mk + carry, t2 = 0;
      if (net > 0) { t2 = net * stcg; carry = 0; } else carry = net;
      S += inc + mk - t1 - t2;
      stTax += t1 + t2; costs += cost; pre *= 1 + o.rs;
    }
    return { hold, strat: { final: S, tax: stTax, costs, pre } };
  }
  // The pre-cost, pre-tax return the strategy needs just to finish level with holding.
  function breakEven(o) {
    let lo = -0.5, hi = 1.5;
    for (let i = 0; i < 80; i++) {
      const mid = (lo + hi) / 2, r = simulate({ ...o, rs: mid });
      if (r.strat.final < r.hold.final) lo = mid; else hi = mid;
    }
    return (lo + hi) / 2;
  }
  root.tcSimulate = simulate;
  root.tcBreakEven = breakEven;
  if (typeof module !== "undefined") module.exports = { simulate, breakEven };

  if (typeof document === "undefined") return;
  const FIELDS = ["amt", "yrs", "p", "d", "c", "rs", "f_in", "n", "cb", "cs", "stcg", "ltcg", "ex", "slab", "cess"];
  root.guideCalc = function (form, out, presetsEl, G) {
    const $ = id => form.querySelector("#" + id);
    const num = id => parseFloat($(id).value) || 0;
    const rupees = v => "₹" + Math.round(v).toLocaleString("en-IN");
    const pct = v => (v * 100).toFixed(1) + "%";
    const D = 0.013;
    const presets = [];
    if (G && G.strategies) {
      const S = G.strategies, hold = S.hold;
      const mk = (key, label) => S[key] && presets.push({ label, v: {
        p: +((hold.cagr - D) * 100).toFixed(1), rs: +((S[key].cagr + S[key].cost_per_year) * 100).toFixed(1),
        f_in: Math.round(S[key].time_in_market * 100), n: Math.round(S[key].turnover_per_year / 2) } });
      mk("window", "Expiry window, as tested");
      mk("tom", "Turn of the month, as tested");
      mk("valuation", "Valuation gate, as tested");
      presets.push({ label: "Strategy = index, 12 trades a year", v: { p: +((hold.cagr - D) * 100).toFixed(1), rs: +(hold.cagr * 100).toFixed(1), f_in: 100, n: 12 } });
    }
    presetsEl.innerHTML = presets.map((p, i) => `<button type="button" data-i="${i}" aria-pressed="${i === 0}">${p.label}</button>`).join("");
    presetsEl.querySelectorAll("button").forEach(b => b.onclick = () => {
      const p = presets[+b.dataset.i];
      for (const [k, v] of Object.entries(p.v)) $(k).value = v;
      presetsEl.querySelectorAll("button").forEach(x => x.setAttribute("aria-pressed", x === b));
      draw();
    });
    function opts() {
      return { amount: num("amt"), years: Math.max(1, Math.round(num("yrs"))), p: num("p") / 100, d: num("d") / 100, c: num("c") / 100,
        rs: num("rs") / 100, f: Math.min(1, Math.max(0, num("f_in") / 100)), n: Math.max(0, num("n")), cb: num("cb") / 100, cs: num("cs") / 100,
        stcg: num("stcg") / 100, ltcg: num("ltcg") / 100, exempt: num("ex"), slab: num("slab") / 100, cess: num("cess") / 100, harvest: $("harvest").checked };
    }
    function draw() {
      const o = opts(), r = simulate(o), be = breakEven(o);
      const cagr = w => Math.pow(Math.max(w, 1e-9) / o.amount, 1 / o.years) - 1;
      const win = r.strat.final > r.hold.final;
      out.innerHTML = `<p style="margin:0 0 4px">After ${o.years} years, after costs and tax</p>
        <p class="big" style="margin:0">${win ? "Timing" : "Holding"} ends ${rupees(Math.abs(r.strat.final - r.hold.final))} ahead</p>
        <table style="margin-top:12px"><thead><tr><th></th><th>Hold the index</th><th>Timing strategy</th></tr></thead><tbody>
          <tr><td>Before costs and tax</td><td>${rupees(r.hold.pre)}</td><td>${rupees(r.strat.pre)}</td></tr>
          <tr><td>Trading costs paid</td><td>${rupees(r.hold.costs)}</td><td>${rupees(r.strat.costs)}</td></tr>
          <tr><td>Tax paid</td><td>${rupees(r.hold.tax)}</td><td>${rupees(r.strat.tax)}</td></tr>
          <tr><td><b>You keep</b></td><td><b>${rupees(r.hold.final)}</b></td><td><b>${rupees(r.strat.final)}</b></td></tr>
          <tr><td>Return a year, after tax</td><td>${pct(cagr(r.hold.final))}</td><td>${pct(cagr(r.strat.final))}</td></tr>
        </tbody></table>
        <p style="margin:12px 0 0">To finish level with holding, this strategy needs <b>${pct(be)} a year</b> before costs and tax, against the index's ${pct(o.p + o.d)}.</p>`;
    }
    FIELDS.forEach(id => $(id).addEventListener("input", draw));
    $("harvest").addEventListener("change", draw);
    if (presets.length) presetsEl.querySelector("button").click(); else draw();
  };
})(typeof window !== "undefined" ? window : globalThis);
