from django import forms
from django.utils.translation import gettext_lazy as _

from apps.accounts.forms import DistrictChoiceField
from apps.core.phone import validate_phone
from apps.core.safe_input import one_line
from apps.events.models import CommunityEvent
from apps.events.services import EventInput
from apps.geo.models import District
from apps.listings.forms import LOCAL_INPUT, MultipleFileInput, PhotosField, _local_input


class EventForm(forms.Form):
    title = forms.CharField(label=_("Title"), max_length=160)
    type = forms.ChoiceField(label=_("Type"), choices=CommunityEvent.Type.choices)
    starts_at = forms.DateTimeField(label=_("Starts"), input_formats=[LOCAL_INPUT], widget=_local_input())
    ends_at = forms.DateTimeField(
        label=_("Ends (optional)"), required=False, input_formats=[LOCAL_INPUT], widget=_local_input()
    )
    district = DistrictChoiceField(
        label=_("District"), queryset=District.objects.all(), empty_label=_("Choose a district")
    )
    location = forms.CharField(
        label=_("Place"), max_length=200, help_text=_("Shown to everyone, e.g. Kandy town hall.")
    )
    capacity = forms.IntegerField(
        label=_("Places (optional)"), required=False, min_value=1, help_text=_("Leave empty if anyone can come.")
    )
    description = forms.CharField(
        label=_("Description"), required=False, max_length=4000, widget=forms.Textarea(attrs={"rows": 5})
    )
    contact_phone = forms.CharField(
        label=_("Public contact phone (optional)"),
        required=False,
        max_length=20,
        validators=[validate_phone],
        widget=forms.TextInput(attrs={"type": "tel"}),
    )
    contact_email = forms.EmailField(label=_("Public contact email (optional)"), required=False, max_length=254)
    photos = PhotosField(
        label=_("Photos (optional)"),
        required=False,
        widget=MultipleFileInput(attrs={"accept": "image/*", "data-photo-input": ""}),
        help_text=_("Up to 3. They are made smaller and location data is removed."),
    )

    def clean_title(self) -> str:
        return one_line(self.cleaned_data["title"])

    def clean_location(self) -> str:
        return one_line(self.cleaned_data["location"])

    def to_input(self) -> EventInput:
        d = self.cleaned_data
        return EventInput(
            title=d["title"],
            type=d["type"],
            district=d["district"],
            location=d["location"],
            starts_at=d["starts_at"],
            ends_at=d.get("ends_at"),
            capacity=d.get("capacity"),
            description=d.get("description") or "",
            contact_phone=d.get("contact_phone") or "",
            contact_email=d.get("contact_email") or "",
        )

    @classmethod
    def initial_from(cls, event: CommunityEvent) -> dict:
        from django.utils import timezone

        return {
            "title": event.title,
            "type": event.type,
            "district": event.district_id,
            "location": event.location,
            "starts_at": timezone.localtime(event.starts_at).strftime(LOCAL_INPUT),
            "ends_at": timezone.localtime(event.ends_at).strftime(LOCAL_INPUT) if event.ends_at else "",
            "capacity": event.capacity,
            "description": event.description,
            "contact_phone": event.contact_phone,
            "contact_email": event.contact_email,
        }
