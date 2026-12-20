# Sharing Excess v3 — Requirements

Status: draft for Phase 0 (2026-11-28). Source of truth for scope; the GitHub Project board mirrors the user stories below.
v3 rebuilds every v2 feature on a new stack (Django, PostGIS, HTMX, Celery, Channels) as a **website only**.

## 1. Purpose

Sharing Excess fights hunger and poverty in Sri Lanka. People give food and everyday essentials (clothes, school
supplies, household items, baby and hygiene items) to nearby people and organisations who need them most, free; no money
changes hands. It does not check what is given or supervise handovers; it makes finding, holding and handing things
over fast, fair and private. (Essentials were added in Phase 8, 2026-11-30, at the owner's request.)

## 2. Stakeholders

| Stakeholder | Interest |
|---|---|
| **Donor** (household, restaurant, hotel, bakery, event organiser, farmer) | Post food in under a minute; hand it to someone reliable; see the impact |
| **Recipient** (individual or family) | Find food nearby, quickly, without exposing their address to the public |
| **NGO** (community kitchen, children's or elders' home, temple, school, volunteer group) | Request food in bulk, run community events, be listed in the directory |
| **Admin** (one account) | Approve NGOs, remove unsafe or abusive content, answer feedback, keep the platform healthy |
| **Guest** (not signed in) | Browse what is available, events and NGOs; understand how it works before signing up |
| **Owner / developer** | A maintainable, well-documented showcase project |

## 3. Functional requirements

| ID | Requirement |
|---|---|
| FR-1 | People can sign up as donor, recipient or NGO, confirm their email with a 6-digit code, and sign in with their password |
| FR-2 | NGO accounts can request food and post events only after the admin approves them |
| FR-3 | Donors post listings with 1–3 photos, quantity + unit, category, district + town, private pickup address/phone, expiry date and time (at most 30 days ahead), optional prepared time, pickup/delivery, and a "safe and not expired" confirmation; listings go live immediately |
| FR-4 | Everyone sees food nearest first: by distance when they share a location, otherwise own district → neighbouring districts → the rest; within a group, food that expires first comes first |
| FR-5 | Recipients and approved NGOs request all or part of a listing; the quantity is held for them at once and can never be promised twice |
| FR-6 | Donors accept or decline requests (a decline needs a reason); held stock returns when a request is declined, cancelled, expires, or ends as a no-show |
| FR-7 | Contact details (address, phone) are shown only to the donor and the one recipient whose request was accepted |
| FR-8 | Handovers move through collected → completed (or no-show); after completion each side can rate the other once (1–5 stars + comment) |
| FR-9 | Listings expire automatically at their expiry time and leave the feed at once |
| FR-10 | Approved NGOs publish community events (food drive, volunteering, distribution, awareness, workshop, other) with photos, capacity and public contact; signed-in users join; anyone can subscribe to event emails, which start once the address is confirmed from an emailed link |
| FR-11 | People choose which districts or distance and food categories trigger alerts, by in-app notification, email and browser push |
| FR-12 | Anyone, signed in or not, can report a listing, user, event or request; the admin actions or dismisses reports |
| FR-13 | Signed-in users send private feedback to the admin and receive replies |
| FR-14 | The admin approves/rejects NGOs, closes/deletes listings and events, suspends users, reviews reports and feedback, and sees platform statistics; every admin action is logged |
| FR-15 | Everything works in English, Sinhala and Tamil, in light and dark themes |
| FR-16 | People can download their data, manage consents, and delete their account |
| FR-17 | A public impact page shows meals shared, kilograms saved, estimated CO₂e avoided and districts reached |
| FR-18 | A read-only public API and an MCP server expose public listings, events and NGOs |

## 4. Non-functional requirements

| ID | Requirement | Measure |
|---|---|---|
| NFR-1 Performance | Fast on a mid-range phone | LCP < 2.5 s, INP < 200 ms, CLS < 0.1; Lighthouse Performance ≥ 90 |
| NFR-2 Server speed | Feed queries | p95 < 300 ms for 30 results under 200 virtual users (k6) |
| NFR-3 Correctness | No food promised twice | 50 concurrent requests for one listing → zero oversold portions; property-based tests of stock invariants |
| NFR-4 Accessibility | WCAG 2.2 AA | axe clean on every page; keyboard and screen-reader checks; Lighthouse Accessibility ≥ 95 |
| NFR-5 Layout | Works at every common size | No sideways scroll at 390, 1280, 1536, 1745 and 1920 px |
| NFR-6 Languages | Natural Sinhala and Tamil | Every message translated (test); glossary followed |
| NFR-7 Privacy | Sri Lanka PDPA | Consents, export, erasure, retention rules; no exact location or contact in public responses |
| NFR-8 Security | OWASP Top 10 | ZAP baseline with no high findings; Argon2 hashes; rate limits |
| NFR-9 Reliability | Recoverable | Nightly backups with a tested restore; health checks; restart policies |
| NFR-10 Maintainability | Clean, layered code | Ruff, mypy, import-linter layer contracts and SonarCloud quality gate in CI; coverage ≥ 85% |
| NFR-11 Operability | Easy to run | `setup.bat`, `start-services.bat`, `stop-services.bat` work from a real double-click; ports 8200 / 8201 / 8202 |
| NFR-12 Observability | Problems are visible | Structured logs, metrics, traces, error tracking, alerts |
| NFR-13 Low data | Usable on slow connections | Thumbnails, compressed images, low-data mode |

## 5. Scope (MoSCoW)

- **Must:** parity with v2, fresh design, EN/SI/TA, light/dark, PostGIS nearest-first, live updates, PDPA features, launchers.
- **Should:** Web Push, PWA install + offline page, impact page, MCP server, Helm chart on kind, supply-chain security, property-based tests, feature flags, open-source readiness, write-ups, accessibility statement.
- **Could:** Google sign-in, Cloudflare CDN, privacy-friendly analytics.
- **Won't (this version):** AI features, payments, microservices, real-world pilot.
- **Not planned:** a mobile app. The website installs on phones as an app (PWA) instead.

## 6. User stories

Format: role, priority (Must/Should/Could), size (S/M/L), phase, acceptance criteria. Each story becomes an issue on the board.

### US-01 Sign up with a role
- **As** a visitor **I want** to create a donor, recipient or NGO account **so that** I can share or receive food.
- Priority: Must · Size: M · Phase: 1
- [ ] Sign-up asks for name, email, password, role and district (NGOs also give organisation details)
- [ ] A 6-digit code is emailed; the account is active only after the code is entered (15 minutes, 5 tries)
- [ ] Works in EN/SI/TA, light/dark, at all five widths

### US-02 Sign in and recover access
- **As** a member **I want** to sign in with my password, and reset a forgotten password **so that** I never get locked out.
- Priority: Must · Size: M · Phase: 1
- [ ] Password and code sign-in both work; failed attempts are rate-limited
- [ ] Password reset by emailed link; other sessions end when the password changes
- [ ] v2 accounts sign in with their old passwords, which are upgraded to Argon2

### US-03 Admin two-factor sign-in (dropped)
Removed on 2026-12-12 by the owner's decision. The admin signs in like every other account.

### US-04 Choose language and theme
- **As** anyone **I want** to switch between English, Sinhala and Tamil and between light and dark **so that** I can read comfortably.
- Priority: Must · Size: M · Phase: 1
- [ ] Language is in the URL (`/en/`, `/si/`, `/ta/`) with `hreflang` links
- [ ] Switching language keeps filters, scroll position and half-typed form text (never passwords or files)
- [ ] The theme applies before first paint (no flash) and is remembered

### US-05 See food near me
- **As** a recipient **I want** the nearest food first **so that** I can collect it before it spoils.
- Priority: Must · Size: L · Phase: 3
- [ ] With location consent, results are ordered by distance from the public point; otherwise district → neighbours → rest
- [ ] Within a group, the soonest expiry comes first; expired food never appears
- [ ] Filters (district, radius, category, pickup/delivery, search) update only the results and the URL

### US-06 Map view
- **As** a recipient **I want** to see food on a map **so that** I can judge distance at a glance.
- Priority: Must · Size: M · Phase: 3
- [ ] Map/list toggle; markers at grid-snapped public points; OpenStreetMap and geoBoundaries attribution shown
- [ ] The map never reveals an exact pickup location

### US-07 Listing detail
- **As** a visitor **I want** photos, live stock and a countdown **so that** I know what is left and for how long.
- Priority: Must · Size: M · Phase: 3
- [ ] Stock updates live while the page is open
- [ ] The countdown turns urgent near expiry and the listing shows as expired at zero (never stuck at 00:00)

### US-08 Request food
- **As** a recipient or approved NGO **I want** to request all or part of a listing **so that** it is held for me.
- Priority: Must · Size: L · Phase: 2–3
- [ ] The quantity is held immediately; two requests can never hold the same portion (row lock + CHECK constraint)
- [ ] A double-click or retry never creates two requests (idempotency key)
- [ ] Guests are asked to sign in and come back to the same listing

### US-09 Post food
- **As** a donor **I want** to post food with photos in under a minute **so that** it is shared before it spoils.
- Priority: Must · Size: L · Phase: 4
- [ ] 1–3 photos, compressed in the browser, re-encoded to WebP on the server with location data removed
- [ ] Expiry at most 30 days ahead; the safety confirmation is required
- [ ] Pickup point picked on a map; address and phone stay private

### US-10 Answer requests
- **As** a donor **I want** to accept or decline requests **so that** food goes to someone who will collect it.
- Priority: Must · Size: M · Phase: 4
- [ ] Accept reveals contact details to that recipient only; decline needs a reason and returns the stock
- [ ] Incoming requests appear live without reloading

### US-11 Complete a handover
- **As** a donor or recipient **I want** to mark food collected, completed or no-show **so that** the record is accurate.
- Priority: Must · Size: M · Phase: 4
- [ ] Only valid state changes are allowed (state machine); no-show returns stock
- [ ] Contact details are masked 30 days after completion

### US-12 Rate each other
- **As** a donor or recipient **I want** to rate the other side after a completed handover **so that** reliable people stand out.
- Priority: Must · Size: S · Phase: 4
- [ ] One rating per person per handover; averages shown on public profiles

### US-13 Recipient dashboard
- **As** a recipient **I want** my requests with a status timeline **so that** I always know what happens next.
- Priority: Must · Size: M · Phase: 4
- [ ] Call and directions links appear after acceptance

### US-14 Donor dashboard
- **As** a donor **I want** my listings, live requests and impact **so that** I can manage everything in one place.
- Priority: Must · Size: M · Phase: 4
- [ ] Edit and close listings; numbers of meals and kilograms shared

### US-15 NGO approval
- **As** the admin **I want** to approve or reject NGOs **so that** only real organisations act as NGOs.
- Priority: Must · Size: S · Phase: 2
- [ ] Rejection needs a reason, which the NGO sees; the decision is logged

### US-16 NGO events
- **As** an approved NGO **I want** to publish events with photos and capacity **so that** volunteers and families can join.
- Priority: Must · Size: M · Phase: 4
- [ ] Create, edit, cancel; up to 3 photos; attendee list for the owner
- [ ] Running events show as "Happening now" on the home page

### US-17 Join events and subscribe
- **As** a member **I want** to join events, and anyone can subscribe to event emails **so that** nobody misses a drive.
- Priority: Must · Size: S · Phase: 3–4
- [ ] Capacity respected; reminders an hour before and at the start

### US-18 NGO directory and profiles
- **As** a visitor **I want** to browse NGOs and public profiles **so that** I can see who is active nearby.
- Priority: Must · Size: S · Phase: 3
- [ ] No email or phone in the directory; event contacts only

### US-19 Alerts
- **As** a member **I want** to choose districts or a distance and food categories for alerts **so that** I hear only about food I can use.
- Priority: Must · Size: M · Phase: 5
- [ ] In-app, email and browser push channels, each switchable
- [ ] A slow mail server never delays posting or requesting

### US-20 Notifications
- **As** a member **I want** a live bell and a notifications page **so that** I react quickly.
- Priority: Must · Size: M · Phase: 4–5
- [ ] Unread count updates live; mark one or all as read; delete

### US-21 Browser push
- **As** a member **I want** browser notifications when the site is closed **so that** I do not miss food.
- Priority: Should · Size: M · Phase: 5
- [ ] Web Push with VAPID keys; expired subscriptions removed; works when installed on iPhone

### US-22 Report content
- **As** anyone **I want** to report a listing, user, event or request **so that** unsafe or abusive content is removed.
- Priority: Must · Size: S · Phase: 4
- [ ] Rate-limited; the admin sees reports in a queue and actions or dismisses them

### US-23 Feedback to the admin
- **As** a member **I want** to send feedback and read the reply **so that** I can raise problems privately.
- Priority: Must · Size: S · Phase: 4

### US-24 Admin panel
- **As** the admin **I want** one panel for users, NGOs, listings, events, reports, feedback and statistics **so that** I can keep the platform healthy.
- Priority: Must · Size: M · Phase: 2, 4
- [ ] Django admin with the Unfold theme, brand colours and dashboard charts
- [ ] The admin account cannot be suspended, deleted or edited from the panel; every action is in the audit log
- [ ] The panel cannot create or edit any account, set passwords, change roles or attach emails (view-only; suspend, restore, delete and NGO approval stay)

### US-25 Settings and account
- **As** a member **I want** to edit my profile, photo, alerts, password, language and theme **so that** the site fits me.
- Priority: Must · Size: M · Phase: 4

### US-26 Privacy controls
- **As** a member **I want** to manage consents, download my data and delete my account **so that** I control my information.
- Priority: Must · Size: M · Phase: 6
- [ ] JSON export ready within minutes, link valid 48 hours
- [ ] Deletion removes personal data and anonymises ratings and reports

### US-27 Guided tours
- **As** a new member **I want** short first-run tips for my role **so that** I learn the site quickly.
- Priority: Must · Size: S · Phase: 4
- [ ] Tours match the current screens in all three languages

As anyone, I want help on every page. A Help button starts a tour of the page I am on and links to Help and support,
which has short answers and a tour for each page.

### US-28 Home page
- **As** a visitor **I want** a lively home page with live numbers, nearby food, how it works and an FAQ **so that** I trust the platform.
- Priority: Must · Size: M · Phase: 3

### US-29 About, contact and legal pages
- **As** a visitor **I want** about, contact, privacy and terms pages **so that** I understand who runs the site and how data is used.
- Priority: Must · Size: S · Phase: 3, 6

### US-30 Install as an app
- **As** a phone user **I want** to add the site to my home screen and see an offline page without signal **so that** it feels like an app.
- Priority: Should · Size: S · Phase: 7

### US-31 Low-data mode
- **As** someone on a slow connection **I want** a low-data mode **so that** pages load quickly.
- Priority: Should · Size: S · Phase: 7

### US-32 Impact page
- **As** a visitor **I want** to see meals shared, kilograms saved and CO₂e avoided **so that** I see the difference the platform makes.
- Priority: Should · Size: M · Phase: 10

### US-33 Public API and MCP server
- **As** a developer or AI assistant user **I want** read-only access to public listings, events and NGOs **so that** other tools can help people find food.
- Priority: Should · Size: M · Phase: 10
- [ ] OpenAPI at `/api/schema/`; throttled; public fields only

### US-34 Import v2 data
- **As** the owner **I want** v2 accounts and photos moved to v3 **so that** nobody has to sign up again.
- Priority: Must · Size: S · Phase: 8
- [x] Done and later removed (2026-12-16, audit 3): the importer ran once and v2 is gone. The password hasher for imported v2 accounts stays.

### US-35 Easy start and stop
- **As** the owner **I want** `setup.bat`, `start-services.bat` and `stop-services.bat` **so that** I can run the project with a double-click.
- Priority: Must · Size: S · Phase: 1
- [ ] Tested through Explorer, as a real double-click; ports 8200 / 8201 / 8202

### US-36 Demo data
- **As** the owner **I want** a demo seed and a clean remove **so that** screenshots and demos look alive without touching real accounts.
- Priority: Must · Size: S · Phase: 8

### US-37 Documentation
- **As** a reviewer **I want** a docs site, ADRs, diagrams, API docs and a changelog **so that** I understand the project quickly.
- Priority: Must · Size: M · Phases: 0, 8

### US-38 Quality gates
- **As** the owner **I want** CI with lint, types, layer contracts, tests, accessibility, Lighthouse, security scans and coverage **so that** problems are caught before merging.
- Priority: Must · Size: M · Phases: 1, 7

### US-39 Observability
- **As** the owner **I want** logs, metrics, traces and error alerts **so that** I notice problems before users do.
- Priority: Should · Size: M · Phase: 5

### US-40 Kubernetes and supply chain
- **As** the owner **I want** a Helm chart tested on kind, signed images, SBOMs and a Scorecard badge **so that** the project shows modern DevOps practice.
- Priority: Should · Size: M · Phase: 10

### US-41 Open-source readiness
- **As** a potential contributor **I want** contributing guides, templates and good first issues **so that** I can help.
- Priority: Should · Size: S · Phase: 10

### US-42 Deploy
- **As** the owner **I want** staging and production deployments with HTTPS and backups **so that** the site can go live when hosting is chosen.
- Priority: Must · Size: S · Phase: 9

### US-43 Write-ups and showcase
- **As** the owner **I want** a case study, three articles, a demo video, and updated portfolio and CV **so that** the work is visible.
- Priority: Should · Size: S · Phase: 11

### US-44 Google sign-in
- **As** a visitor **I want** to sign in with Google **so that** I do not need another password.
- Priority: Could · Size: S · Phase: after 11
