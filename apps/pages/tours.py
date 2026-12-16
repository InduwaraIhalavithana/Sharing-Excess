"""A short guided tour for every page, started from the Help button (the dashboards have their own, per role).

Each step names a CSS selector. tests/e2e/test_help_and_tours.py runs every tour in a browser and fails when a step
points at nothing, so a tour cannot drift away from its page. Steps whose element is not on the page for this person
(for example a request form for a donor) are skipped by the browser.
"""

from typing import Any

from django.utils.translation import gettext
from django.utils.translation import gettext_lazy as _

Step = tuple[str, Any, Any]

TOURS: dict[str, list[Step]] = {
    "pages:home": [
        (".home-hero .row", _("Start here"), _("Find what you need, or share what you can spare. Both are free.")),
        (".tiles", _("Food and essentials"), _("Choose a kind to see only those things.")),
        (".lk-map", _("The map"), _("The number shows how many things are on offer. Tap a district to see them.")),
    ],
    "pages:about": [
        (".values", _("What we stand for"), _("The four promises behind everything on this site.")),
        (".creator", _("Who made this"), _("The person who designed and built Sharing Excess.")),
    ],
    "pages:contact": [(".form", _("Write to us"), _("The admin reads every message."))],
    "pages:help": [
        (".help-tours", _("Page tours"), _("Pick a page and we will show you around it.")),
        (".faq", _("Questions and answers"), _("Tap a question to open its answer.")),
    ],
    "pages:privacy": [(".prose-page h1", _("Your privacy"), _("What is kept, who sees it and for how long."))],
    "pages:terms": [(".prose-page h1", _("The rules"), _("What everyone agrees to when using the site."))],
    "listings:find": [
        (".kind-tabs", _("What to show"), _("Switch between everything, food and essentials.")),
        (
            ".filters",
            _("Filters"),
            _(
                "Narrow the list by word, district, distance, kind or pickup. "
                "On smaller screens, press Filters to see them."
            ),
        ),
        ("#results .seg", _("List or map"), _("See the same things as a list or on a map.")),
        ("#results h2", _("Results"), _("Open a card to see the details and ask for it.")),
    ],
    "listings:detail": [
        (".gallery", _("What is offered"), _("The photos and description come from the person giving it.")),
        ("#request-panel", _("How much is left"), _("Ask for the amount you need. It is held for you at once.")),
        (".report", _("Something wrong?"), _("Report it here and the admin will look into it.")),
    ],
    "listings:post": [
        ("[data-tour-target=post-form] .panel", _("What you are giving"), _("Name, kind, amount and until when.")),
        ("[data-tour-target=post-photos]", _("Photos"), _("One to three clear photos. Location data is removed.")),
        ("[data-tour-target=post-place]", _("Where"), _("The address and phone stay private until you accept.")),
    ],
    "listings:edit": [
        (".form .panel", _("Change the details"), _("Save your changes when you are done.")),
        (".panel--danger", _("Close this listing"), _("Take it off the site at any time.")),
    ],
    "events:list": [
        (".filters-inline", _("Filters"), _("Show events in one district or of one type.")),
        ("main aside", _("Event emails"), _("Confirm your address once, then get an email for each new event.")),
    ],
    "events:confirm": [(".prose-page .panel", _("Event emails"), _("Press the button to start getting them."))],
    "events:unsubscribe": [(".prose-page .panel", _("Event emails"), _("Press the button to stop getting them."))],
    "events:detail": [(".facts", _("When and where"), _("The time, the place and how many places are left."))],
    "events:create": [(".form .panel", _("Your event"), _("Fill this in and publish. People can join at once."))],
    "events:edit": [(".form .panel", _("Your event"), _("Change the details. You can also cancel the event."))],
    "events:attendees": [("main h1", _("Who is coming"), _("Everyone who joined your event."))],
    "organisations:list": [
        (".filters-inline", _("Filters"), _("Search by name or choose a district.")),
        (".grid-cards", _("Organisations"), _("Open one to see its work and its events.")),
    ],
    "organisations:detail": [("main h1", _("The organisation"), _("Its work and its upcoming events are here."))],
    "people:profile": [("main aside", _("Ratings"), _("Stars given after completed handovers."))],
    "requests:list": [(".tabs", _("Requests"), _("Switch between the groups of requests."))],
    "requests:detail": [
        (".timeline", _("Progress"), _("Where this request stands, from asking to done.")),
        ("[data-tour-target=request-actions]", _("What next"), _("The buttons you can use now.")),
    ],
    "notifications:list": [("main h1", _("Notifications"), _("News about your requests, listings and alerts."))],
    "settings": [
        ("#profile", _("Profile"), _("Your name, phone, district, language and photo.")),
        ("#alerts", _("Food alerts"), _("Choose which districts and kinds you want to hear about.")),
        ("#push", _("Browser notifications"), _("Get alerts even when the site is closed.")),
    ],
    "privacy:home": [
        (".consents", _("Your choices"), _("Agree or change your mind at any time.")),
        (".panel--danger", _("Delete my account"), _("Leave for good. We ask you to confirm first.")),
    ],
    "feedback:home": [("form.form", _("Feedback to the admin"), _("Say what works and what does not."))],
}
# Sign-in pages and anything else without its own tour.
GENERAL: list[Step] = [
    ("main h1", _("This page"), _("Fill in what is asked here. If you get stuck, use Help.")),
    (".help-button", _("Help"), _("The Help button is on every page.")),
]


def labels() -> dict[str, str]:
    return {
        "next": gettext("Next"),
        "back": gettext("Back"),
        "done": gettext("Done"),
        "skip": gettext("Skip the tour"),
        "count": gettext("Step {n} of {total}"),
    }


def tour_for(view_name: str) -> dict[str, Any]:
    steps = TOURS.get(view_name, GENERAL)
    return {
        "key": view_name.replace(":", "-") or "page",
        "auto": False,
        "steps": [{"selector": s, "title": str(t), "body": str(b)} for s, t, b in steps],
        "labels": labels(),
    }
