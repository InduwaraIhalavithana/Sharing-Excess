"""Builds the Phase 0 design mock-ups (static HTML) from shared parts.

Run from the repository root:  python docs/design/build_mockups.py
Open docs/design/index.html in a browser. Phase 1 turns these into Django templates.
"""

from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAP_SVG = (HERE / "assets" / "sri-lanka-districts.svg").read_text(encoding="utf-8")

PAGES = [
    ("index.html", "Screens", None),
    ("style-guide.html", "Style guide", None),
    ("home.html", "Home", "home"),
    ("find-food.html", "Find food", "find"),
    ("listing.html", "Listing", "find"),
    ("donor.html", "Donor dashboard", "post"),
]

# Realistic sample data. Minutes until expiry; window = shelf life the freshness band measures against.
FOOD = [
    dict(
        t="Rice and curry, 5 vegetable curries",
        e="🍛",
        bg="#F7D58A",
        q=12,
        u="portions",
        d="Kandy",
        a="Peradeniya",
        km="1.2",
        by="Hilltop Guest House",
        cat="Cooked meals",
        ful="Pickup",
        exp=100,
        win=360,
    ),
    dict(
        t="Kiribath and lunu miris from a temple dana",
        e="🍚",
        bg="#F3E7C4",
        q=30,
        u="portions",
        d="Kandy",
        a="Katugastota",
        km="4.8",
        by="Sri Bodhi Temple dana group",
        cat="Cooked meals",
        ful="Pickup",
        exp=42,
        win=240,
    ),
    dict(
        t="Wedding buffet surplus: fried rice, chicken, dhal",
        e="🍲",
        bg="#F6C59A",
        q=60,
        u="portions",
        d="Matale",
        a="Ukuwela",
        km="11",
        by="Green Garden Reception Hall",
        cat="Cooked meals",
        ful="Pickup or delivery",
        exp=150,
        win=300,
    ),
    dict(
        t="Fresh bread loaves and buns",
        e="🍞",
        bg="#EFD3A7",
        q=20,
        u="loaves",
        d="Kandy",
        a="Kandy town",
        km="2.1",
        by="Sunrise Bakery",
        cat="Bakery",
        ful="Pickup",
        exp=340,
        win=720,
    ),
    dict(
        t="Vegetable box: beans, carrots, leeks",
        e="🥬",
        bg="#C9E7B9",
        q=8,
        u="kg",
        d="Nuwara Eliya",
        a="Welimada road",
        km="38",
        by="Upcountry Farm Co-op",
        cat="Vegetables and fruit",
        ful="Delivery",
        exp=1500,
        win=4320,
    ),
    dict(
        t="Ambul bananas",
        e="🍌",
        bg="#F6E58F",
        q=6,
        u="kg",
        d="Kegalle",
        a="Mawanella",
        km="26",
        by="Nimal's grocery",
        cat="Vegetables and fruit",
        ful="Pickup",
        exp=2600,
        win=5760,
    ),
    dict(
        t="Curd pots, sealed",
        e="🥣",
        bg="#E6EEF5",
        q=24,
        u="pieces",
        d="Kurunegala",
        a="Wariyapola",
        km="44",
        by="Lakeside Dairy",
        cat="Dairy and eggs",
        ful="Pickup",
        exp=4100,
        win=10080,
    ),
    dict(
        t="Thosai and sambar",
        e="🥞",
        bg="#F2CF9E",
        q=15,
        u="portions",
        d="Matale",
        a="Dambulla",
        km="57",
        by="Amma's Kitchen",
        cat="Cooked meals",
        ful="Pickup",
        exp=210,
        win=360,
    ),
]
FOOD_BY_DISTRICT = {
    "kandy": 14,
    "matale": 6,
    "colombo": 22,
    "gampaha": 12,
    "kurunegala": 7,
    "nuwara-eliya": 4,
    "kegalle": 5,
    "galle": 9,
    "matara": 3,
    "jaffna": 6,
    "batticaloa": 2,
    "anuradhapura": 4,
    "badulla": 3,
    "ratnapura": 2,
    "kalutara": 5,
    "puttalam": 1,
    "trincomalee": 2,
    "hambantota": 1,
}


