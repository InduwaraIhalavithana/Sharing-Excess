from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class FeedbackConfig(AppConfig):
    name = "apps.feedback"
    label = "feedback"
    verbose_name = _("Feedback")

    def ready(self) -> None:
        from apps.core.files import remove_files_with_row
        from apps.feedback.models import Feedback

        remove_files_with_row(Feedback, "image")
