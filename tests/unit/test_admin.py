"""The admin panel: every page renders in Sinhala and Tamil with no English left, and the new buttons work."""

import re
from datetime import timedelta

import pytest
from allauth.account.models import EmailAddress
from django.urls import reverse
from django.utils import timezone, translation

from apps.accounts.models import User
from apps.core.models import AuditLog
from apps.core.services import audit
from apps.events.models import CommunityEvent
from apps.feedback.models import Feedback
from apps.notifications.models import Notification
from apps.organisations.models import NgoProfile
from apps.pages.models import ContactMessage
from apps.ratings.models import Rating
from apps.reports.models import Report
from apps.requests.models import FoodRequest
from tests.unit.test_i18n import LATIN_WORD, VisibleText


class AdminText(VisibleText):
    """Icon names ("arrow_back") are drawn as pictures by the icon font, so they are not words on the page."""

    icon = False

    def handle_starttag(self, tag, attrs):
        if "material-symbols-outlined" in (dict(attrs).get("class") or ""):
            self.icon = True
        super().handle_starttag(tag, attrs)

    def handle_data(self, data):
        if self.icon:
            self.icon = False
        else:
            super().handle_data(data)


pytestmark = pytest.mark.django_db

# Names that are the same in every language.
BRANDS = [
    "Sharing Excess",
    "Leaflet",
    "OpenStreetMap",
    "English",
    "example.test",
    "example.com",
    "Example.com",
    "EN",
    "esc",  # the key on the keyboard
    "argon2id",
    "argon2",
    "pbkdf2_sha256",
]


@pytest.fixture
def records(admin_user, donor, recipient, make_ngo, make_listing):
    """One of everything, with the words people type written in Sinhala, so any English left is the panel's own."""
    for n, user in enumerate([admin_user, donor, recipient]):
        user.name = f"නිමල් {n}"
        user.phone = "0771234567"
        user.save()
    ngo = make_ngo(org_name="ආහාර බැංකුව", status=NgoProfile.Status.PENDING)
    ngo.name = "සුනිල්"
    ngo.save()
    listing = make_listing(title="බත් සහ ව්‍යංජන", area="පේරාදෙණිය", pickup_address="පන්සල පාර")
    request = FoodRequest.objects.create(listing=listing, recipient=recipient, quantity=1)
    Feedback.objects.create(author=recipient, comment="ස්තුතියි", rating=5)
    Report.objects.create(reporter=recipient, target_type="listing", target_id=listing.pk, reason="වැරදියි")
    ContactMessage.objects.create(name="කමල්", email="k@example.test", message="ආයුබෝවන්")
    Rating.objects.create(request=request, rater=recipient, ratee=donor, score=5)
    CommunityEvent.objects.create(
        owner=ngo,
        title="දන්සල",
        type="food_drive",
        district=donor.district,
        location="මහනුවර",
        starts_at=timezone.now() + timedelta(days=2),
        ends_at=timezone.now() + timedelta(days=2, hours=2),
    )
    Notification.objects.create(user=recipient, kind="ngo_approved")
    audit(admin_user, "ngo.approved", ngo.ngo_profile)


def admin_urls() -> list[str]:
    """The home page, every list, one record of every kind, the add forms, a history and a delete page."""
    from django.contrib import admin

    urls = [reverse("admin:index")]
    for model in admin.site._registry:
        name = f"admin:{model._meta.app_label}_{model._meta.model_name}"
        urls.append(reverse(f"{name}_changelist"))
        obj = model._default_manager.first()
        if obj is not None:
            urls.append(reverse(f"{name}_change", args=[obj.pk]))
    donor = User.objects.filter(role=User.Role.DONOR).first()
    urls += [
        reverse("admin:sites_site_add"),
        reverse("admin:accounts_user_history", args=[donor.pk]),
        reverse("admin:accounts_user_delete", args=[donor.pk]),
    ]
    return urls


def leftovers(html: str, data: list[str]) -> list[str]:
    parser = AdminText()
    parser.feed(html)
    found = []
    for text in parser.texts:
        rest = re.sub(r"\S+@\S+|\b[0-9a-f]{6}\*+", " ", text)  # addresses and the masked password hash
        for word in data + BRANDS:
            rest = rest.replace(word, " ")
        if LATIN_WORD.search(rest):
            found.append(text)
    return found


def data_values() -> list[str]:
    """Stored text that is not the panel's to translate: the site's domain and the English district names."""
    from django.contrib.sites.models import Site

    from apps.geo.models import District

    site = Site.objects.get_current()
    names = [d.name for d in District.objects.all()]
    return [site.domain, site.name, *sorted(names, key=len, reverse=True)]


@pytest.mark.parametrize("lang", ["si", "ta"])
def test_no_english_left_in_the_admin(client, admin_user, records, lang):
    client.force_login(admin_user)
    with translation.override(lang):
        urls = admin_urls()
    assert len(urls) > 30
    data = data_values()
    found: dict[str, str] = {}
    for url in urls:
        response = client.get(url)
        assert response.status_code == 200, url
        for text in leftovers(response.content.decode(), data):
            found.setdefault(text, url)
    assert not found, "\n".join(f"{url}  {text!r}" for text, url in sorted(found.items()))


