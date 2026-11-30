import json

from django import template
from django.templatetags.static import static
from django.utils import timezone
from django.utils.html import escape
from django.utils.safestring import mark_safe
from django.utils.translation import get_language
from django.utils.translation import gettext as _

register = template.Library()


@register.simple_tag(takes_context=True)
def query(context, **changes) -> str:
    """The current query string with some keys replaced (or removed when the value is None or empty).

    {% query page=2 %} keeps the filters and changes the page; {% query view="map" page=None %} drops the page.
    """
    params = context["request"].GET.copy()
    for key, value in changes.items():
        params.pop(key, None)
        if value not in (None, ""):
            params[key] = value
    encoded = params.urlencode()
    return f"?{encoded}" if encoded else "?"


# ---------- Dates and countdowns in all three languages ----------
# Django ships no Sinhala catalogue and an incomplete Tamil one, so day and month names live here.
MONTHS = {
    "en": [
        "January",
        "February",
        "March",
        "April",
        "May",
        "June",
        "July",
        "August",
        "September",
        "October",
        "November",
        "December",
    ],
    "si": [
        "ජනවාරි",
        "පෙබරවාරි",
        "මාර්තු",
        "අප්\u200dරේල්",
        "මැයි",
        "ජූනි",
        "ජූලි",
        "අගෝස්තු",
        "සැප්තැම්බර්",
        "ඔක්තෝබර්",
        "නොවැම්බර්",
        "දෙසැම්බර්",
    ],
    "ta": ["ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்", "ஜூலை", "ஆகஸ்ட்", "செப்டம்பர்", "அக்டோபர்", "நவம்பர்", "டிசம்பர்"],
}
DAYS = {  # Monday first, as datetime.weekday()
    "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
    "si": ["සඳුදා", "අඟහරුවාදා", "බදාදා", "බ්\u200dරහස්පතින්දා", "සිකුරාදා", "සෙනසුරාදා", "ඉරිදා"],
    "ta": ["திங்கள்", "செவ்வாய்", "புதன்", "வியாழன்", "வெள்ளி", "சனி", "ஞாயிறு"],
}
NOON = {"en": ("AM", "PM"), "si": ("පෙ.ව.", "ප.ව."), "ta": ("முற்பகல்", "பிற்பகல்")}


def _lang() -> str:
    lang = (get_language() or "en")[:2]
    return lang if lang in MONTHS else "en"


def _clock(dt, lang: str) -> str:
    hour = dt.hour % 12 or 12
    marker = NOON[lang][dt.hour >= 12]
    return f"{hour}:{dt.minute:02d} {marker}" if lang == "en" else f"{marker} {hour}:{dt.minute:02d}"


@register.filter
def when(value, style: str = "datetime") -> str:
    """Local date text: style is "date" (Saturday 5 December), "datetime" (adds the year and time), "time", "day"
    (5 December), "short" (5 Dec) or "month" (Dec)."""
    if not value:
        return ""
    dt = timezone.localtime(value)
    lang = _lang()
    month, day = MONTHS[lang][dt.month - 1], DAYS[lang][dt.weekday()]
    if style == "time":
        return _clock(dt, lang)
    if style == "month":
        return month[:3] if lang == "en" else month
    if style == "short":
        return f"{dt.day} {month[:3] if lang == 'en' else month}"
    if style == "day":
        return f"{dt.day} {month}"
    if style == "date":
        return f"{day}, {dt.day} {month}" if lang == "en" else f"{month} {dt.day}, {day}"
    return (
        f"{day}, {dt.day} {month} {dt.year} · {_clock(dt, lang)}"
        if lang == "en"
        else f"{dt.year} {month} {dt.day}, {day} · {_clock(dt, lang)}"
    )


def duration_text(seconds: float) -> str:
    """The same compact wording the browser countdown uses (see time_units in base.html)."""
    if seconds <= 0:
        return _("Expired")
    minutes = int(seconds // 60)
    hours, days = minutes // 60, minutes // 1440
    if days >= 1:
        return _("{d}d {h}h").format(d=days, h=hours % 24)
    if hours >= 1:
        return _("{h}h {m}m").format(h=hours, m=f"{minutes % 60:02d}")
    return _("{m}m {s}s").format(m=minutes, s=f"{int(seconds) % 60:02d}")


@register.filter
def left(value) -> str:
    return duration_text((value - timezone.now()).total_seconds()) if value else ""


@register.filter
def ago(value) -> str:
    if not value:
        return ""
    minutes = int((timezone.now() - value).total_seconds() // 60)
    if minutes < 1:
        return _("just now")
    if minutes < 60:
        return _("{m}m ago").format(m=minutes)
    if minutes < 1440:
        return _("{h}h ago").format(h=minutes // 60)
    return _("{d}d ago").format(d=minutes // 1440)


@register.simple_tag
def time_units() -> str:
    """Countdown wording for app.js, as JSON."""
    data = json.dumps(
        {"dh": _("{d}d {h}h"), "hm": _("{h}h {m}m"), "ms": _("{m}m {s}s"), "expired": _("Expired")},
        ensure_ascii=False,
    )
    return mark_safe(data.replace("<", "\\u003c"))  # noqa: S308  our own strings, "<" escaped for <script>


# ---------- Icons ----------
# Lucide icons (ISC licence, static/img/LICENSE-lucide.txt) in one cached sprite file.
@register.simple_tag
def icon(name: str, cls: str = "icon") -> str:
    href = f"{static('img/icons.svg')}#i-{escape(name)}"
    return mark_safe(f'<svg class="{escape(cls)}" aria-hidden="true" focusable="false"><use href="{href}"/></svg>')  # noqa: S308
