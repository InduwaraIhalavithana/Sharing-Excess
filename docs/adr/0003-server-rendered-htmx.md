# ADR 0003: Server-rendered pages with HTMX instead of a SPA

- **Status:** Accepted
- **Date:** 2026-11-28

## Context
v2 is a React SPA. v3 is a website only; it should be fast on phones, indexable by search engines, accessible, and teach a different front-end approach from the owner's React projects.

## Decision
Render pages with **Django templates** (components are plain template includes; django-cotton was tried and removed unused on 2026-12-16), add interactivity with **HTMX** and **Alpine.js** (CSP build), style with **Tailwind CSS v4**. Every page works without JavaScript; HTMX improves it.

## Alternatives considered
- **React / Next.js**: already used in ConferenceHub and SmartAgri; duplicate skills; more JavaScript to ship.
- **Flutter web**: slow first load and weak SEO (rejected 2026-11-21).

## Consequences
- Less JavaScript, faster first paint, simpler state (the server is the source of truth).
- A language switch is a full page load: filters, scroll and form text must be carried over deliberately.
- Rich client widgets (map, charts) stay small, isolated scripts.
