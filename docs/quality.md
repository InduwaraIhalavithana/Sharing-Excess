# Quality: accessibility, speed and load

What is measured, how, and the latest numbers (2026-11-29, Phase 7). Rules and their tests are in
[rules.md](rules.md) (Q1-Q10).

## Accessibility

- **axe-core** (WCAG 2.0/2.1/2.2 A and AA rules, plus best practices) runs in the browser tests on every public and
  signed-in page, in English, Sinhala and Tamil, light and dark, and on the phone menu
  (`tests/e2e/test_accessibility.py`). Result: **no violations**.
- Fixed in Phase 7:
  - the home map's district links were inside an SVG hidden from screen readers;
  - the "under 3 hours" countdown orange was too pale on white (now 4.5:1);
  - card titles skipped a heading level;
  - a progress bar sat in the wrong place in the event facts list.
- Lighthouse accessibility: **100** on every page measured.

## Speed (Lighthouse, phone settings, production build behind nginx)

| Page | Performance | Accessibility | Best practices | SEO | LCP | CLS |
|---|---|---|---|---|---|---|
| /en/ | 96-99 | 100 | 100 | 100 | 1.8-2.1 s | 0 |
| /en/food/ | 98-100 | 100 | 100 | 100 | 1.8-2.1 s | 0.02 |
| /en/events/ | 99-100 | 100 | 100 | 100 | 1.7-2.0 s | 0 |
| /si/ | 88-97 | 100 | 100 | 100 | 2.5-2.9 s | 0 |
| /ta/food/ | 88-99 | 100 | 100 | 100 | 2.0-2.3 s | 0-0.03 |

Ranges are from several runs on a laptop, where the CPU is shared with the whole stack. CI checks the median of three
runs (`lighthouserc.json`): performance ≥ 85, the other categories ≥ 95, layout shift < 0.1, and warns when
LCP > 2.5 s or blocking time > 300 ms.

**Why Sinhala pages are slowest:**
- The Sinhala web font is 127 KB, and Lighthouse's simulation counts it before the main text appears.
- Real browsers show the phone's own Sinhala font first (`font-display: optional`; Android and Windows ship Noto Sans
  Sinhala). They use the web font from the next page on.

What changed to get here:
- **Fonts:** English pages no longer download the Sinhala and Tamil fonts (about 180 KB). Each page language lists
  only its own script font. The language switcher's "සිං" and "தமி" use the system font.
- **Maps:** Leaflet (160 KB) loads only when a map is drawn.
- **nginx:** compression, plus year-long caching of fingerprinted static files (`deploy/nginx/nginx.conf`).
- **Alpine:** one line in the vendored Alpine stops a Chrome deprecation warning (`static/js/vendor/README.md`).

Run it yourself:

```powershell
docker compose --profile prodlike up -d --build app ws proxy
docker build -t se-lighthouse loadtests/lighthouse
docker run --rm --network sharing-excess-v3_default -e BASE=https://proxy -e EXTRA_CHROME_FLAGS=--ignore-certificate-errors -v "${PWD}/lighthouse-out:/out" --entrypoint sh se-lighthouse /run.sh
```

## Load (k6)

`loadtests/run.ps1` builds a throwaway copy of the stack with its own database. It seeds demo data plus 50 signed-in
recipients and one listing of 10 portions, then runs `loadtests/k6/load.js`. Afterwards it checks the stock with
`manage.py loadtest --check` and removes the copy. Your local data is never touched.

Two scenarios run at the same time:
- 200 people browsing (arriving over 10 s, then for 60 s);
- after 30 s, 50 signed-in people request the same 10 portions at once.

| Measure | Result | Target |
|---|---|---|
| Find food, p95 | 102 ms | < 300 ms |
| A listing, p95 | 81 ms | < 300 ms |
| Home, p95 | 150 ms | < 400 ms |
| Listing while signed in, during the race, p95 | 459 ms | < 800 ms |
| Failed requests | 0 of 6,580 | < 1% |
| Portions held in the race | exactly 10 of 10; 40 people told it is gone | nothing oversold |

What changed to get here (the first run gave p95 ≈ 8 s at 30 requests a second):

1. **Pages on gunicorn, live updates on uvicorn.** Under ASGI, Django runs one ordinary view at a time per process.
   Pages now go to gunicorn (`deploy/gunicorn.conf.py`) and only `/ws/` goes to the ASGI service. Rendering is CPU
   work in Python, so more processes with few threads works best: 16 processes × 1 thread served 4× more than 8 × 8.
2. **Cached food cards** (plan §12). The rendered cards on find-food and home are cached for 30 s. Every hold,
   release, new or closed listing, edit, expiry and photo change bumps one version number
   (`apps/listings/feed_cache.py`), so nobody sees stale stock. Home totals are cached for 10 minutes.

## Installable app and low-data mode

- **Installable app:**
  - a web manifest, icons, and an "Install the app" button when the browser offers it;
  - the service worker keeps the CSS, scripts, fonts and icons, and shows an offline page in the visitor's language;
  - pages, photos and anything personal are never stored on the device.
- **Low-data mode** (footer and Settings, remembered per device):
  - lists show the food emoji instead of photos, and detail pages load photos on a tap;
  - maps wait for "Load the map";
  - the phone's own fonts are used.
