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

## Phase 3: public website (2026-11-29)

- **Went well:** building the pages on the Phase 0 components kept them consistent; the guest-to-request journey
  worked first time in real Chrome.
- **Caught by the width sweep:** Tamil pages scrolled sideways at 1280 px. The cause was the footer credit, not the
  header as first assumed; measuring which element overflowed found it in one step.
- **Found:** Django ships no Sinhala catalogue, so dates and "2 hours ago" were English on Sinhala pages; dates and
  countdowns now use our own names and wording.
- **Change:** measure before fixing layout bugs; write test helpers that look only at the part of the page under test.

## Phase 4: signed-in areas (2026-11-29)

- **Went well:** two browser windows in one Playwright test proved the whole donor-to-recipient handover, photo
  pipeline and contact reveal end to end.
- **Found by looking, not by tests:** the rating stars stacked vertically because a general form rule outranked them;
  the nav highlighted "Find food" on the post-food page.
- **Lost time:** byte escapes in test code were mangled by the shell several times. Write such code with the file tool,
  or avoid escapes (`bytes([0x89, ...])`).
- **Change:** a typed request for signed-in views (`AuthedRequest`) instead of scattering type-ignore comments.

## Phase 5: background jobs and live updates (2026-11-29)

- **Went well:** keeping the domain events from Phase 2 meant jobs, emails, push and live updates plugged in as
  handlers without touching the services.
- **Found by watching the logs, not by tests:** redis-py 8's 5-second default socket timeout broke every idle
  WebSocket every 5 seconds. Tests passed because they use an in-memory channel layer.
- **Found by testing the launcher:** `start-services.bat` named its services, so the new worker would never have
  started from a double-click.
- **Change:** after adding a service, check the launchers and CI start it too; read server logs during manual tests.

## Phase 6: privacy and security (2026-11-29)

- **Went well:** the domain services made erasure safe to write: ending handovers reuses the same cancel and close
  rules, so held food goes back on offer and both sides are notified.
- **Found by reading Sinhala, not by tests:** 23 strings per language had shipped with makemessages' "fuzzy" guesses
  ("Delete my account" read as "Create an account"), some since Phase 4. The build removed the fuzzy flag and kept
  the guess. Now only our dictionaries count, and a test fails on any translation that is not in them.
- **Found by the manual walkthrough:** the dev worker does not reload, so a new task was dropped and the export sat
  at "pending" for the hour. Lost or failed exports can now be asked for again after 10 minutes.
- **Found by ZAP:** `connect-src ws: wss:` allowed websockets to any host; now this host only.
- **Change:** restart the worker after adding tasks; read every new Sinhala and Tamil page, not just the counts.

## Phase 7: quality (2026-11-29)

- **Went well:** axe in the browser tests found four real accessibility problems on the first run, all small and fixed
  the same hour; every page now scores 100 for accessibility in Lighthouse.
- **Found by measuring, not guessing:** English pages were downloading the Sinhala and Tamil fonts (180 KB) because
  of two words in the language switcher and a shared zero-width joiner; Leaflet loaded on every food page.
- **The big one:** the first load test gave 8-second pages at 30 requests a second. Profiling showed Django under
  ASGI runs one ordinary view at a time per process. Pages moved to gunicorn (processes, not threads) and food cards
  are cached against a stock version number: 102 ms at the 95th percentile, nothing oversold.
- **Caught by a unit test:** the first card cache keyed on the address, so a withdrawn location consent could still
  show cached distances. The key now uses what the server actually applied.
- **Change:** measure on the production build behind nginx; development-server numbers misled every time. The full
  every-role audit on a copy of real data moves to Phase 8, right after the v2 import.
