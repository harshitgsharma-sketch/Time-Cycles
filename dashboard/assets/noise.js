// C9: "Real cycle or noise?", the site's spectral test in miniature, run in the browser.
// Pure helpers (rng, walk, periodogram, test) are exported for tests/test_noise_explainer.py.
(function (root) {
  function rng(seed) {             // mulberry32 + Box-Muller: repeatable normal draws
    let a = seed >>> 0;
    const u = () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    return () => Math.sqrt(-2 * Math.log(u() || 1e-12)) * Math.cos(2 * Math.PI * u());
  }
  // A price-like series: a random walk (weekly moves of 2.5%), plus an optional planted cycle of `period` weeks whose
  // swing is `amp` weekly moves high.
  function series(seed, n, period = 0, amp = 0) {
    const z = rng(seed), out = [100];
    for (let i = 1; i < n; i++) out.push(out[i - 1] * Math.exp(0.025 * z()));
    if (period && amp) for (let i = 0; i < n; i++) out[i] *= Math.exp(0.025 * amp * Math.sin(2 * Math.PI * i / period));
    return out;
  }
  function detrend(y) {
    const n = y.length, xm = (n - 1) / 2, ym = y.reduce((s, v) => s + v, 0) / n;
    let sxy = 0, sxx = 0; for (let i = 0; i < n; i++) { sxy += (i - xm) * (y[i] - ym); sxx += (i - xm) ** 2; }
    const b = sxy / sxx; return y.map((v, i) => v - ym - b * (i - xm));
  }
  // Periodogram of log prices (detrended) at whole-number frequencies; returns periods (in samples) and power.
  function periodogram(px, minP = 8, maxFrac = 1 / 3) {
    const y = detrend(px.map(Math.log)), n = y.length, per = [], pow = [];
    for (let k = 1; k <= n / 2; k++) {
      const p = n / k; if (p < minP || p > n * maxFrac) continue;
      let re = 0, im = 0; for (let t = 0; t < n; t++) { const a = 2 * Math.PI * k * t / n; re += y[t] * Math.cos(a); im -= y[t] * Math.sin(a); }
      per.push(p); pow.push((re * re + im * im) / n);
    }
    return { per, pow };
  }
  // The test: compare each period's power with random walks of the same size. band = what noise reaches 95% of the
  // time at that period; strict bar = how far above its band the tallest noise peak reaches 95% of the time.
  function test(px, nSur = 200, seed = 7) {
    const n = px.length, obs = periodogram(px), sur = [];
    for (let s = 0; s < nSur; s++) sur.push(periodogram(series(seed * 1000 + s, n)).pow);
    const q = (a, p) => { const b = a.slice().sort((x, y) => x - y); return b[Math.min(b.length - 1, Math.floor(p * b.length))]; };
    const band = obs.per.map((_, j) => q(sur.map(s => s[j]), 0.95));
    const strict = q(sur.map(s => Math.max(...s.map((v, j) => v / band[j]))), 0.95);
    const ratio = obs.pow.map((v, j) => v / band[j]);
    const best = ratio.indexOf(Math.max(...ratio));
    const verdict = ratio[best] > strict ? "holds up" : ratio[best] > 1 ? "partly: beats the band, not the strict bar" : "noise";
    return { ...obs, band, strict, ratio, best: { period: obs.per[best], strength: ratio[best] }, verdict };
  }
  // Swing lows a chart-reader would mark: the lowest point within `w` samples either side.
  function lows(px, w = 6) {
    const out = [];
    for (let i = w; i < px.length - w; i++) {
      let lo = true; for (let j = i - w; j <= i + w; j++) if (px[j] < px[i]) { lo = false; break; }
      if (lo) out.push(i);
    }
    return out;
  }
  const api = { rng, series, periodogram, test, lows };
  root.TCNoise = api;
  if (typeof module !== "undefined") module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