def head(title: str) -> str:
    return f"""<!doctype html>
<html lang="en" data-theme="light">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} · Sharing Excess v3 mock-up</title>
<link rel="icon" href="assets/logo.png">
<link rel="stylesheet" href="assets/mockup.css">
<script src="assets/mockup.js"></script>
</head>
<body>
"""


def header(active: str | None) -> str:
    def nav(key, href, i18n, label):
        cur = ' aria-current="page"' if key == active else ""
        return f'<a href="{href}"{cur} data-i18n="{i18n}">{label}</a>'

    return f"""<header class="top"><div class="wrap top__row">
  <a class="brand" href="home.html"><img src="assets/logo.png" alt=""> Sharing Excess</a>
  <nav class="nav" aria-label="Main">
    {nav("find", "find-food.html", "nav_find", "Find food")}
    {nav("events", "#", "nav_events", "Events")}
    {nav("ngos", "#", "nav_ngos", "NGOs")}
    {nav("impact", "#", "nav_impact", "Impact")}
  </nav>
  <div class="top__tools">
    <span class="seg" role="group" aria-label="Language">
      <button type="button" data-lang-btn="en">EN</button><button type="button" data-lang-btn="si" lang="si">සිං</button><button type="button" data-lang-btn="ta" lang="ta">தமி</button>
    </span>
    <span class="seg" role="group" aria-label="Theme">
      <button type="button" data-theme-btn="light">Light</button><button type="button" data-theme-btn="dark">Dark</button>
    </span>
    <a class="btn btn--leaf btn--sm" href="donor.html" data-i18n="nav_post">Post food</a>
  </div>
</div></header>
"""


FOOT = """<footer class="band band--leaf"><div class="wrap row" style="justify-content:space-between">
  <p>Sharing Excess · surplus food, shared nearest first · Sri Lanka</p>
  <p class="mock-note" style="color:#A9C2B3">Mock-up for design approval. Map: geoBoundaries (OpenStreetMap contributors), ODbL 1.0.</p>
</div></footer>
</body></html>
"""


def card(f: dict, extra: str = "") -> str:
    return f"""<article class="food" data-expires-in="{f["exp"]}" data-window="{f["win"]}"{extra}>
  <div class="food__media" style="background:{f["bg"]}">
    <div style="display:grid;place-items:center;height:100%;font-size:4.2rem" aria-hidden="true">{f["e"]}</div>
    <span class="chip chip--outline" style="background:var(--card)">{escape(f["cat"])}</span>
    <span class="food__dist">{f["km"]} km</span>
  </div>
  <div class="food__body">
    <h3 class="food__title"><a href="listing.html" style="text-decoration:none">{escape(f["t"])}</a></h3>
    <p class="food__meta"><span>{escape(f["a"])}, {escape(f["d"])}</span><span>{escape(f["by"])}</span></p>
    <div class="fresh" role="presentation"></div>
    <div class="food__foot">
      <span class="stock"><b class="num">{f["q"]}</b> {f["u"]} <span data-i18n="left">left</span></span>
      <span class="countdown" aria-label="Time until expiry"></span>
    </div>
  </div>
</article>"""


def page_index() -> str:
    items = "".join(f'<li><a href="{f}">{escape(t)}</a></li>' for f, t, _ in PAGES[1:])
    return (
        head("Screens")
        + header(None)
        + f"""<main class="wrap band stack">
<h1>Sharing Excess v3: design mock-ups</h1>
<p class="muted">Phase 0, for approval. Use the language and theme switches at the top of every screen; resize the window to see phone and wide layouts. Countdowns and freshness bands are live; some screens simulate live updates.</p>
<ul class="stack" style="font-size:1.2rem">{items}</ul>
</main>"""
        + FOOT
    )


