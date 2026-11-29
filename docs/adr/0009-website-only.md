# ADR 0009: Website only, no mobile app

- **Status:** Accepted
- **Date:** 2026-11-28

## Context
A Flutter app was planned, then dropped by the owner on 2026-11-21 ("just the website is enough for now").

## Decision
Ship a responsive, installable website (PWA). No mobile app is planned. The small read-only REST API (DRF + OpenAPI) is
for the MCP server and anyone reusing public data.

Updated 2026-11-29: the owner removed the mobile app from all plans (it was earlier described as "later, through the API").

## Alternatives considered
- **Flutter app + web**: large extra scope (Dart, app stores, device testing) with no device to test on.

## Consequences
- One codebase, one deployment; testing in browsers at phone and desktop widths.
- Native-only features (background location, store presence) are out of scope.
