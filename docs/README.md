# Sharing Excess v3 documentation

v3 rebuilds Sharing Excess as a website on Django, PostgreSQL/PostGIS, HTMX, Celery and Channels.
v2 (FastAPI + React) stays on `master` and at the `v2-final` tag until v3 reaches feature parity.

| Document | What it holds |
|---|---|
| [requirements.md](requirements.md) | Purpose, stakeholders, functional and non-functional requirements, MoSCoW scope, 44 user stories |
| [glossary.md](glossary.md) | English / Sinhala / Tamil terms every page must use |
| [adr/](adr/README.md) | Architecture decision records: why Django, PostGIS, HTMX, Celery, Channels, allauth, a modular monolith, Web Push, website only |
| [rules.md](rules.md) | Every business rule (from v2's code, plus v3 additions) and the test that proves it |
| [quality.md](quality.md) | Accessibility, Lighthouse and load-test results, and how to run them |
| [security.md](security.md) | Privacy rights, retention periods, security checks in CI and accepted findings |
| [retros.md](retros.md) | Short notes after each phase |
| [diagrams.md](diagrams.md) | Context, containers, use cases, data model, request flow, request states, alert fan-out, deployment |
| [design/](design/README.md) | Style guide and key screen mock-ups (open `design/index.html`) |
| Phase 0 spikes | Removed in Phase 1; their findings live in the code and in PR #67 |

Work is tracked on the **Sharing Excess v3** GitHub Project: one issue per user story, a milestone per phase.