def page_style() -> str:
    swatches = [
        ("Banana leaf", "--leaf", "Brand, primary actions"),
        ("Leaf ink", "--leaf-deep", "Text, dark bands"),
        ("Paddy", "--paddy", "Page canvas"),
        ("Paddy 2", "--paddy-2", "Alternate bands"),
        ("Card", "--card", "Surfaces"),
        ("Turmeric", "--turmeric", "Warmth, highlights"),
        ("King coconut", "--coconut", "Expires in under 3 h"),
        ("Chilli", "--chilli", "Under 1 h, errors"),
        ("Sky", "--sky", "Information"),
    ]
    sw = "".join(
        f"""<div class="panel" style="padding:12px"><div style="height:64px;border-radius:12px;background:var({v});box-shadow:inset 0 0 0 1px var(--line)"></div>
<p style="margin-top:8px;font-weight:700">{n}</p><p class="muted" style="font-size:var(--t-sm)">{u}<br><code>{v}</code></p></div>"""
        for n, v, u in swatches
    )
    return (
        head("Style guide")
        + header(None)
        + f"""<main>
<section class="band"><div class="wrap stack">
  <h1>Style guide</h1>
  <p class="muted" style="max-width:70ch">Colours come from Sri Lankan food: banana leaf, paddy fields, turmeric, king coconut and chilli. Pages are never plain white; the canvas is a soft paddy green. One element carries the personality: the <b>freshness band</b> on every food card, which drains from leaf green through turmeric to chilli as expiry nears.</p>
</div></section>

<section class="band band--alt"><div class="wrap stack">
  <h2>Colour</h2>
  <div style="display:grid;gap:12px;grid-template-columns:repeat(auto-fill,minmax(160px,1fr))">{sw}</div>
  <p class="muted">Switch to Dark at the top to see the dark palette: deep leaf surfaces, brighter leaf and turmeric. Text contrast is at least 4.5:1 in both.</p>
</div></section>

<section class="band"><div class="wrap split split--detail">
  <div class="stack">
    <h2>Type</h2>
    <p style="font:750 var(--t-3xl)/1.05 var(--font-display);font-stretch:85%">Good food, nearest first.</p>
    <p style="font:700 var(--t-2xl)/1.1 var(--font-display)">Bricolage Grotesque for headlines</p>
    <p style="font-size:var(--t-lg)">Noto Sans for everything else. It shares its design with Noto Sans Sinhala and Noto Sans Tamil, so the three languages sit together evenly.</p>
    <p lang="si" style="font-size:var(--t-lg)">හොඳ ආහාර, ළඟම මුලින්. අතිරික්ත ආහාර බෙදාගන්න.</p>
    <p lang="ta" style="font-size:var(--t-lg)">நல்ல உணவு, அருகிலுள்ளவை முதலில். மிகை உணவைப் பகிரவும்.</p>
    <p class="muted">Scale: 13.6 · 15.3 · 17 (body) · 20 · 25.6 · 33.6 · up to 57.6 px. Sinhala and Tamil get taller line spacing (1.75) so vowel signs never touch.</p>
  </div>
  <div class="stack">
    <h2>Buttons and chips</h2>
    <div class="row"><button class="btn btn--leaf" data-i18n="request">Request food</button><button class="btn btn--turmeric" data-i18n="share">Share surplus food</button><button class="btn btn--ghost">Cancel</button><button class="btn btn--danger">Decline</button></div>
    <div class="row"><span class="chip">Cooked meals</span><span class="chip chip--outline">Pickup</span><span class="chip chip--warm">Approved NGO</span><span class="chip chip--soon">2h 10m</span><span class="chip chip--urgent">38m left</span></div>
    <div class="row"><span class="chip chip--status-pending">Pending</span><span class="chip chip--status-accepted">Accepted</span><span class="chip chip--status-declined">Declined</span></div>
    <h2 style="margin-top:12px">Form</h2>
    <div class="field"><label for="q">Quantity</label><input id="q" class="input" value="12"><span class="hint">How many portions, loaves or kilograms are left.</span></div>
  </div>
</div></section>

<section class="band band--alt"><div class="wrap stack">
  <h2>The freshness band</h2>
  <p class="muted" style="max-width:70ch">Full and green when food is posted; turmeric as time runs down; king-coconut orange under three hours; a slow chilli pulse under one hour. At zero the card fades and leaves the feed, so no countdown ever sits at 00:00.</p>
  <div class="grid-food">
    {card(dict(FOOD[4], exp=1500))}
    {card(dict(FOOD[3], exp=340))}
    {card(dict(FOOD[0], exp=100))}
    {card(dict(FOOD[1], exp=42))}
  </div>
</div></section>

<section class="band"><div class="wrap split split--detail">
  <div class="stack">
    <h2>Request timeline</h2>
    <ol class="timeline panel">
      <li data-done><div><b>Requested 6 portions</b><p class="muted">Held for you at 5:42 pm</p></div></li>
      <li data-done><div><b>Accepted by Hilltop Guest House</b><p class="muted">Address and phone are now visible to you</p></div></li>
      <li data-now><div><b>Pick up before 7:20 pm</b><p class="muted">No. 14, Galaha Road, Peradeniya · 077 123 4567</p></div></li>
      <li><div><b>Completed</b><p class="muted">Then rate each other</p></div></li>
    </ol>
  </div>
  <div class="stack">
    <h2>Empty state and toast</h2>
    <div class="empty"><b>No food within 10 km right now</b><p class="muted">Widen the distance, or get an alert when someone nearby shares food.</p><div class="row"><button class="btn btn--leaf btn--sm">Show 25 km</button><button class="btn btn--ghost btn--sm">Turn on alerts</button></div></div>
    <div class="toast" role="status"><span aria-hidden="true">✓</span><span><b>Held for you.</b> Hilltop Guest House has been told.</span></div>
  </div>
</div></section>
</main>"""
        + FOOT
    )


