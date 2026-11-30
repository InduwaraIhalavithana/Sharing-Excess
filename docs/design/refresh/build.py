"""Builds the design-refresh mock-ups (static HTML) from shared parts.

    python docs/design/refresh/build.py      then open docs/design/refresh/index.html

Sample data only. Icons: Lucide (ISC). The hero illustration (assets/hero.svg) is original to this project.
"""

import re
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ICONS = (
    (HERE / "assets" / "icons.svg").read_text(encoding="utf-8").replace("<svg ", '<svg style="display:none" ', 1)
)  # inline sprite: hidden
HERO = (HERE / "assets" / "hero.svg").read_text(encoding="utf-8")
MAP = (HERE.parent / "assets" / "sri-lanka-districts.svg").read_text(encoding="utf-8")


def i(name: str, cls: str = "icon") -> str:
    return f'<svg class="{cls}" aria-hidden="true"><use href="#i-{name}"/></svg>'


# ---------------------------------------------------------------- sample data
ITEMS = [  # emoji, category class, kind, title, district, town, left, total, unit, seconds left, donor, distance
    (
        "🍛",
        "c-meal",
        "food",
        "Rice and curry, 5 curries",
        "Kandy",
        "Peradeniya",
        9,
        12,
        "portions",
        2 * 3600 + 840,
        "Hilltop Guest House",
        "1.2 km",
    ),
    (
        "🍞",
        "c-bake",
        "food",
        "Fresh bread loaves",
        "Kandy",
        "Katugastota",
        14,
        20,
        "loaves",
        7 * 3600,
        "Sunrise Bakery",
        "2.4 km",
    ),
    (
        "📚",
        "c-school",
        "essentials",
        "Exercise books and pens",
        "Kandy",
        "Kandy town",
        30,
        40,
        "sets",
        5 * 86400,
        "Bodhi Book Shop",
        "3.0 km",
    ),
    (
        "🥕",
        "c-veg",
        "food",
        "Vegetable box: beans, carrots, leeks",
        "Matale",
        "Ukuwela",
        6,
        8,
        "kg",
        26 * 3600,
        "Upcountry Farm",
        "11 km",
    ),
    (
        "👕",
        "c-clothes",
        "essentials",
        "Children's clothes, ages 4 to 8",
        "Kandy",
        "Peradeniya",
        18,
        25,
        "pieces",
        9 * 86400,
        "Family Perera",
        "1.5 km",
    ),
    (
        "🍌",
        "c-veg",
        "food",
        "Ripe ambul bananas",
        "Kurunegala",
        "Kurunegala town",
        5,
        6,
        "kg",
        40 * 60 + 12,
        "Green Grocer",
        "38 km",
    ),
    (
        "🥛",
        "c-dairy",
        "food",
        "Curd and treacle pots",
        "Kandy",
        "Kandy town",
        7,
        10,
        "pots",
        5 * 3600,
        "Lake View Hotel",
        "2.9 km",
    ),
    (
        "🍳",
        "c-home",
        "essentials",
        "Kitchen pots and plates",
        "Colombo",
        "Dehiwala",
        4,
        4,
        "sets",
        12 * 86400,
        "Ocean Flats",
        "96 km",
    ),
    (
        "🧃",
        "c-drink",
        "food",
        "King coconuts",
        "Galle",
        "Hikkaduwa",
        12,
        12,
        "pieces",
        30 * 3600,
        "Coral Garden",
        "140 km",
    ),
    (
        "🍼",
        "c-baby",
        "essentials",
        "Baby nappies, sealed packs",
        "Gampaha",
        "Negombo",
        6,
        8,
        "packs",
        20 * 86400,
        "Lagoon Pharmacy",
        "80 km",
    ),
    (
        "🌾",
        "c-rice",
        "food",
        "Red rice, 5 kg bags",
        "Jaffna",
        "Nallur",
        4,
        6,
        "bags",
        6 * 86400,
        "Nallur Stores",
        "290 km",
    ),
    (
        "🍪",
        "c-pack",
        "food",
        "Biscuits and tea packets",
        "Colombo",
        "Colombo 05",
        24,
        24,
        "packets",
        10 * 86400,
        "Office Pantry",
        "98 km",
    ),
]
CATS_FOOD = [("🍛", "Cooked meals", "c-meal"), ("🌾", "Rice and grains", "c-rice"), ("🥕", "Vegetables and fruit", "c-veg"),
             ("🍞", "Bakery", "c-bake"), ("🥛", "Dairy and eggs", "c-dairy"), ("🍪", "Packaged food", "c-pack"),
             ("🧃", "Drinks", "c-drink")]  # fmt: skip
CATS_ESS = [("👕", "Clothes", "c-clothes"), ("📚", "School supplies", "c-school"), ("🍳", "Household items", "c-home"),
            ("🍼", "Baby and hygiene", "c-baby")]  # fmt: skip
