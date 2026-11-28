import pytest
from django.utils import translation

from apps.geo.models import District
from apps.geo.services import load_districts
from tests import v2_borders

pytestmark = pytest.mark.django_db


def pairs() -> set[frozenset[str]]:
    return {
        frozenset((d.name, n.name)) for d in District.objects.prefetch_related("neighbours") for n in d.neighbours.all()
    }


def test_all_25_districts_with_three_language_names():
    assert District.objects.count() == 25
    assert not District.objects.filter(name_si="").exists()
    assert not District.objects.filter(name_ta="").exists()


def test_neighbours_match_the_corrected_border_table():
    expected = v2_borders.corrected_pairs()
    assert len(expected) == 58
    assert pairs() == expected


def test_v2_table_errors_stay_fixed():
    found = pairs()
    assert not (v2_borders.NOT_NEIGHBOURS & found)
    assert found >= v2_borders.MISSED_NEIGHBOURS


def test_loading_again_changes_nothing():
    before = pairs()
    assert load_districts() == (25, 58)
    assert pairs() == before
    assert District.objects.count() == 25


@pytest.mark.parametrize(("lang", "label"), [("en", "Kandy"), ("si", "මහනුවර"), ("ta", "கண்டி")])
def test_label_follows_the_language(lang, label):
    with translation.override(lang):
        assert District.objects.get(name="Kandy").label == label