def page_home() -> str:
    import json

    cards = "".join(card(f) for f in FOOD[:6])
    return (
        head("Home")
        + header("home")
        + f"""<main>
<section class="band"><div class="wrap split split--hero">
  <div class="stack" style="gap:20px">
    <p class="row" style="color:var(--muted);font-weight:600"><span class="live-dot" aria-hidden="true"></span> <span><b class="num" data-count-up="146">146</b> listings shared right now across 18 districts</span></p>
    <h1 data-i18n="hero_title">Good food, nearest first.</h1>
    <p style="font-size:var(--t-lg);max-width:56ch" data-i18n="hero_lead">Restaurants, homes and temples share what they can't use. You see it on the map before it spoils, and it is held for you the moment you ask.</p>
    <div class="row"><a class="btn btn--leaf" href="find-food.html" data-i18n="nav_find">Find food</a><a class="btn btn--turmeric" href="donor.html" data-i18n="share">Share surplus food</a></div>
    <div class="stats" style="margin-top:8px">
      <div class="stat"><span class="stat__num num" data-count-up="18420">18,420</span><span class="muted">meals shared</span></div>
      <div class="stat stat--warm"><span class="stat__num num" data-count-up="7310">7,310</span><span class="muted">kg kept from waste</span></div>
      <div class="stat stat--soon"><span class="stat__num num" data-count-up="64">64</span><span class="muted">approved NGOs</span></div>
    </div>
    <div class="panel stack" style="gap:10px;padding:16px">
      <b class="row"><span class="live-dot" aria-hidden="true"></span> Just shared</b>
      <ul class="ticker">
        <li><span aria-hidden="true">🍛</span><span>40 portions of lamprais, Colombo 05</span><span class="muted">now</span></li>
        <li><span aria-hidden="true">🥥</span><span>12 king coconuts, Negombo</span><span class="muted">3m</span></li>
        <li><span aria-hidden="true">🍞</span><span>Buns and rolls, Kandy town</span><span class="muted">9m</span></li>
      </ul>
    </div>
  </div>
  <div class="panel lk-map" style="padding:20px" data-food-by-district='{json.dumps(FOOD_BY_DISTRICT)}'>
    {MAP_SVG}
    <div class="stack" style="gap:8px;font-size:var(--t-sm)">
      <b>Food available now</b>
      <span class="row"><i style="width:14px;height:14px;border-radius:4px;background:color-mix(in oklab,var(--leaf) 100%,var(--paddy-2))"></i> Most</span>
      <span class="row"><i style="width:14px;height:14px;border-radius:4px;background:color-mix(in oklab,var(--leaf) 30%,var(--paddy-2))"></i> Some</span>
      <span class="row"><i style="width:14px;height:14px;border-radius:4px;background:var(--paddy-2)"></i> None yet</span>
      <span class="row"><i style="width:14px;height:14px;border-radius:4px;box-shadow:inset 0 0 0 2px var(--turmeric)"></i> You (Kandy)</span>
    </div>
  </div>
</div></section>

<section class="band band--alt"><div class="wrap stack">
  <div class="row" style="justify-content:space-between"><h2 data-i18n="nearby">Food near you now</h2><a class="btn btn--ghost btn--sm" href="find-food.html">See all 146</a></div>
  <div class="grid-food">{cards}</div>
</div></section>

<section class="band"><div class="wrap split split--detail">
  <div class="panel stack" style="border-left:6px solid var(--turmeric)">
    <p class="row"><span class="chip chip--warm"><span class="live-dot" aria-hidden="true"></span> <span data-i18n="happening">Happening now</span></span></p>
    <h2>Community kitchen at Kandy Lake</h2>
    <p class="muted">Hill Country Community Kitchen · until 8:00 pm · 23 of 40 volunteers joined</p>
    <div class="row"><button class="btn btn--leaf btn--sm">Join</button><button class="btn btn--ghost btn--sm">Directions</button></div>
  </div>
  <div class="stack">
    <h2>How it works</h2>
    <ol class="timeline">
      <li data-done><div><b>A donor posts food</b><p class="muted">Photo, quantity and when it expires. Takes under a minute.</p></div></li>
      <li data-done><div><b>You request what you need</b><p class="muted">It is held for you at once; nobody else can take it.</p></div></li>
      <li data-done><div><b>The donor accepts</b><p class="muted">Only then do you see the address and phone number.</p></div></li>
      <li data-now><div><b>Pick it up, then rate each other</b><p class="muted">Ratings help reliable people stand out.</p></div></li>
    </ol>
  </div>
</div></section>
</main>"""
        + FOOT
    )


