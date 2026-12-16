"""Audit 3, Low 8: a contact phone must look like a Sri Lankan number (checked on input only; saved values stay)."""

import pytest
from django.core.exceptions import ValidationError
from django.utils import translation

from apps.core.phone import validate_phone


@pytest.mark.parametrize(
    "value",
    [
        "0771234567",
        "077 123 4567",
        "077-123-4567",
        "+94771234567",
        "+94 77 123 4567",
        "+94-77-123-4567",
        "011 234 5678",
    ],
)
def test_sri_lankan_numbers_are_accepted(value):
    validate_phone(value)


@pytest.mark.parametrize(
    "value",
    [
        "call me!!",
        "abc",
        "12345",
        "077123456",  # one digit short
        "07712345678",  # one digit too many
        "+9477123456",  # short
        "+947712345678",  # long
        "+1 202 555 0123",
        "0094771234567",
        "(077) 123 4567",
        "077 123 4567 ext 2",
        "٠٧٧١٢٣٤٥٦٧",  # Arabic-Indic digits are not 0-9
    ],
)
def test_other_text_is_refused(value):
    with pytest.raises(ValidationError):
        validate_phone(value)


def test_profile_form_checks_the_phone_but_allows_it_empty():
    from apps.accounts.settings_forms import ProfileForm

    assert "phone" in ProfileForm(data={"name": "A", "phone": "call me!!", "language": "en"}).errors
    assert "phone" not in ProfileForm(data={"name": "A", "phone": "", "language": "en"}).errors
    assert "phone" not in ProfileForm(data={"name": "A", "phone": "077 123 4567", "language": "en"}).errors


def test_listing_form_and_event_form_check_the_phone():
    from apps.events.forms import EventForm
    from apps.listings.forms import ListingForm

    assert "contact_phone" in ListingForm(data={"contact_phone": "call me!!"}).errors
    assert "contact_phone" not in ListingForm(data={"contact_phone": "0771234567"}).errors
    assert "contact_phone" in EventForm(data={"contact_phone": "call me!!"}).errors
    assert "contact_phone" not in EventForm(data={"contact_phone": ""}).errors


@pytest.mark.parametrize(("lang", "word"), [("si", "දුරකථන"), ("ta", "கைபேசி")])
def test_the_phone_error_is_translated(lang, word):
    with translation.override(lang):
        with pytest.raises(ValidationError) as caught:
            validate_phone("call me!!")
        message = caught.value.messages[0]  # the text is lazy: read it while the language is still set
    assert word in message
