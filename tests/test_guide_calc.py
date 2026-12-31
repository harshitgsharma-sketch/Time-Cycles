"""B6: the Indian-investor calculator (dashboard/assets/guide-calc.js), run in node (CI) or macOS JavaScript for
Automation (local). Skips if neither is installed."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

CALC = Path(__file__).resolve().parents[1] / "dashboard" / "assets" / "guide-calc.js"
SURV = Path(__file__).resolve().parents[1] / "research" / "out" / "survivor_stack.json"

CHECKS = r"""
const base = {amount: 1e6, years: 20, p: 0.10, d: 0.013, c: 0.065, stcg: 0.20, ltcg: 0.125, exempt: 125000, slab: 0.30, cess: 0.04,
              harvest: false, cb: 0.00035, cs: 0.00021, rs: 0.12, f: 0.25, n: 12};
const A = (o) => Object.assign({}, base, o);
const out = {};
// 1. no tax, no costs, always invested at the index return: the two investors finish level
const free = A({stcg: 0, ltcg: 0, slab: 0, cess: 0, cb: 0, cs: 0, f: 1, n: 0, rs: 0.113});
const r1 = tcSimulate(free); out.level = [r1.hold.final, r1.strat.final];
// 2. harvesting the exemption never hurts the holder
out.harvest = [tcSimulate(A({harvest: false})).hold.final, tcSimulate(A({harvest: true})).hold.final];
// 3. with tax and costs, a strategy must beat the index's own return to break even
out.be = [tcBreakEven(A({f: 1})), base.p + base.d];
// 4. more trading costs more
out.costs = [tcSimulate(A({n: 4})).strat.costs, tcSimulate(A({n: 24})).strat.costs];
// 5. the tested strategies, close to the pre-registered study's day-by-day after-tax result
const S = INPUT;
const hold = S.strategies.hold, d = 0.013, yrs = 19;
out.study = {};
for (const k of ["window", "tom"]) {
  const s = S.strategies[k];
  const r = tcSimulate({amount: 1, years: yrs, p: hold.cagr - d, d, c: 0.065, stcg: 0.20, ltcg: 0.125, exempt: 0, slab: 0.30, cess: 0,
    harvest: false, cb: 0.00035, cs: 0.00021, rs: s.cagr + s.cost_per_year, f: s.time_in_market, n: s.turnover_per_year / 2});
  out.study[k] = [r.strat.final, S.H4_4_tax[k].after_tax_strategy_x, r.hold.final, S.H4_4_tax[k].after_tax_hold_x];
}
JSON.stringify(out);
"""


def _run(js: str) -> dict:
    src = CALC.read_text()
    survivor = json.dumps(json.loads(SURV.read_text())["nifty"])
    body = src + "\n" + js.replace("INPUT", survivor)
    if shutil.which("node"):
        res = subprocess.run(["node", "-e", body.replace("JSON.stringify(out);", "console.log(JSON.stringify(out));")],
                             capture_output=True, text=True, timeout=60)
    elif shutil.which("osascript"):
        res = subprocess.run(["osascript", "-l", "JavaScript", "-e", body], capture_output=True, text=True, timeout=60)
    else:
        pytest.skip("no JavaScript runtime")
    assert res.returncode == 0, res.stderr
    return json.loads(res.stdout.strip().splitlines()[-1])


def test_calculator_rules():
    o = _run(CHECKS)
    assert o["level"][0] == pytest.approx(o["level"][1], rel=1e-9)
    assert o["harvest"][1] >= o["harvest"][0]
    assert o["be"][0] > o["be"][1]
    assert o["costs"][1] > o["costs"][0]
    for k, (mine, study, hold_mine, hold_study) in o["study"].items():
        assert mine == pytest.approx(study, rel=0.08), k     # the simple yearly model stays near the daily study
        assert hold_mine == pytest.approx(hold_study, rel=0.08), k
