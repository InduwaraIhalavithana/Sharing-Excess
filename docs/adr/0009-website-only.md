# ADR 0009: Website only for now; mobile later through the API

- **Status:** Accepted
- **Date:** 2026-11-28

## Context
A Flutter app was planned, then dropped by the owner on 2026-11-21 ("just the website is enough for now").

## Decision
Ship a responsive, installable website (PWA). Keep a small read-only REST API (DRF + OpenAPI) so a mobile app or the MCP server can use public data later.

## Alternatives considered
- **Flutter app + web**: large extra scope (Dart, app stores, device testing) with no device to test on.

## Consequences
- One codebase, one deployment; testing in browsers at phone and desktop widths.
- Native-only features (background location, store presence) are out of scope.
