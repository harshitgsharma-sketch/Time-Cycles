"""C9: the in-browser spectral test on noise.html behaves like the site's test: noise rarely passes the strict bar,
noise often beats the plain band somewhere, and a planted cycle of a fair size is found at its length."""
from pathlib import Path

from jsrun import run_js

SRC = Path(__file__).resolve().parents[1] / "dashboard" / "assets" / "noise.js"

BODY = r"""
const N = TCNoise, out = {holds: 0, band: 0, found: 0, n: 20};
for (let s = 0; s < out.n; s++) {
  const r0 = N.test(N.series(100 + s, 260), 200, 11);
  if (r0.verdict === "holds up") out.holds++;
  if (r0.best.strength > 1) out.band++;
  const r3 = N.test(N.series(100 + s, 260, 26, 3), 200, 11);
  if (r3.verdict === "holds up" && Math.abs(r3.best.period - 26) < 4) out.found++;
}
const a = N.series(5, 50), b = N.series(5, 50);
out.repeatable = a.every((v, i) => v === b[i]);
out.lows = N.lows([5, 4, 3, 2, 1, 2, 3, 4, 5, 4, 3, 2, 1, 2, 3, 4], 3);
JSON.stringify(out);
"""


def test_noise_explainer_test_is_calibrated():
    o = run_js(SRC, BODY)
    assert o["repeatable"]
    assert o["lows"] == [4, 12]
    assert o["holds"] <= 3            # about 5% of pure-noise series pass the strict bar (fixed seeds: 2 of 20 here or fewer)
    assert o["band"] >= 8             # but noise beats the per-length band somewhere much more often
    assert o["found"] >= 18           # a planted 26-week cycle of 3 weekly moves is found at its length
