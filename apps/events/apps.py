from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class EventsConfig(AppConfig):
    name = "apps.events"
    label = "events"
    verbose_name = _("Events")

    def ready(self) -> None:
        from apps.core.files import remove_files_with_row
        from apps.events.models import EventImage

        remove_files_with_row(EventImage, "image")