PROVINCE = {
    "w": "colombo gampaha kalutara", "c": "kandy matale nuwara-eliya", "s": "galle matara hambantota",
    "n": "jaffna kilinochchi mannar vavuniya mullaitivu", "e": "trincomalee batticaloa ampara",
    "nw": "kurunegala puttalam", "nc": "anuradhapura polonnaruwa", "u": "badulla monaragala", "sb": "ratnapura kegalle",
}  # fmt: skip
PIN = {
    "kandy": 9,
    "colombo": 6,
    "gampaha": 4,
    "galle": 3,
    "matale": 2,
    "jaffna": 2,
    "kurunegala": 2,
    "nuwara-eliya": 1,
    "batticaloa": 1,
}


def fmt_left(s: int) -> str:
    if s >= 86400:
        return f"{s // 86400} days"
    h, m = divmod(s // 60, 60)
    return f"{h}h {m}m" if h else f"{m}m"


def card(it, n: int = 0) -> str:
    emo, c, kind, title, dist, town, left, total, unit, secs, donor, km = it
    soon = secs < 3 * 3600
    pat = (emo + " ") * 40
    left_html = (
        f'<span class="soon">{i("timer")}<span data-left="{secs}">{fmt_left(secs)}</span></span>'
        if soon
        else f'<span class="muted">{i("clock")} {fmt_left(secs)}</span>'
    )
    tag = (
        '<span class="chip" style="--c:var(--leaf)">' + i("map-pin") + " Your district</span>"
        if dist == "Kandy"
        else f'<span class="chip">{km}</span>'
    )
    return f"""<a class="card {c}" href="listing.html" data-kind-of="{kind}">
  <div class="card__pic"><div class="pat" aria-hidden="true">{pat}</div><span class="emoji" aria-hidden="true">{emo}</span>
    <div class="card__tags">{tag}{'<span class="chip chip--solid" style="--c:var(--indigo)">Essentials</span>' if kind == "essentials" else ""}</div></div>
  <div class="card__body"><h3>{escape(title)}</h3>
    <p class="where">{i("map-pin")} {town}, {dist}</p>
    <div class="meter"><b style="--w:{round(100 * left / total)}%"></b></div>
    <p class="left"><span>{left} of {total} {unit} left</span>{left_html}</p>
    <p class="donor"><span class="av">{donor[0]}</span>{escape(donor)} <span class="stars">★ 4.{8 - n % 3}</span></p></div>
</a>"""


def sri_lanka_map() -> str:
    svg = MAP
    for prov, names in PROVINCE.items():
        for d in names.split():
            svg = svg.replace(
                f'class="district" data-district="{d}"', f'class="district pv-{prov}" data-district="{d}"'
            )
    pins = []
    for d, count in PIN.items():
        m = re.search(rf'data-district="{d}" d="([^"]+)"', svg)
        nums = [float(x) for x in re.findall(r"-?\d+\.?\d*", m.group(1))]
        xs, ys = nums[0::2], nums[1::2]
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        r = 11 + count
        pins.append(
            f'<g class="pin"><circle class="halo" cx="{cx:.0f}" cy="{cy:.0f}" r="{r}"/><circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r}"/>'
            f'<text x="{cx:.0f}" y="{cy:.0f}">{count}</text></g>'
        )
    return svg.replace("</svg>", "".join(pins) + "</svg>")


PAGES = [  # file, title, body class, nav key, role (dashboards)
    ("home.html", "Home", "p-home", "home", None),
    ("find.html", "Find food and essentials", "p-find", "find", None),
    ("listing.html", "A listing", "p-find", "find", None),
    ("events.html", "Events", "p-events", "events", None),
    ("ngos.html", "NGOs", "p-ngos", "ngos", None),
    ("about.html", "About", "p-about", "about", None),
    ("donor.html", "Donor dashboard", "p-donor", None, "Hilltop Guest House"),
    ("recipient.html", "Recipient dashboard", "p-recipient", None, "Nimali Perera"),
    ("ngo.html", "NGO dashboard", "p-ngo", None, "Hill Country Food Bank"),
    ("admin.html", "Admin", "p-admin", None, "Admin"),
]
NAV = [("home", "home.html", "house", "Home"), ("find", "find.html", "search", "Find"), ("events", "events.html", "calendar-heart", "Events"),
       ("ngos", "ngos.html", "users", "NGOs"), ("about", "about.html", "info", "About")]  # fmt: skip


def header(nav_key, who) -> str:
    links = "".join(
        f'<a href="{href}"{" aria-current=page" if key == nav_key else ""}>{i(ic)}<span>{label}</span></a>'
        for key, href, ic, label in NAV
    )
    right = (
        f'<button class="iconbtn" aria-label="Notifications, 3 unread">{i("bell")}<span class="dot">3</span></button><span class="me" title="{who}">{who[0]}</span>'
        if who
        else '<a class="btn btn--ghost btn--sm" href="recipient.html">'
        + i("log-in")
        + ' Sign in</a><a class="btn btn--mango btn--sm" href="donor.html">'
        + i("user-plus")
        + " Join</a>"
    )
    return f"""<header class="top"><div class="wrap top__in">
  <a class="brand" href="home.html" aria-label="Sharing Excess, home"><img class="brand__mark" src="assets/logo-mark.png" alt="" width="100" height="34"><span class="brand__name">Sharing <b>Excess</b></span></a>
  <nav class="nav" aria-label="Main">{links}</nav>
  <div class="tools">
    <div class="seg lang" aria-label="Language"><a aria-pressed="true" href="#">EN</a><a href="#">සිං</a><a href="#">தமி</a></div>
    <div class="seg" aria-label="Theme"><button data-set-theme="light" aria-label="Light">{i("sun")}</button><button data-set-theme="dark" aria-label="Dark">{i("moon")}</button></div>
    {right}
    <button class="iconbtn menu-toggle" aria-label="Menu">{i("menu")}</button>
  </div></div></header>"""


TABBAR = f"""<nav class="tabbar" aria-label="Quick">
<a href="home.html">{i("house")}Home</a><a href="find.html">{i("search")}Find</a>
<a href="donor.html" aria-label="Share something"><span class="plus">{i("plus")}</span></a>
<a href="events.html">{i("calendar-heart")}Events</a><a href="recipient.html">{i("circle-user")}Me</a></nav>"""

FOOTER = f"""<footer class="foot"><svg class="wave" viewBox="0 0 1440 70" preserveAspectRatio="none" aria-hidden="true"><path d="M0 40 C 240 80 480 0 720 30 C 960 60 1200 10 1440 40 V70 H0Z" fill="currentColor"/></svg>
<div class="wrap foot__in">
  <div><a class="brand" href="home.html" aria-label="Sharing Excess, home"><img class="brand__mark" src="assets/logo-mark.png" alt="" width="100" height="34"><span class="brand__name">Sharing <b>Excess</b></span></a>
    <p>Food and essentials for people who need them most. Free, always: no money changes hands.</p></div>
  <nav aria-label="Footer"><a href="find.html">{i("search")}Find</a><a href="events.html">{i("calendar-heart")}Events</a><a href="ngos.html">{i("users")}NGOs</a>
    <a href="about.html">{i("info")}About</a><a href="#">{i("mail")}Contact</a><a href="#">{i("shield-check")}Privacy</a><a href="#">{i("flag")}Terms</a></nav>
  <div class="stack" style="justify-items:end"><div class="seg"><a aria-pressed="true" href="#">EN</a><a href="#">සිං</a><a href="#">தமி</a></div>
    <div class="seg"><button aria-pressed="false">{i("wifi-off")} Low data</button><button aria-pressed="false">{i("plus")} Install</button></div></div>
</div>
<div class="wrap foot__base"><span>© 2026 Sharing Excess · Made in Sri Lanka</span><span>Map: geoBoundaries, © OpenStreetMap</span></div></footer>"""

WAVE = '<svg class="wave" viewBox="0 0 1440 70" preserveAspectRatio="none" aria-hidden="true"><path d="M0 30 C 240 70 480 0 720 26 C 960 52 1200 6 1440 34 V70 H0Z" fill="currentColor"/></svg>'


def pattern(emojis: str) -> str:
    texts = "".join(
        f"<text x='{x}' y='{y}' font-size='26'>{e}</text>"
        for (x, y), e in zip([(8, 34), (64, 70), (20, 108), (78, 116)], emojis)
    )
    return f"--pattern:url(&quot;data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' width='120' height='120'>{texts}</svg>&quot;)"


def page_hero(title, lede, icon, emojis, extra="") -> str:
    return f"""<section class="hero" style="{pattern(emojis)}"><div class="wrap stack">
  <div class="row"><span class="hero__icon" data-reveal="zoom">{i(icon)}</span></div>
  <h1 data-reveal>{title}</h1><p class="lede" data-reveal style="--d:.08s">{lede}</p>{extra}</div></section>{WAVE}"""


# ---------------------------------------------------------------- pages
def home() -> str:
    tiles_f = "".join(
        f'<a class="tile {c}" href="find.html"><span class="emoji">{e}</span><b>{n}</b><small>{3 + k * 2} now</small></a>'
        for k, (e, n, c) in enumerate(CATS_FOOD)
    )
    tiles_e = "".join(
        f'<a class="tile {c}" href="find.html"><span class="emoji">{e}</span><b>{n}</b><small>{2 + k} now</small></a>'
        for k, (e, n, c) in enumerate(CATS_ESS)
    )
    feed = "".join(
        f'<a href="listing.html" class="{it[1]}"><span class="em">{it[0]}</span><span><b>{escape(it[3])}</b><small>{it[5]}, {it[4]}</small></span><time>{m} min ago</time></a>'
        for it, m in zip(ITEMS[:5], [2, 6, 11, 18, 25])
    )
    ticker_items = "".join(f"<span>{it[0]} {escape(it[3])} <em>· {it[5]}</em></span>" for it in ITEMS) * 2
    return f"""
<section class="home-hero"><div class="wrap home-hero__grid">
  <div>
    <p class="mission" data-reveal><i>{i("earth")}</i> Fighting world hunger and poverty</p>
    <h1 data-reveal style="--d:.05s">Share food and essentials.<span>Fight hunger and poverty.</span></h1>
    <p class="lede" data-reveal style="--d:.12s">Give what you can spare to the people who need it most, close to home. No money involved, ever.</p>
    <div class="cta" data-reveal style="--d:.2s"><a class="btn btn--lg" href="find.html">{i("search")} Find food & essentials</a>
      <a class="btn btn--lg btn--mango" href="donor.html">{i("hand-heart")} Share something</a></div>
  </div>
  <div class="art" data-reveal="zoom">{HERO}
    <div class="float-badge fb1" style="--c:var(--leaf)"><i>{i("sparkles")}</i><span><span data-count="34">34</span> shared now<small>across 9 districts</small></span></div>
    <div class="float-badge fb2" style="--c:var(--mango)"><i>{i("map-pin")}</i><span>Nearest first<small>your district, then next door</small></span></div>
    <div class="float-badge fb3" style="--c:var(--leaf)"><i>{i("hand-coins")}</i><span>100% free<small>no money involved</small></span></div>
  </div></div></section>
<div class="ticker" aria-label="Just shared"><div class="ticker__track">{ticker_items}</div></div>

<section class="band"><div class="wrap"><div class="stats" data-stagger>
  <div class="stat" style="--c:var(--mango)"><i>{i("utensils")}</i><div><b data-count="12480">12,480</b><span>meals shared</span></div></div>
  <div class="stat" style="--c:var(--leaf)"><i>{i("scale")}</i><div><b data-count="2140">2,140</b><span>families helped</span></div></div>
  <div class="stat" style="--c:var(--indigo)"><i>{i("backpack")}</i><div><b data-count="860">860</b><span>essentials passed on</span></div></div>
  <div class="stat" style="--c:var(--turmeric)"><i>{i("hand-coins")}</i><div><b>Rs 0</b><span>money changes hands</span></div></div>
</div></div></section>

<section class="band band--alt"><div class="wrap">
  <div class="head" data-reveal><div><p class="kicker">{i("sparkles")} What people share</p><h2>Something for every table</h2></div><a class="btn btn--ghost" href="find.html">See everything {i("arrow-right")}</a></div>
  <p class="tiles-label" data-reveal>{i("soup")} Food</p><div class="tiles" data-stagger>{tiles_f}</div>
  <p class="tiles-label" data-reveal>{i("gift")} Essentials</p><div class="tiles" data-stagger>{tiles_e}</div>
</div></section>

<section class="band"><div class="wrap">
  <div class="head" data-reveal><div><p class="kicker">{i("handshake")} How it works</p><h2>Three steps. No money.</h2></div></div>
  <div class="steps" data-stagger>
    <div class="step" style="--c:var(--mango)"><i>{i("camera")}</i><h3>Post it</h3><p>A photo, how much, until when.</p></div>
    <div class="step" style="--c:var(--leaf)"><i>{i("hand-platter")}</i><h3>Ask for it</h3><p>It's held for you at once.</p></div>
    <div class="step" style="--c:var(--lotus)"><i>{i("heart-handshake")}</i><h3>Pass it on</h3><p>Meet, hand over, say thanks.</p></div>
  </div></div></section>

<section class="band band--alt"><div class="wrap">
  <div class="head" data-reveal><div><p class="kicker">{i("map")} Across the island</p><h2>Shared near you, right now</h2></div><a class="btn btn--ghost" href="find.html">{i("map")} Open the map</a></div>
  <div class="mapbox"><div class="map" data-reveal="left">{sri_lanka_map()}
      <div class="legend"><span><b class="pin-dot"></b>Things to share now</span><span><b style="background:linear-gradient(90deg,#7DB43A,#FFD84A,#F4A64A,#D98A3A)"></b>Provinces</span></div></div>
    <div class="feed" data-stagger>{feed}<a class="btn" href="find.html" style="justify-content:center">{i("search")} See all 34</a></div></div>
</div></section>

<section class="band"><div class="wrap">
  <div class="head" data-reveal><div><p class="kicker">{i("users")} Join in</p><h2>Which one are you?</h2></div></div>
  <div class="roles" data-stagger>
    <a class="role" href="donor.html" style="--c:var(--mango)">{i("hand-heart", "big")}<div><h3>I can give</h3><p>Food, clothes, books, things for home.</p></div><span class="go">Share {i("arrow-right")}</span></a>
    <a class="role" href="recipient.html" style="--c:var(--leaf)">{i("hand-platter", "big")}<div><h3>I need help</h3><p>Free, near you, no questions about money.</p></div><span class="go">Find {i("arrow-right")}</span></a>
    <a class="role" href="ngo.html" style="--c:var(--lagoon)">{i("building-2", "big")}<div><h3>We're an NGO</h3><p>Drives, volunteers, reaching more people.</p></div><span class="go">Register {i("arrow-right")}</span></a>
  </div></div></section>"""


def find() -> str:
    chips = (
        '<button class="chip" aria-pressed="true">'
        + i("sparkles")
        + " All</button>"
        + "".join(f'<button class="chip {c}" aria-pressed="false">{e} {n}</button>' for e, n, c in CATS_FOOD + CATS_ESS)
    )
    tabs = f"""<div class="tabs" data-choice><button aria-pressed="true" data-kind="all">{i("sparkles")} Everything</button>
      <button aria-pressed="false" data-kind="food">{i("soup")} Food</button><button aria-pressed="false" data-kind="essentials">{i("gift")} Essentials</button></div>"""
    search = f"""<form class="search" onsubmit="return false"><label>{i("search")}<input placeholder="Rice, bread, school books…" aria-label="Search"></label>
      <button class="btn" type="button">{i("map-pin")} Near me</button></form>"""
    return (
        page_hero(
            "Find food & essentials",
            "Free food and essentials. Your district first.",
            "search",
            "🍛🥕📚🍞",
            tabs + search,
        )
        + f"""
<section class="wrap" style="padding-bottom:40px">
  <div class="chips" data-choice>{chips}</div>
  <div class="toolbar"><p class="muted"><b style="color:var(--ink)">34 things</b> near Kandy · sorted by distance</p>
    <div class="seg"><button aria-pressed="true">{i("list")} List</button><button aria-pressed="false">{i("map")} Map</button></div></div>
  <div class="grid" data-stagger>{"".join(card(it, n) for n, it in enumerate(ITEMS))}</div>
</section>"""
    )


def listing() -> str:
    it = ITEMS[0]
    return f"""<section class="band" style="padding-top:28px"><div class="wrap">
  <p class="row muted" data-reveal style="margin-bottom:14px"><a href="find.html">{i("arrow-left")} Back to find</a></p>
  <div class="detail">
    <div class="stack">
      <div class="gallery {it[1]}" data-reveal="zoom"><span class="emoji">{it[0]}</span>
        <div class="card__tags"><span class="chip">{i("soup")} Cooked meals</span><span class="chip">{i("truck")} Pickup</span></div></div>
      <h1 data-reveal style="font-size:clamp(1.8rem,3vw,2.6rem)">{it[3]}</h1>
      <p class="where" data-reveal>{i("map-pin")} Peradeniya, Kandy · 1.2 km away</p>
      <div class="facts" data-stagger>
        <div class="fact" style="--c:var(--mango)"><i>{i("clock")}</i><b>Cooked 12:30</b><small>today</small></div>
        <div class="fact" style="--c:var(--leaf)"><i>{i("package")}</i><b>Lunch boxes</b><small>packed</small></div>
        <div class="fact" style="--c:var(--lotus)"><i>{i("shield-check")}</i><b>Checked</b><small>safe to eat</small></div></div>
      <div class="box" data-reveal><div class="row"><span class="av av--lg" style="--c:var(--mango)">H</span>
        <div><b>Hilltop Guest House</b><p class="muted">★ 4.9 · 38 handovers · Donor since 2025</p></div>
        <a class="btn btn--ghost btn--sm" style="margin-left:auto" href="#">{i("circle-user")} Profile</a></div></div>
    </div>
    <aside class="panel panel--sticky" data-reveal="right">
      <div class="bigleft"><b>9</b><span class="muted">of 12 portions left</span></div>
      <div class="meter in"><b style="--w:75%"></b></div>
      <div class="count"><span>2<small>hours</small></span><span>14<small>minutes</small></span><span>36<small>seconds</small></span></div>
      <p><b>How many do you need?</b></p>
      <div class="qty" data-qty="9"><button data-step="-1" aria-label="Fewer">−</button><output>2</output><button data-step="1" aria-label="More">+</button></div>
      <button class="btn btn--lg" style="justify-content:center">{i("hand-platter")} Ask for 2 portions</button>
      <p class="privacy-note">{i("shield-check")} Address and phone appear once the donor accepts.</p>
    </aside>
  </div></div></section>"""


def events() -> str:
    evs = [("12", "DEC", "Vesak dansala volunteers", "Kandy", "c-pack", 34, 60), ("15", "DEC", "School pack drive", "Colombo", "c-school", 12, 40),
           ("21", "DEC", "Community rice distribution", "Jaffna", "c-rice", 50, 80), ("28", "DEC", "Clothes swap for families", "Galle", "c-clothes", 9, 30)]  # fmt: skip
    cards = "".join(
        f"""<a class="ev {c}" href="#"><div class="ev__date"><b>{d}</b><small>{m}</small></div><div class="ev__body"><h3>{t}</h3>
        <p class="where">{i("map-pin")} {w} · {i("clock")} 9:00</p><div class="meter"><b style="--w:{round(100 * j / cap)}%"></b></div>
        <div class="row spread"><span class="spots"><span class="av">A</span><span class="av" style="--c:var(--leaf)">K</span><span class="av" style="--c:var(--lagoon)">S</span></span><b>{j} of {cap} joined</b></div></div></a>"""
        for d, m, t, w, c, j, cap in evs
    )
    chips = "".join(
        f'<button class="chip" aria-pressed="{str(k == 0).lower()}">{e} {n}</button>'
        for k, (e, n) in enumerate(
            [("✨", "All"), ("🍲", "Food drives"), ("🙌", "Volunteering"), ("📦", "Distributions"), ("🎓", "Workshops")]
        )
    )
    lanterns = '<div class="lanterns" aria-hidden="true"><span></span><span></span><span></span></div>'
    return (
        page_hero("Events", "Food drives and volunteer days near you.", "calendar-heart", "🏮🙌🍲🎉", lanterns).replace(
            '<div class="wrap stack">', '<div class="wrap stack" style="position:relative">', 1
        )
        + f"""
<section class="wrap" style="padding-bottom:40px"><div class="chips" data-choice>{chips}</div>
<div class="grid" style="grid-template-columns:repeat(auto-fill,minmax(min(100%,360px),1fr));margin-top:16px" data-stagger>{cards}</div></section>"""
    )


def ngos() -> str:
    orgs = [("Hill Country Food Bank", "Kandy", "var(--lagoon)", "🏔️"), ("Coastal Hands", "Galle", "var(--sky)", "🌊"), ("Nallur Care", "Jaffna", "var(--lotus)", "🌺"),
            ("Lanka Meals", "Colombo", "var(--mango)", "🍲"), ("Dry Zone Aid", "Anuradhapura", "var(--chilli)", "☀️"), ("Tea Estate Families", "Nuwara Eliya", "var(--leaf)", "🍃")]  # fmt: skip
    cards = "".join(
        f"""<a class="value" href="#" style="--c:{c};text-decoration:none"><i style="font-size:1.9rem">{e}</i><h3>{n}</h3>
        <p class="where">{i("map-pin")} {d}</p><div class="row"><span class="chip">{i("calendar-heart")} {k + 2} events</span><span class="chip" style="--c:var(--mango)">{i("utensils")} {120 + k * 37} meals</span></div></a>"""
        for k, (n, d, c, e) in enumerate(orgs)
    )
    return (
        page_hero("NGOs", "Approved groups fighting hunger and poverty.", "users", "🤝🏔️🌊🍲")
        + f"""
<section class="wrap" style="padding-bottom:40px"><div class="values" style="grid-template-columns:repeat(auto-fill,minmax(min(100%,260px),1fr))" data-stagger>{cards}</div></section>"""
    )


def about() -> str:
    return f"""<section class="home-hero"><div class="wrap home-hero__grid">
  <div><p class="mission" data-reveal><i>{i("earth")}</i> Fighting world hunger and poverty</p>
    <h1 data-reveal>No one should go without <span>food or the basics.</span></h1>
    <p class="lede" data-reveal>We connect people who can give with people who need it most. Free, nearby, person to person.</p></div>
  <div class="art" data-reveal="zoom" style="max-width:440px;justify-self:center">{HERO}</div></div></section>
<section class="band band--alt"><div class="wrap"><div class="stats" data-stagger>
  <div class="stat" style="--c:var(--chilli)"><i>{i("earth")}</i><div><b>1 in 11</b><span>people face hunger (UN, 2024)</span></div></div>
  <div class="stat" style="--c:var(--mango)"><i>{i("utensils")}</i><div><b data-count="12480">12,480</b><span>meals shared here</span></div></div>
  <div class="stat" style="--c:var(--leaf)"><i>{i("map-pin")}</i><div><b>25</b><span>districts covered</span></div></div>
  <div class="stat" style="--c:var(--indigo)"><i>{i("hand-coins")}</i><div><b>Rs 0</b><span>no money, ever</span></div></div></div></div></section>
<section class="band"><div class="wrap">
  <div class="head" data-reveal><div><p class="kicker">{i("heart")} What we stand for</p><h2>Four promises</h2></div></div>
  <div class="values" data-stagger>
    <div class="value" style="--c:var(--mango)"><i>{i("map-pin")}</i><h3>Nearest first</h3><p>Less travel, fresher food.</p></div>
    <div class="value" style="--c:var(--leaf)"><i>{i("hand-platter")}</i><h3>Fair for all</h3><p>Held the moment you ask.</p></div>
    <div class="value" style="--c:var(--turmeric)"><i>{i("hand-coins")}</i><h3>Free</h3><p>No money involved, ever.</p></div>
    <div class="value" style="--c:var(--indigo)"><i>{i("languages")}</i><h3>For everyone</h3><p>English, සිංහල, தமிழ்.</p></div></div></div></section>
<section class="band band--alt"><div class="wrap row spread" data-reveal>
  <p class="quote">“Hunger and poverty shrink when neighbours share.”</p>
  <div class="row"><span class="av av--lg" style="--c:var(--leaf)">I</span><div><b>Induwara Ihalavithana</b><p class="muted">Built it, in Sri Lanka</p></div></div></div></section>"""


def dash(role: str, who: str) -> str:
    cfg = {
        "donor": (
            "Donor",
            "hand-heart",
            "🍛🍞🥕📚",
            [
                ("utensils", 412, "meals shared"),
                ("inbox", 3, "requests waiting"),
                ("package", 4, "items live"),
                ("star", "4.9", "rating"),
            ],
        ),
        "recipient": (
            "Recipient",
            "hand-platter",
            "🧺🍌🍞🥛",
            [
                ("hand-platter", 2, "requests open"),
                ("utensils", 26, "meals received"),
                ("bell", 5, "alerts today"),
                ("star", "5.0", "rating"),
            ],
        ),
        "ngo": (
            "Approved NGO",
            "building-2",
            "🤝🍲📦🙌",
            [
                ("calendar-heart", 3, "upcoming events"),
                ("users", 86, "volunteers joined"),
                ("utensils", 640, "meals moved"),
                ("star", "4.8", "rating"),
            ],
        ),
        "admin": (
            "Admin",
            "shield-check",
            "🛡️📊🤝🌏",
            [
                ("users", 214, "members"),
                ("package", 34, "items live"),
                ("flag", 2, "open reports"),
                ("building-2", 1, "NGO waiting"),
            ],
        ),
    }[role]
    label, icon, emo, stats = cfg
    stat_html = "".join(f"<div><b>{v}</b><span>{i(ic)} {t}</span></div>" for ic, v, t in stats)
    hero = f"""<section class="hero dash-hero" style="{pattern(emo)}"><div class="wrap">
  <div class="who" data-reveal><span class="av av--lg">{who[0]}</span><div><span class="role-tag">{i(icon)} {label}</span><h1 style="font-size:clamp(1.7rem,3vw,2.4rem);margin-top:6px">Hello, {who.split()[0] if role in ("recipient", "admin") else who} 👋</h1></div></div>
  <div class="dash-stats" data-stagger>{stat_html}</div></div></section>{WAVE}"""
    side_links = "".join(
        f'<a href="#">{i(ic)} {t}</a>'
        for ic, t in [
            ("bell", "Notifications"),
            ("inbox", "Requests"),
            ("sliders-horizontal", "Settings and alerts"),
            ("message-circle", "Feedback"),
            ("circle-user", "My public profile"),
        ]
    )
    if role == "donor":
        main = f"""<div class="box" data-reveal><div class="row spread"><h2>{i("inbox")} Waiting for you</h2><span class="chip" style="--c:var(--chilli)">3 new</span></div>
          {"".join(f'<div class="req"><span class="av" style="--c:{c}">{n[0]}</span><div class="grow"><b>{n}</b> asks for {q}<small>{t} · “{msg}”</small></div><button class="btn btn--sm">{i("circle-check")} Accept</button><button class="btn btn--ghost btn--sm">{i("x")}</button></div>' for n, q, t, msg, c in [("Nimali Perera", "2 portions", "Rice and curry", "For my two kids, thank you!", "var(--leaf)"), ("Hill Country Food Bank", "6 portions", "Rice and curry", "For the evening kitchen", "var(--lagoon)"), ("Kasun Silva", "3 loaves", "Fresh bread", "Can pick up at 5", "var(--indigo)")])}</div>
        <div class="head" data-reveal style="margin:28px 0 14px"><h2>Your items</h2><a class="btn btn--mango" href="#">{i("plus")} Share more</a></div>
        <div class="grid" data-stagger>{card(ITEMS[0])}{card(ITEMS[1], 1)}{card(ITEMS[4], 2)}</div>"""
        side = f"""<div class="box" data-reveal><h2>{i("award")} Your impact</h2>
          <svg class="ring" viewBox="0 0 150 150"><defs><linearGradient id="ringgrad"><stop offset="0" stop-color="#3F7A0E"/><stop offset="1" stop-color="#F2C200"/></linearGradient></defs><circle class="bg" cx="75" cy="75" r="60"/><circle class="fg" cx="75" cy="75" r="60" style="--v:310"/><text x="75" y="84">412</text></svg>
          <p class="muted" style="text-align:center">meals shared · 82% to your 500 goal</p>
          <div class="badges"><span class="badge c-meal" title="First share">🌱</span><span class="badge c-veg" title="100 meals">🍛</span><span class="badge c-pack" title="Five-star">⭐</span><span class="badge off c-school">🎓</span><span class="badge off c-home">🏆</span></div></div>"""
    elif role == "recipient":
        main = f"""<div class="box" data-reveal><h2>{i("hand-platter")} Your requests</h2>
          {"".join(f'<div class="req" style="display:block"><div class="row"><span class="av" style="--c:var(--mango)">{e}</span><div class="grow"><b>{t}</b><small>{d}</small></div><span class="chip" style="--c:{cc}">{s}</span></div><div class="timeline">{tl}</div><div class="tl-labels"><span>Asked</span><span>Accepted</span><span>Collected</span><span>Done</span></div></div>' for e, t, d, s, cc, tl in [("🍛", "2 portions of rice and curry", "Hilltop Guest House · pick up by 6 pm", "Accepted", "var(--leaf)", '<span class="done"></span><span class="now"></span><span></span>'), ("📚", "Exercise books and pens", "Bodhi Book Shop · asked 10 min ago", "Waiting", "var(--turmeric)", '<span class="now"></span><span></span><span></span>')])}</div>
        <div class="head" data-reveal style="margin:28px 0 14px"><h2>Near you now</h2><a class="btn" href="find.html">{i("search")} Find more</a></div>
        <div class="grid" data-stagger>{card(ITEMS[1], 1)}{card(ITEMS[4], 2)}{card(ITEMS[6], 3)}</div>"""
        side = f"""<div class="box" data-reveal><h2>{i("bell")} Alerts</h2><p class="muted">Tell me about:</p>
          <div class="row">{"".join(f'<span class="chip {c}">{e} {n}</span>' for e, n, c in [("🍛", "Cooked meals", "c-meal"), ("📚", "School supplies", "c-school"), ("🍞", "Bakery", "c-bake")])}</div>
          <p class="chip" style="--c:var(--lagoon)">{i("map-pin")} Kandy + next door</p></div>"""
    elif role == "ngo":
        main = f"""<div class="head" data-reveal style="margin-bottom:14px"><h2>Your events</h2><a class="btn btn--lagoon" href="#">{i("plus")} New event</a></div>
          <div class="grid" style="grid-template-columns:repeat(auto-fill,minmax(min(100%,330px),1fr))" data-stagger>
          <a class="ev c-pack" href="#"><div class="ev__date"><b>12</b><small>DEC</small></div><div class="ev__body"><h3>Vesak dansala volunteers</h3><div class="meter"><b style="--w:57%"></b></div><b>34 of 60 joined</b></div></a>
          <a class="ev c-rice" href="#"><div class="ev__date"><b>21</b><small>DEC</small></div><div class="ev__body"><h3>Rice distribution</h3><div class="meter"><b style="--w:62%"></b></div><b>50 of 80 joined</b></div></a></div>
          <div class="head" data-reveal style="margin:28px 0 14px"><h2>Food for your kitchen</h2></div><div class="grid" data-stagger>{card(ITEMS[0])}{card(ITEMS[3], 1)}{card(ITEMS[10], 2)}</div>"""
        side = f"""<div class="box" data-reveal><h2>{i("trending-up")} Volunteers, last 8 weeks</h2>
          <div class="bars">{"".join(f'<span style="--h:{h}%"></span>' for h in [30, 45, 38, 60, 72, 55, 88, 100])}</div></div>"""
    else:
        main = f"""<div class="queue" data-stagger><div class="q" style="--c:var(--indigo)">{i("building-2")}<b>1</b>NGO waiting</div>
          <div class="q" style="--c:var(--chilli)">{i("flag")}<b>2</b>open reports</div><div class="q" style="--c:var(--lagoon)">{i("message-circle")}<b>4</b>feedback to answer</div></div>
          <div class="box" data-reveal style="margin-top:20px"><h2>{i("trending-up")} Shared, last 14 days</h2>
          <div class="bars">{"".join(f'<span style="--h:{h}%"></span>' for h in [20, 35, 30, 50, 44, 62, 58, 70, 66, 80, 74, 92, 85, 100])}</div></div>
          <div class="box" data-reveal style="margin-top:20px"><h2>{i("building-2")} NGO to approve</h2><div class="req"><span class="av" style="--c:var(--lagoon)">D</span><div class="grow"><b>Dry Zone Aid</b><small>Anuradhapura · signed up today</small></div><button class="btn btn--sm">{i("circle-check")} Approve</button><button class="btn btn--ghost btn--sm">Reject</button></div></div>"""
        side = f"""<div class="box" data-reveal><h2>{i("shield-check")} Admin panel</h2><div class="links">{"".join(f'<a href="#">{i(ic)} {t}</a>' for ic, t in [("users", "People"), ("package", "Listings"), ("calendar-heart", "Events"), ("flag", "Reports"), ("eye", "Audit log")])}</div></div>"""
    return (
        hero
        + f"""<section class="wrap" style="padding-bottom:40px"><div class="dash"><div>{main}</div>
  <aside class="stack">{side}<div class="box" data-reveal><h2>{i("circle-user")} Your account</h2><div class="links">{side_links}</div></div></aside></div></section>"""
    )


def index() -> str:
    tiles = "".join(
        f'<a class="role" href="{f}" style="--c:{c};min-height:150px">{i(ic, "big")}<h3>{t}</h3><span class="go">Open {i("arrow-right")}</span></a>'
        for (f, t, *_), c, ic in zip(
            PAGES,
            [
                "var(--mango)",
                "var(--leaf)",
                "var(--leaf)",
                "var(--lotus)",
                "var(--lagoon)",
                "var(--turmeric)",
                "var(--mango)",
                "var(--leaf)",
                "var(--lagoon)",
                "var(--indigo)",
            ],
            [
                "house",
                "search",
                "package",
                "calendar-heart",
                "users",
                "info",
                "hand-heart",
                "hand-platter",
                "building-2",
                "shield-check",
            ],
        )
    )
    return f"""<section class="band"><div class="wrap stack">
  <h1>Design refresh</h1><p class="lede muted">Mock-ups for approval. Switch light and dark at the top right; scroll to see the animations.</p>
  <div class="roles" style="grid-template-columns:repeat(auto-fill,minmax(min(100%,230px),1fr))" data-stagger>{tiles}</div></div></section>"""


def render(fname, title, body_cls, nav_key, who, content) -> None:
    V = int(max((HERE / "assets" / f).stat().st_mtime for f in ("refresh.css", "refresh.js")))  # cache-buster
    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · Sharing Excess</title><link rel="stylesheet" href="assets/refresh.css?v={V}"><script src="assets/refresh.js?v={V}"></script></head>
<body class="{body_cls}">{ICONS}{header(nav_key, who)}<main>{content}</main>{FOOTER}{TABBAR}</body></html>"""
    (HERE / fname).write_text(html, encoding="utf-8")


if __name__ == "__main__":
    makers = {
        "home.html": home,
        "find.html": find,
        "listing.html": listing,
        "events.html": events,
        "ngos.html": ngos,
        "about.html": about,
    }
    for fname, title, cls, nav, who in PAGES:
        content = makers[fname]() if fname in makers else dash(fname.split(".")[0], who)
        render(fname, title, cls, nav, who, content)
    render("index.html", "Design refresh", "p-home", None, None, index())
    print("built", len(PAGES) + 1, "pages in", HERE)
