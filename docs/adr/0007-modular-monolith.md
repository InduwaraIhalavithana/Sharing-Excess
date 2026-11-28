# ADR 0007: Modular monolith with layered apps

- **Status:** Accepted
- **Date:** 2026-11-28

## Context
One developer, one deployable, but the code must stay organised through a full rewrite.

## Decision
One Django project split into apps (`accounts`, `listings`, `requests`, ...). Each app is layered: views -> services (writes) / selectors (reads) -> models. **import-linter** contracts in CI enforce the layers.

## Alternatives considered
- **Microservices**: operational cost with no benefit at this size.
- **Unstructured Django apps** (logic in views and models): fast at first, tangled later.

## Consequences
- Clear seams for testing and for a later split if ever needed.
- A little more ceremony per feature (service and selector functions).
