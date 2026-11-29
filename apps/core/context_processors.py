from django.conf import settings
from django.http import HttpRequest
from django.urls import translate_url
from django.utils.translation import get_language

from apps.core.views import LOW_DATA_COOKIE, THEME_COOKIE, THEMES

NATIVE_NAMES = {"en": ("EN", "English"), "si": ("සිං", "සිංහල"), "ta": ("தமி", "தமிழ்")}


def ui(request: HttpRequest) -> dict:
    """Theme, language links (keeping the query string) and the CSP nonce for every template."""
    theme = request.COOKIES.get(THEME_COOKIE, "system")
    if theme not in THEMES:
        theme = "system"
    query = request.GET.urlencode()
    current = get_language() or settings.LANGUAGE_CODE
    languages = []
    for code, _name in settings.LANGUAGES:
        url = translate_url(request.get_full_path(), code)
        url = url.split("?", 1)[0] + (f"?{query}" if query else "")
        short, native = NATIVE_NAMES[code]
        languages.append({"code": code, "url": url, "short": short, "native": native, "current": code == current})
    return {
        "theme": theme,
        "low_data": request.COOKIES.get(LOW_DATA_COOKIE) == "1",
        "ui_languages": languages,
        "csp_nonce": getattr(request, "csp_nonce", ""),
    }
