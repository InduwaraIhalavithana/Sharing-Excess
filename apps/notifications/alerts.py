"""Who hears about a new listing: people who can request food, whose alert choices match it.

- Districts: the listing's district is one they chose. With no districts and no distance, their own district counts.
- Distance: their district's centre is within the distance they chose of the listing's public point.
- Food types: none chosen means every kind.
"""

import math

from django.db.models import Q

from apps.accounts.models import User
from apps.listings.models import Listing
from apps.organisations.models import NgoProfile

MAX_PER_LISTING = 1000


def _km(a, b) -> float:
    """Great-circle distance between two lon/lat points, in kilometres."""
    lon1, lat1, lon2, lat2 = map(math.radians, (a.x, a.y, b.x, b.y))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def recipients_for(listing: Listing) -> list[User]:
    can_request = Q(role=User.Role.RECIPIENT) | Q(role=User.Role.NGO, ngo_profile__status=NgoProfile.Status.APPROVED)
    wants_kind = Q(alert_categories=[]) | Q(alert_categories__contains=[listing.category])
    people = (
        User.objects.filter(can_request, wants_kind, is_active=True, is_suspended=False)
        .exclude(pk=listing.donor_id)
        .select_related("district")
        .prefetch_related("alert_districts")
        .distinct()
    )
    point = listing.public_point or listing.district.centroid
    chosen = []
    for person in people.iterator(chunk_size=500):
        districts = {d.pk for d in person.alert_districts.all()}
        if (
            listing.district_id in districts
            or (
                person.alert_radius_km
                and person.district
                and _km(person.district.centroid, point) <= person.alert_radius_km
            )
            or (not districts and not person.alert_radius_km and person.district_id == listing.district_id)
        ):
            chosen.append(person)
        if len(chosen) >= MAX_PER_LISTING:
            break
    return chosen