def test_dashboard_counts_what_needs_the_admin(client, admin_user, records):
    client.force_login(admin_user)
    response = client.get(reverse("admin:index"))
    todo = {t["label"]: t["value"] for t in response.context["todo"]}
    assert sorted(todo.values()) == [1, 1, 1, 1]
    assert response.context["todo_total"] == 4
    assert response.context["pending_ngo"].org_name == "ආහාර බැංකුව"
    assert response.context["activity"][0]["label"] == "Organisation approved"
    assert sum(d["posted"] for d in response.context["chart"]) == 1


def test_dashboard_works_with_nothing_in_it(client, admin_user):
    client.force_login(admin_user)
    response = client.get(reverse("admin:index"))
    assert response.status_code == 200
    assert response.context["todo_total"] == 0
    assert response.context["pending_ngo"] is None
    assert response.context["shares"] == []


def test_language_links_keep_the_filter(client, admin_user):
    client.force_login(admin_user)
    html = client.get("/en/admin/listings/listing/?status__exact=active").content.decode()
    assert "/ta/admin/listings/listing/?status__exact=active" in html


def test_admin_theme_follows_the_site_cookie(client, admin_user):
    client.force_login(admin_user)
    client.cookies["theme"] = "dark"
    assert 'class="dark"' in client.get(reverse("admin:index")).content.decode()


def submit(client, profile: NgoProfile, button: str, reason: str = ""):
    url = reverse("admin:organisations_ngoprofile_change", args=[profile.pk])
    data = {
        "org_name": profile.org_name,
        "description": profile.description,
        "reject_reason": reason,
        f"organisations_ngoprofile_{button}": "1",
    }
    return client.post(url, data)


def test_approve_button_approves_and_logs(client, admin_user, make_ngo):
    profile = make_ngo(status=NgoProfile.Status.PENDING).ngo_profile
    client.force_login(admin_user)
    assert submit(client, profile, "approve_one").status_code == 302
    profile.refresh_from_db()
    assert profile.status == NgoProfile.Status.APPROVED
    assert AuditLog.objects.filter(action="ngo.approved").exists()


def test_reject_button_uses_the_reason_typed_just_now(client, admin_user, make_ngo):
    profile = make_ngo(status=NgoProfile.Status.PENDING).ngo_profile
    client.force_login(admin_user)
    submit(client, profile, "reject_one", "Missing registration number")
    profile.refresh_from_db()
    assert profile.status == NgoProfile.Status.REJECTED
    assert profile.reject_reason == "Missing registration number"


def test_reject_without_a_reason_changes_nothing(client, admin_user, make_ngo):
    profile = make_ngo(status=NgoProfile.Status.PENDING).ngo_profile
    client.force_login(admin_user)
    submit(client, profile, "reject_one")
    profile.refresh_from_db()
    assert profile.status == NgoProfile.Status.PENDING


def test_decided_organisation_has_no_buttons(client, admin_user, make_ngo):
    profile = make_ngo().ngo_profile
    client.force_login(admin_user)
    url = reverse("admin:organisations_ngoprofile_change", args=[profile.pk])
    assert "organisations_ngoprofile_approve_one" not in client.get(url).content.decode()
    submit(client, profile, "reject_one", "Too late")
    profile.refresh_from_db()
    assert profile.status == NgoProfile.Status.APPROVED


def test_email_addresses_are_listed(client, admin_user, donor):
    client.force_login(admin_user)
    assert EmailAddress.objects.filter(user=donor).exists()
    assert donor.email in client.get(reverse("admin:account_emailaddress_changelist")).content.decode()


def test_admin_cannot_add_or_edit_accounts_or_attach_emails(client, admin_user, donor):
    client.force_login(admin_user)
    pw = reverse("admin:auth_user_password_change", args=[donor.pk])
    for url in (
        reverse("admin:accounts_user_add"),
        reverse("admin:account_emailaddress_add"),
        pw,
    ):
        assert client.get(url).status_code == 403
    change = reverse("admin:accounts_user_change", args=[donor.pk])
    before = User.objects.get(pk=donor.pk).role
    assert client.post(change, {"email": donor.email, "name": "X", "role": "admin"}).status_code == 403
    assert User.objects.get(pk=donor.pk).role == before


def test_delete_button_puts_the_record_name_where_the_language_wants_it(client, admin_user, donor):
    client.force_login(admin_user)
    url = reverse("admin:accounts_user_change", args=[donor.pk])
    with translation.override("si"):
        si_url = reverse("admin:accounts_user_change", args=[donor.pk])
        expected = f"{User._meta.verbose_name} මකන්න"
    assert "Delete user" in " ".join(client.get(url).content.decode().split())
    assert expected in " ".join(client.get(si_url).content.decode().split())


def test_admin_pages_load_the_script_that_keeps_typed_text(client, admin_user):
    client.force_login(admin_user)
    assert "adm/keep.js" in client.get(reverse("admin:index")).content.decode()
