# Vendored front-end libraries

Kept in the repository (no CDN), so the strict Content-Security-Policy can stay `script-src 'self'`.

| File | Version | Source | Local change |
|---|---|---|---|
| `htmx.min.js` | see file header | https://github.com/bigskysoftware/htmx | none |
| `htmx-ext-ws.js` | see file header | https://github.com/bigskysoftware/htmx-extensions | none |
| `alpine-csp.min.js` | 3.17.5 | `@alpinejs/csp` `dist/cdn.min.js` | Skips every global name containing "fence" (`Fence`, `FencedFrameConfig`, `HTMLFencedFrameElement`) when it reads the global names at start-up (next to Alpine's own `styleMedia` and `sharedStorage` skips). Reading it triggers a Chrome deprecation warning, which costs the Lighthouse "best practices" score. Re-apply or drop when upgrading. |
| `leaflet/` | 1.9.4 | https://leafletjs.com | none; loaded only when a map is drawn |
