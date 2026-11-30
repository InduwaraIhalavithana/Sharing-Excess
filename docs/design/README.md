# Design

**Current design: [`refresh/`](refresh/index.html) (approved 2026-11-30).** It replaced the Phase 0 direction below after
the owner's review: the original logo and its colours, a distinct light and dark personality, essentials next to food,
the hunger-and-poverty mission, icons, motion and one page width for Windows scaling. Build the mock-ups with
`python docs/design/refresh/build.py`; previews are in `refresh/preview/`. Icons: Lucide (ISC licence).

---

## Phase 0 design (superseded)

Open **`index.html`** in this folder in a browser. Every screen has the language (EN / සිං / தமி) and theme
(Light / Dark) switches at the top; resize the window to see phone and wide layouts. Add `?theme=dark&lang=si` to a
screen's address to open it directly in a theme and language.

| Screen | What it shows |
|---|---|
| `style-guide.html` | Colours, type, buttons, chips, form, the freshness band, request timeline, empty state, toast |
| `home.html` | Live district map of Sri Lanka, live numbers, "Just shared", food near you, an event happening now, how it works |
| `find-food.html` | Filters, nearest-first results, live "Just shared" column, alerts |
| `listing.html` | Photo, live stock, expiry countdown, request form, private pickup area |
| `donor.html` | Live incoming requests (one arrives after 4 seconds), the donor's listings, quick "share food" form |

Mock-up data is invented; names of people, temples and businesses are fictional.

## Direction

The colours come from Sri Lankan food rather than a generic app palette, and pages are never plain white.

| Token | Light | Dark | Use |
|---|---|---|---|
| `--leaf` (banana leaf) | `#157A55` | `#4FC48A` | Brand, primary buttons, "most food" on the map |
| `--leaf-deep` (leaf ink) | `#0E3B2B` | `#08170F` | Text, dark bands |
| `--paddy` | `#EEF5E6` | `#0F241C` | Page background |
| `--paddy-2` | `#E2EDD6` | `#132D22` | Alternate section bands |
| `--card` | `#FBFDF6` | `#17332A` | Cards and panels |
| `--turmeric` | `#F2A21B` | `#F6B544` | Warm highlights, "share food" actions, focus ring |
| `--coconut` (king coconut) | `#E8702A` | `#FF8C4A` | Food expiring in under 3 hours |
| `--chilli` | `#C2362B` | `#FF6B5B` | Under 1 hour, errors, destructive actions |

**Type:** Bricolage Grotesque (headlines, slightly condensed) and Noto Sans for everything else. Noto Sans Sinhala and
Noto Sans Tamil share Noto's design, so the three languages sit together evenly. Sinhala and Tamil use taller line
spacing (1.75). All fonts are self-hosted (SIL Open Font Licence); no Google Fonts requests.

**The one bold element:** the **freshness band** on every food card. It drains from leaf green through turmeric and
king coconut to chilli as expiry nears, pulses gently in the last hour, and the card fades and leaves the feed at
zero (no countdown ever sits at 00:00). The home page hero is a **map of the 25 districts** tinted by food available
right now (drawn from the geoBoundaries data used by the app).

**Layout:** one page-width token (`--page`, 1760 px); feeds gain columns on wide screens instead of stretching; shell
grids use `minmax(0, 1fr)`. Checked with no sideways scroll at 390, 1280, 1536, 1745 and 1920 px in all three
languages and both themes.

**Motion:** only where it carries meaning: the draining band, live stock changes, new requests arriving, count-up on
the impact numbers, the live dot. Everything stops under "reduce motion".

**Words:** plain verbs and sentence case; buttons say exactly what happens ("Request food", "Accept", "Post food");
empty states say what to do next. Sinhala and Tamil follow `docs/glossary.md`.

## Files

- `assets/mockup.css`: tokens and components (Phase 1 moves the tokens into Tailwind v4's `@theme`, same names)
- `assets/mockup.js`: mock-up behaviour only (switches, countdowns, simulated live updates)
- `assets/sri-lanka-districts.svg`: the district map, generated from `spikes/geo/data/`
- `build_mockups.py`: builds the HTML screens from shared parts (`python docs/design/build_mockups.py`)
- `_frame.html`: renders a screen inside a frame of a given width, used to check phone widths with headless Chrome
  (desktop Chrome cannot make its window narrower than about 500 px)
