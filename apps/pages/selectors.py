from apps.geo.models import District


def districts_for_map() -> list[District]:
    return list(District.objects.only("slug", "name", "name_si", "name_ta"))
