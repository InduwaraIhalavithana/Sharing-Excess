from datetime import timedelta

from django import forms
from django.contrib.gis.geos import Point
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.accounts.forms import DistrictChoiceField
from apps.core.phone import validate_phone
from apps.geo.models import District
from apps.listings.models import MAX_DAYS_AHEAD, MAX_IMAGES, Fulfilment, Unit, grouped_categories
from apps.listings.services import ListingInput

LOCAL_INPUT = "%Y-%m-%dT%H:%M"


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class PhotosField(forms.FileField):
    widget = MultipleFileInput

    def clean(self, data, initial=None):
        files = data if isinstance(data, list | tuple) else ([data] if data else [])
        return [super(PhotosField, self).clean(f, initial) for f in files]


def _local_input(attrs=None) -> forms.DateTimeInput:
    return forms.DateTimeInput(attrs={"type": "datetime-local", **(attrs or {})}, format=LOCAL_INPUT)


class ListingForm(forms.Form):
    """Post food. Services check the rules again; the form only shapes the input and explains the fields."""

    title = forms.CharField(
        label=_("What is it?"),
        max_length=120,
        widget=forms.TextInput(attrs={"placeholder": _("e.g. Rice and curry, 5 curries")}),
    )
    category = forms.ChoiceField(label=_("What kind?"), choices=grouped_categories)
    quantity = forms.DecimalField(
        label=_("Quantity"),
        min_value=0.01,
        max_digits=10,
        decimal_places=2,
        widget=forms.NumberInput(attrs={"step": "any", "inputmode": "decimal"}),
    )
    unit = forms.ChoiceField(label=_("Unit"), choices=Unit.choices, initial=Unit.PORTIONS)
    expires_at = forms.DateTimeField(
        label=_("Good until"),
        input_formats=[LOCAL_INPUT],
        widget=_local_input(),
        help_text=_("When it should be gone by. At most 30 days ahead."),
    )
    prepared_at = forms.DateTimeField(
        label=_("Prepared at (optional)"), required=False, input_formats=[LOCAL_INPUT], widget=_local_input()
    )
    fulfilment = forms.ChoiceField(
        label=_("Pickup or delivery"), choices=Fulfilment.choices, initial=Fulfilment.PICKUP, widget=forms.RadioSelect
    )
    description = forms.CharField(
        label=_("Details (optional)"), required=False, max_length=2000, widget=forms.Textarea(attrs={"rows": 3})
    )
    photos = PhotosField(
        label=_("Photos"),
        required=False,
        widget=MultipleFileInput(attrs={"accept": "image/*", "data-photo-input": ""}),
        help_text=_("1 to 3 photos. They are made smaller and location data is removed."),
    )
    district = DistrictChoiceField(
        label=_("District"), queryset=District.objects.all(), empty_label=_("Choose a district")
    )
    area = forms.CharField(label=_("Town or area"), max_length=120, help_text=_("Shown to everyone, e.g. Peradeniya."))
    pickup_lat = forms.FloatField(required=False, widget=forms.HiddenInput)
    pickup_lng = forms.FloatField(required=False, widget=forms.HiddenInput)
    pickup_address = forms.CharField(
        label=_("Pickup address"),
        max_length=500,
        widget=forms.Textarea(attrs={"rows": 2, "autocomplete": "street-address"}),
        help_text=_("Private: shown only to the person whose request you accept."),
    )
    contact_phone = forms.CharField(
        label=_("Contact phone"),
        max_length=20,
        validators=[validate_phone],
        widget=forms.TextInput(attrs={"type": "tel", "autocomplete": "tel"}),
        help_text=_("Private, like the address."),
    )
    safety_confirmed = forms.BooleanField(
        label=_("It is safe to use: food is fresh and not expired, items are clean and in good condition"),
        required=True,
    )

    def __init__(self, *args, require_photos: bool = True, **kwargs):
        super().__init__(*args, **kwargs)
        self.require_photos = require_photos
        if not self.is_bound:
            self.initial.setdefault("expires_at", (timezone.localtime() + timedelta(hours=6)).strftime(LOCAL_INPUT))

    def clean_photos(self):
        photos = self.cleaned_data.get("photos") or []
        if self.require_photos and not photos:
            raise forms.ValidationError(_("Add at least one photo of the food."))
        if len(photos) > MAX_IMAGES:
            raise forms.ValidationError(_("You can add up to %(count)s photos.") % {"count": MAX_IMAGES})
        return photos

    def clean_expires_at(self):
        value = self.cleaned_data["expires_at"]
        if value <= timezone.now():
            raise forms.ValidationError(_("The expiry time must be in the future."))
        if value > timezone.now() + timedelta(days=MAX_DAYS_AHEAD):
            raise forms.ValidationError(_("Share it within %(days)s days.") % {"days": MAX_DAYS_AHEAD})
        return value

    def point(self) -> Point | None:
        lat, lng = self.cleaned_data.get("pickup_lat"), self.cleaned_data.get("pickup_lng")
        if lat is None or lng is None or not (5.5 <= lat <= 10.2 and 79.3 <= lng <= 82.2):
            return None
        return Point(lng, lat, srid=4326)

    def to_input(self) -> ListingInput:
        d = self.cleaned_data
        return ListingInput(
            title=d["title"],
            category=d["category"],
            unit=d["unit"],
            quantity=d["quantity"],
            district=d["district"],
            area=d["area"],
            expires_at=d["expires_at"],
            fulfilment=d["fulfilment"],
            safety_confirmed=d["safety_confirmed"],
            description=d.get("description") or "",
            prepared_at=d.get("prepared_at"),
            pickup_point=self.point(),
            pickup_address=d["pickup_address"],
            contact_phone=d["contact_phone"],
        )


class ListingEditForm(forms.Form):
    """What a donor can change after posting. Quantity cannot go below what is already requested."""

    title = ListingForm.base_fields["title"]
    quantity_total = forms.DecimalField(
        label=_("Total quantity"),
        min_value=0.01,
        max_digits=10,
        decimal_places=2,
        widget=forms.NumberInput(attrs={"step": "any", "inputmode": "decimal"}),
    )
    expires_at = ListingForm.base_fields["expires_at"]
    fulfilment = ListingForm.base_fields["fulfilment"]
    description = ListingForm.base_fields["description"]
    area = ListingForm.base_fields["area"]
    pickup_address = ListingForm.base_fields["pickup_address"]
    contact_phone = ListingForm.base_fields["contact_phone"]
