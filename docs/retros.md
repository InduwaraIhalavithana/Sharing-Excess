# Phase retros

Short notes after each phase: what went well, what to change next time.

## Phase 1: foundation (merged 2026-11-29, PR #68)

- **Went well:** sign-up and sign-in in three languages and both themes; launchers passed a real double-click.
- **Caught late:** the strict Content Security Policy silently dropped every `style=""` attribute. Chrome on
  `localhost` showed nothing, but CI (reaching the site as `http://web:8004`) did. A unit test now bans inline styles.
- **Change:** run the Playwright suite locally in Docker before pushing, not only Chrome by hand.

## Phase 2: core domain (2026-11-29)

- **Went well:** writing the v2 rules down first (`docs/rules.md`) made the tests the definition of done.
- **Found:** the Phase 0 state diagram said accepted requests expire; v2's code never did that. The diagram now
  matches the code.
- **Found:** notification handlers that read the request's current status mislabelled quick successive steps; the
  status now travels with the event.
- **Change:** transactional tests empty every table, so fixtures that rely on seeded data must reload it.
