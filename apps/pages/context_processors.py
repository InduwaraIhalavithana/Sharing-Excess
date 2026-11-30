from django.http import HttpRequest

from apps.pages.tours import tour_for


def tour(request: HttpRequest) -> dict:
    """The page's guided tour. A callable, so it costs nothing unless the template uses it; a view may pass its own."""
    match = getattr(request, "resolver_match", None)
    name = match.view_name if match else ""
    return {"tour": lambda: tour_for(name)}
