#!/bin/sh
# Lighthouse (phone settings) for the key pages. Usage, with the Docker stack running:
#   docker build -t se-lighthouse loadtests/lighthouse
#   docker run --rm --network sharing-excess-v3_default -v "$PWD/lighthouse-out:/out" --entrypoint sh se-lighthouse /run.sh
BASE=${BASE:-http://web:8004}
for page in ${PAGES:-en/ en/food/ en/events/ si/ ta/food/}; do
  name=$(echo "$page" | tr '/' '_')
  lighthouse "$BASE/$page" --quiet --chrome-flags="--headless=new --no-sandbox ${EXTRA_CHROME_FLAGS:-}" \
    --output=json --output-path="/out/$name.json" >/dev/null 2>&1
  node -e '
    const r = require(process.argv[1]);
    const s = Object.fromEntries(Object.entries(r.categories).map(([k, c]) => [k, Math.round(c.score * 100)]));
    const m = r.audits;
    console.log(process.argv[2].padEnd(10), JSON.stringify(s),
      "LCP", m["largest-contentful-paint"].displayValue, "CLS", m["cumulative-layout-shift"].displayValue,
      "TBT", m["total-blocking-time"].displayValue);
  ' "/out/$name.json" "$page"
done