def page_find() -> str:
    cards = "".join(card(f) for f in FOOD)
    return (
        head("Find food")
        + header("find")
        + f"""<main class="band"><div class="wrap split split--rail">
  <aside class="stack" aria-label="Filters">
    <div class="panel stack">
      <h3>Near</h3>
      <div class="field"><label for="where">District or my location</label><select id="where" class="select"><option>My location (Kandy)</option><option>Colombo</option></select></div>
      <div class="field"><label for="dist">Within</label><input id="dist" type="range" min="5" max="100" value="50"><span class="hint">50 km</span></div>
      <h3>Food</h3>
      <div class="row"><span class="chip">Cooked meals</span><span class="chip chip--outline">Bakery</span><span class="chip chip--outline">Vegetables and fruit</span><span class="chip chip--outline">Dairy and eggs</span><span class="chip chip--outline">Packaged</span></div>
      <h3>How</h3>
      <div class="row"><span class="chip">Pickup</span><span class="chip chip--outline">Delivery</span></div>
    </div>
  </aside>

  <section class="stack" aria-label="Results">
    <div class="row" style="justify-content:space-between">
      <h1 style="font-size:var(--t-2xl)">38 listings within 50 km</h1>
      <span class="seg"><button aria-pressed="true">List</button><button>Map</button></span>
    </div>
    <p class="muted">Nearest first, then whatever expires soonest.</p>
    <div class="grid-food">{cards}</div>
  </section>

  <aside class="stack rail-right" aria-label="Live">
    <div class="panel stack">
      <h3 class="row"><span class="live-dot" aria-hidden="true"></span> Just shared</h3>
      <ul class="ticker">
        <li><span aria-hidden="true">🍛</span><span>40 portions of lamprais, Colombo 05</span><span class="muted">now</span></li>
        <li><span aria-hidden="true">🥥</span><span>12 king coconuts, Gampaha</span><span class="muted">3m</span></li>
        <li><span aria-hidden="true">🍞</span><span>Buns and rolls, Kandy town</span><span class="muted">9m</span></li>
        <li><span aria-hidden="true">🥬</span><span>Gotukola bundles, Matale</span><span class="muted">14m</span></li>
      </ul>
    </div>
    <div class="panel stack" style="background:var(--leaf-deep);color:#EAF3E4">
      <h3>Get alerts for food near you</h3>
      <p style="color:#A9C2B3">Choose a distance and the kinds of food you can use. We tell you the moment it is shared.</p>
      <button class="btn btn--turmeric btn--sm">Set up alerts</button>
    </div>
  </aside>
</div></main>"""
        + FOOT
    )


