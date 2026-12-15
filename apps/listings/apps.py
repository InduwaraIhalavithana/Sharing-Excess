from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class ListingsConfig(AppConfig):
    name = "apps.listings"
    label = "listings"
    verbose_name = _("Food listings")

    def ready(self) -> None:
        from apps.core.files import remove_files_with_row
        from apps.listings import feed_cache  # noqa: F401  (keeps cached food cards in step with stock)
        from apps.listings.models import ListingImage

        remove_files_with_row(ListingImage, "image", "thumbnail")
