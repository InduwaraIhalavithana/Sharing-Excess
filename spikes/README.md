# Phase 0 spikes

Three small experiments that prove the riskiest parts of the v3 stack before Phase 1 builds on them. They run in
Docker on the same ports v3 will use (app 8004, PostGIS 5433, Redis 6380) under the compose project name
`sharing-excess-spike`. This folder is removed when Phase 1 lands; the findings below move into the real code.

```bash
docker compose up -d db redis
docker compose run --rm web sh -c "python manage.py migrate && python manage.py load_districts && python manage.py seed_spike"
docker compose up -d web          # http://127.0.0.1:8004/  /listing/1/  /fonts/
docker compose run --rm web python -m pytest
docker compose down -v            # remove containers and the spike database
```

## Results (2026-11-28)

All 6 tests pass: `docker compose run --rm web python -m pytest` → `6 passed`.

### 1. GeoDjango + PostGIS in Docker: works

- `python:3.13-slim` + `gdal-bin libgdal-dev libgeos-dev libproj-dev`, Django 6.0.10, `postgis/postgis:18-3.6`. No GDAL
  on Windows needed.
- The 25 districts load from **geoBoundaries gbOpen LKA ADM2 (simplified, 241 KB)**, ODbL 1.0, OpenStreetMap
  contributors. Attribution is shown on every map.
- Ordering by real distance (`Distance` on a geography column) works: from Kandy the order is Kandy, Matale, …, Jaffna.
- The CHECK constraint `0 ≤ available ≤ total` rejects overselling at the database level.
- **Finding: v2's hand-written border table was wrong on 8 pairs.** Checked against the full-detail boundaries
  (1.3 MB): 3 pairs v2 called neighbours are 8.5–13.9 km apart (Badulla–Hambantota, Badulla–Polonnaruwa,
  Matale–Nuwara Eliya), and 5 real shared borders were missing (Ampara–Hambantota 15 km, Ampara–Matale 12 km,
  Badulla–Kandy 41 km, Badulla–Matale 15 km, Mannar–Mullaitivu 55 km). The derived 58 pairs are identical at
  0, 50, 250 and 1000 m tolerance and match the full-detail data, so v3 uses the PostGIS-derived neighbours and the
  test pins the corrected table (`geo/v2_borders.py`).

### 2. HTMX + Channels live updates: works

- A POST takes one portion under `SELECT … FOR UPDATE`; after commit the server renders the stock fragment and
  `group_send`s it; every open page receives it over the WebSocket and HTMX swaps it in (`hx-swap-oob`).
- The test drives a real WebSocket (`WebsocketCommunicator`) through the ASGI app and Redis.
- **Finding:** `channels.testing` imports Daphne, so Daphne is a **test-only** dependency even though Uvicorn serves
  the app.

### 3. Strict CSP + Alpine + HTMX + Sinhala/Tamil fonts: works

- Pages send `script-src 'self'; style-src 'self'` with no `unsafe-inline` or `unsafe-eval`.
- Alpine's **CSP build** (3.17.5) with components registered in a static file (`Alpine.data`), and HTMX 2.0.11 with
  `allowEval: false`, `includeIndicatorStyles: false`, `allowScriptTags: false` set through the `htmx-config` meta tag.
- Tailwind v4.3.5 standalone CLI (checksum verified in the Dockerfile) builds the CSS with no Node at runtime.
- Self-hosted variable fonts: Noto Sans (Latin), Noto Sans Sinhala, Noto Sans Tamil, Bricolage Grotesque
  (SIL OFL 1.1, from Fontsource 5.3.0), with `unicode-range` so a page only downloads the scripts it uses.
- Sinhala and Tamil need line-height 1.75 for body text (1.35 for headings) so vowel signs never touch.

## Carried into Phase 1

| Decision | From |
|---|---|
| PostGIS-derived neighbours, corrected table as the test fixture | Spike 1 |
| Geography column for public points; GiST index | Spike 1 |
| Daphne in dev dependencies only; Uvicorn serves | Spike 2 |
| Rendered fragments over WebSockets, swapped with `hx-swap-oob` | Spike 2 |
| django-csp with the policy proven here; Alpine CSP build; HTMX config meta tag | Spike 3 |
| Tailwind standalone CLI with checksum check in the image | Spike 3 |
| Fonts self-hosted with `unicode-range`; taller line-height for SI/TA | Spike 3 |