def page_listing() -> str:
    f = FOOD[0]
    return (
        head("Listing")
        + header("find")
        + f"""<main class="band"><div class="wrap split split--detail">
  <section class="stack">
    <div class="food__media" style="background:{f["bg"]};border-radius:var(--r-panel);aspect-ratio:16/9;display:grid;place-items:center;font-size:8rem" aria-hidden="true">{f["e"]}</div>
    <div class="row"><span class="chip">Cooked meals</span><span class="chip chip--outline">Pickup</span><span class="chip chip--outline">Prepared at 4:30 pm</span></div>
    <h1 style="font-size:var(--t-2xl)">{escape(f["t"])}</h1>
    <p class="muted">Peradeniya, Kandy · 1.2 km from you · shared by <a href="#">Hilltop Guest House</a> ★ 4.8 (31)</p>
    <p style="max-width:70ch">Cooked for a tour group that cancelled. Rice, dhal, potato, beans, pumpkin and papadam, packed in lunch boxes. Bring a bag; we can't deliver tonight.</p>
    <p class="muted" style="font-size:var(--t-sm)">The donor confirmed the food is safe to eat and not expired. The exact address and phone number appear only after your request is accepted.</p>
  </section>

  <aside class="stack" data-expires-in="{f["exp"]}" data-window="{f["win"]}">
    <div class="panel stack">
      <p class="stock" style="font-size:1.1rem"><b class="num" style="font-size:2.4rem" data-live-stock>12</b> portions <span data-i18n="left">left</span> <span class="muted">of 20</span></p>
      <div class="fresh" style="height:12px"></div>
      <p class="row" style="justify-content:space-between"><span data-i18n="expires_in">Expires in</span> <span class="countdown" style="font-size:1.3rem"></span></p>
      <div class="field"><label for="want">How many do you need?</label><input id="want" class="input" type="number" value="6" min="1" max="12"><span class="hint">Held for you as soon as you ask. Cancel any time before pickup.</span></div>
      <div class="field"><label for="msg">Message to the donor (optional)</label><textarea id="msg" class="input" rows="2">Feeding 6 at home, can come by 7 pm.</textarea></div>
      <button class="btn btn--leaf" data-i18n="request">Request food</button>
      <p class="mock-note">Live: stock drops here when other people request (simulated every 6 seconds).</p>
    </div>
    <div class="panel stack"><h3>Pickup area</h3><p class="muted">Within about 1 km of Peradeniya junction. The exact point is shared after acceptance.</p></div>
    <button class="btn btn--ghost btn--sm" style="justify-self:start">Report this listing</button>
  </aside>
</div></main>"""
        + FOOT
    )


