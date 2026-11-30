# Sharing Excess v3 documentation

Sharing Excess fights hunger and poverty in Sri Lanka: food and everyday essentials, given free to the people who need
them most, nearest first. v3 is a rebuild on Django, PostgreSQL/PostGIS, HTMX, Celery and Channels; v2 (FastAPI + React)
is kept at the `v2-final` tag.

These pages are also a website: `pip install -r docs/requirements-docs.txt`, then `mkdocs serve` (or `mkdocs build`).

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
| [design/](design/README.md) | The approved design (mock-ups in `design/refresh/`) and the earlier Phase 0 direction |
| [import-v2.md](import-v2.md) | Moving accounts and records from v2 |
| [changelog.md](changelog.md) | What changed, release by release |
| Phase 0 spikes | Removed in Phase 1; their findings live in the code and in PR #67 |

Work is tracked on the **Sharing Excess v3** GitHub Project: one issue per user story, a milestone per phase.
