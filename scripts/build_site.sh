#!/bin/sh
# Assemble the published site: the main dashboard at the root, each separate dashboard in its own folder (so existing
# links keep working). Used by .github/workflows/pages.yml and for local preview:
#   sh scripts/build_site.sh _site && python3 -m http.server 8778 --directory _site
set -eu
OUT="${1:-_site}"
rm -rf "$OUT"
mkdir -p "$OUT"
cp -R dashboard/. "$OUT"/
for d in period-patterns nifty-horizons seasons-turns nifty-long-run nifty-calendar stock-calendar; do
  mkdir "$OUT/$d"
  cp "$d/index.html" "$d/data.js" "$OUT/$d/"
done