def page_donor() -> str:
    req = """<li class="panel" style="display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:12px;align-items:center;padding:14px">
  <span style="width:42px;height:42px;border-radius:50%;background:var(--leaf-soft);display:grid;place-items:center;font-weight:800">{i}</span>
  <span><b>{who}</b> asks for <b class="num">{q}</b> of <i>{what}</i><br><span class="muted" style="font-size:var(--t-sm)">{msg}</span></span>
  <span class="row"><button class="btn btn--leaf btn--sm" data-i18n="accept">Accept</button><button class="btn btn--danger btn--sm" data-i18n="decline">Decline</button></span>
</li>"""
    rows = "".join(
        req.format(**r)
        for r in [
            dict(i="KP", who="Kumari P. ★ 4.9", q=6, what="Rice and curry", msg="Feeding 6 at home, can come by 7 pm."),
            dict(
                i="HC",
                who="Hill Country Community Kitchen (NGO)",
                q=20,
                what="Bread loaves",
                msg="For tonight's kitchen at Kandy Lake.",
            ),
        ]
    )
    new = req.format(i="RS", who="Ravi S. ★ 4.6", q=4, what="Rice and curry", msg="Just now · 2.3 km away")
    mine = "".join(card(f) for f in (FOOD[0], FOOD[3]))
    return (
        head("Donor dashboard")
        + header("post")
        + f"""<main>
<section class="band band--alt"><div class="wrap stack">
  <h1 style="font-size:var(--t-2xl)">Good evening, Hilltop Guest House</h1>
  <div class="stats">
    <div class="stat"><span class="stat__num num">2</span><span class="muted">listings live</span></div>
    <div class="stat stat--warm"><span class="stat__num num" data-pending-count>2</span><span class="muted">requests waiting</span></div>
    <div class="stat"><span class="stat__num num">412</span><span class="muted">meals shared so far</span></div>
    <div class="stat stat--soon"><span class="stat__num num">★ 4.8</span><span class="muted">from 31 ratings</span></div>
  </div>
</div></section>
<section class="band"><div class="wrap split split--dash">
  <div class="stack">
    <h2 class="row"><span class="live-dot" aria-hidden="true"></span> Requests waiting for you</h2>
    <ul class="stack" style="list-style:none;margin:0;padding:0" data-live-incoming>{rows}</ul>
    <template id="tpl-incoming">{new}</template>
    <p class="mock-note">Live: a new request arrives after 4 seconds (simulated).</p>
    <h2 style="margin-top:12px">Your listings</h2>
    <div class="grid-food">{mine}</div>
  </div>
  <aside class="stack">
    <div class="panel stack" style="border-top:6px solid var(--turmeric)">
      <h3 data-i18n="share">Share surplus food</h3>
      <div class="field"><label for="t">What is it?</label><input id="t" class="input" placeholder="e.g. Rice and curry, 5 curries"></div>
      <div class="row" style="display:grid;grid-template-columns:1fr 1fr;gap:8px"><div class="field"><label for="n">Quantity</label><input id="n" class="input" value="10"></div><div class="field"><label for="un">Unit</label><select id="un" class="select"><option>portions</option><option>kg</option><option>loaves</option></select></div></div>
      <div class="field"><label for="x">Expires</label><input id="x" class="input" value="Today, 9:00 pm"></div>
      <label class="row" style="font-size:var(--t-sm)"><input type="checkbox"> It is safe to eat and not expired</label>
      <button class="btn btn--leaf">Post food</button>
      <p class="hint">Photos, pickup point and address come next. Address and phone stay private until you accept a request.</p>
    </div>
  </aside>
</div></section>
</main>"""
        + FOOT
    )


BUILDERS = {
    "index.html": page_index,
    "style-guide.html": page_style,
    "home.html": page_home,
    "find-food.html": page_find,
    "listing.html": page_listing,
    "donor.html": page_donor,
}

if __name__ == "__main__":
    for name, build in BUILDERS.items():
        (HERE / name).write_text(build(), encoding="utf-8", newline="\n")
    print("built", ", ".join(BUILDERS))
