# ADR 0005: Django Channels + HTMX WebSockets for live updates

- **Status:** Accepted
- **Date:** 2026-11-28

## Context
Stock, incoming requests and notifications should update without reloading. v2 used SSE from a single process.

## Decision
Use **Django Channels** with a Redis channel layer. The server sends rendered HTML fragments; the **HTMX WebSocket extension** swaps them in. Groups per user, per listing and per district. Pages fall back to polling every 60 s.

## Alternatives considered
- **SSE**: one-way only, and Django's SSE support is weaker than Channels.
- **Polling only**: simple but wasteful and slow to react.

## Consequences
- Live updates reuse the same templates as normal pages.
- Needs an ASGI server (Uvicorn) and nginx WebSocket upgrade headers.
