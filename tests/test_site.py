"""B5/T10: one front door. Every dashboard is published, carries the shared bar, and old links keep working."""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIVES = ["period-patterns", "nifty-horizons", "seasons-turns", "nifty-long-run", "nifty-calendar", "stock-calendar"]


def test_build_site_publishes_every_page_and_dashboard(tmp_path):
    out = tmp_path / "_site"
    subprocess.run(["sh", "scripts/build_site.sh", str(out)], cwd=ROOT, check=True)
    for page in ["index.html", "area.html", "claims.html", "now.html", "guide.html", "market.html", "ledger.html", "court.html"]:
        assert (out / page).exists(), page
    for d in DIVES:
        assert (out / d / "index.html").exists() and (out / d / "data.js").exists(), d
    # every page and dashboard the search and nav point at exists in the built site
    pages = re.findall(r'h: "([^"]+)"', (ROOT / "dashboard/assets/search.js").read_text())
    assert len(pages) >= 15
    for h in pages:
        assert (out / h).exists() or (out / h / "index.html").exists(), h


def test_dashboards_carry_the_shared_bar():
    for d in DIVES:
        assert '<script src="../assets/frontdoor.js" defer></script>' in (ROOT / d / "index.html").read_text(), d


def test_pages_workflow_uses_the_same_assembly():
    assert "sh scripts/build_site.sh _site" in (ROOT / ".github/workflows/pages.yml").read_text()


def test_light_chart_bundle_everywhere():
    html = list((ROOT / "dashboard").glob("*.html")) + [ROOT / d / "index.html" for d in DIVES]
    for f in html:
        t = f.read_text()
        assert "plotly.min.js" not in t, f"{f.name} loads the full 3.6 MB Plotly bundle"
    # the cartesian bundle has no pie, sankey, map or 3D traces: make sure nothing asks for one
    banned = re.compile(r'type["\']?\s*:\s*["\'](pie|sankey|scatter3d|surface|scattergeo|choropleth|scattermapbox|sunburst|treemap|candlestick|ohlc|indicator|table|parcoords|scatterpolar)["\']')
    for f in html + list((ROOT / "dashboard/data").glob("*.js")) + [ROOT / d / "data.js" for d in DIVES] + list((ROOT / "dashboard/assets").glob("*.js")):
        assert not banned.search(f.read_text()), f


def test_creator_csv_matches_asset_classes_columns():
    import csv
    stances = list(csv.reader((ROOT / "research/creators/stances.csv").open()))
    grades = list(csv.reader((ROOT / "research/creators/grades.csv").open()))
    assert stances[0] == ["ledger_id", "date", "date_precision", "channel", "speaker", "video", "url", "item", "item_kind", "stance",
                          "confidence", "horizon_months", "evidence", "source_note", "added"]
    assert grades[0] == ["ledger_id", "channel", "item", "date", "stance", "horizon_months", "due", "status", "excess_pct", "benchmark", "correct"]
    ids = [r[0] for r in stances[1:]]
    assert len(ids) == len(set(ids)) and all(i.startswith("TC-") for i in ids)
    assert [r[0] for r in grades[1:]] == ids
    assert (ROOT / "dashboard/data/creator-stances.csv").read_text() == (ROOT / "research/creators/stances.csv").read_text()
