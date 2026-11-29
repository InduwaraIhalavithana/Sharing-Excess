from django import forms
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import User
from apps.accounts.services import complete_signup
from apps.geo.models import District

SIGNUP_ROLES = [
    (User.Role.DONOR, _("Share food (donor)")),
    (User.Role.RECIPIENT, _("Receive food (recipient)")),
    (User.Role.NGO, _("An organisation (NGO)")),
]


class DistrictChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj: District) -> str:
        return obj.label


class SignupDetailsForm(forms.Form):
    """Extra sign-up fields; allauth adds email and password around them."""

    name = forms.CharField(label=_("Your name"), max_length=120, widget=forms.TextInput(attrs={"autocomplete": "name"}))
    role = forms.ChoiceField(label=_("I want to"), choices=SIGNUP_ROLES, widget=forms.RadioSelect, initial="recipient")
    district = DistrictChoiceField(
        label=_("District"), queryset=District.objects.all(), empty_label=_("Choose a district")
    )
    org_name = forms.CharField(
        label=_("Organisation name"),
        max_length=200,
        required=False,
        help_text=_("Only for NGOs. The admin checks the organisation before it can request food or post events."),
    )

    field_order = ["name", "email", "password1", "password2", "role", "district", "org_name"]

    def clean(self):
        data = super().clean() or {}
        if data.get("role") == User.Role.NGO and not (data.get("org_name") or "").strip():
            self.add_error("org_name", _("Enter the organisation's name."))
        return data

    def signup(self, request, user: User) -> None:
        complete_signup(
            user,
            name=self.cleaned_data["name"],
            role=self.cleaned_data["role"],
            district=self.cleaned_data["district"],
            org_name=self.cleaned_data.get("org_name", ""),
            language=(getattr(request, "LANGUAGE_CODE", "en") or "en")[:2],
        )
