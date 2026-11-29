# Changelog

All notable changes to Sharing Excess v3. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versions follow [Semantic Versioning](https://semver.org/). v2 history is in the `v2-final` tag.

## [Unreleased]

### Added (Phase 2: core domain)

- Food listings with photos, private pickup details and a public map point snapped to a ~1 km grid.
- Nearest-first feed: by distance when a location is shared, otherwise own district, neighbouring districts, then the rest.
- Food requests as an explicit state machine; stock held through one facade under row locks and a database CHECK
  constraint; idempotency keys so a double-click or retry never makes two requests.
- Ratings, reports, community events (places, sign-ups, email subscribers), feedback with admin replies.
- NGO approval and rejection with a reason; account suspension; an audit log of every admin action.
- In-app notifications from domain events, shown in the reader's language.
- Admin panel for every record; admin actions go through the same services as the site.
- Sinhala and Tamil for every new message.
- Tests: every v2 rule mapped to a test in `docs/rules.md`; Hypothesis properties for the stock; real two-connection
  race tests.

### Added (Phase 1: foundation)

- Django project with accounts (email codes, two-step sign-in for the admin), Unfold admin, design system,
  English/Sinhala/Tamil, light and dark themes, Docker launchers, CI.
