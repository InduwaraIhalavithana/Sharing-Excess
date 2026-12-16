# Design

The approved design (2026-11-30). The clickable mock-ups were removed on 2026-12-16 once the real pages replaced them;
they stay in git history (before the audit 3 cleanup). The pages themselves are the reference now.

## Direction

- **Mission first.** "Fighting world hunger and poverty": food and everyday essentials, free, nearest first, no money
  involved. Little text, many icons and pictures.
- **One colour family, from the original SE + dragon logo**: leaf green `#62A115`, pistachio `#ACCC6E` and dragon gold
  `#FFD900`, plus a warm orange for giving and one calm blue that marks essentials.
- **Two personalities.** Light is "sunlit harvest": warm cream, green buttons, gold highlights. Dark is "golden night":
  deep night-green, gold buttons, a lantern glow.
- **A character for each page and role**: a coloured band with a wave under the header (green for find and recipients,
  orange for donors and events, gold for NGOs, blue for the admin).
- **The district map stays, in colour**: provinces in the logo family, a pin with a count where there is something to
  share.
- **Motion with a purpose**: sections slide in on scroll, numbers count up, pages fade into each other. All of it is off
  for people who ask for reduced motion.
- **One page width** for every page, so Windows at 100 to 150 % scaling (1920 to 1280 CSS px) uses 90 to 95 % of the
  window.

The tokens and components live in `static/src/app.css`; icons are Lucide (ISC licence) in `static/img/icons.svg`; the
hero illustration is original (`templates/partials/hero_art.html`).

## Files

- `assets/`: the logo cut-out (used by the docs site), fonts and the district map.
- `_frame.html`: opens any page in a frame of a given width (`?w=390&src=...`), for checking phone widths on a desktop
  browser.
