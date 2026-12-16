from django import forms
from django.utils.translation import gettext_lazy as _

from apps.accounts.forms import DistrictChoiceField
from apps.core.phone import validate_phone
from apps.geo.models import District
from apps.listings.models import Category

LANGUAGES = [("en", "English"), ("si", "සිංහල"), ("ta", "தமிழ்")]
RADII = [("", _("Use districts instead")), ("5", "5 km"), ("10", "10 km"), ("25", "25 km"), ("50", "50 km")]


class DistrictsField(forms.ModelMultipleChoiceField):
    def label_from_instance(self, obj: District) -> str:
        return obj.label


class ProfileForm(forms.Form):
    name = forms.CharField(label=_("Name"), max_length=120, widget=forms.TextInput(attrs={"autocomplete": "name"}))
    phone = forms.CharField(
        label=_("Phone (optional)"),
        max_length=20,
        required=False,
        validators=[validate_phone],
        widget=forms.TextInput(attrs={"type": "tel", "autocomplete": "tel"}),
        help_text=_("Shared only with the other person in an accepted request."),
    )
    district = DistrictChoiceField(
        label=_("District"), queryset=District.objects.all(), empty_label=_("Choose a district")
    )
    language = forms.ChoiceField(label=_("Language for emails and alerts"), choices=LANGUAGES)
    avatar = forms.ImageField(
        label=_("Photo (optional)"),
        required=False,
        widget=forms.FileInput(attrs={"accept": "image/*"}),
        help_text=_("Shown with your name on your profile and to people you share food with."),
    )
    remove_avatar = forms.BooleanField(label=_("Remove my photo"), required=False)


class AlertsForm(forms.Form):
    alert_districts = DistrictsField(
        label=_("Districts"), queryset=District.objects.all(), required=False, widget=forms.CheckboxSelectMultiple
    )
    alert_radius_km = forms.TypedChoiceField(
        label=_("Or within"), choices=RADII, required=False, coerce=int, empty_value=None
    )
    alert_categories = forms.MultipleChoiceField(
        label=_("Food types"),
        choices=Category.choices,
        required=False,
        widget=forms.CheckboxSelectMultiple,
        help_text=_("Leave all empty for every kind of food."),
    )
    alert_email = forms.BooleanField(label=_("Email me new food that matches"), required=False)
