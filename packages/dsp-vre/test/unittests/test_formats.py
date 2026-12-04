import pytest

from dsp_vre.models import _formats
from dsp_vre.models._formats import empty_item_problems
from dsp_vre.models._formats import empty_problems
from dsp_vre.models._formats import format_problems
from dsp_vre.models.contexts import DataModelContext
from dsp_vre.models.problem_types import EmptyValue
from dsp_vre.models.problem_types import InvalidFormat
from dsp_vre.models.problems import ProblemDetails

CONTEXT = DataModelContext(data_model="biblio")


def test_format_problems_match() -> None:
    assert format_problems("biblio", _formats.NCNAME, "name", CONTEXT) == ()


def test_format_problems_mismatch() -> None:
    expected = (ProblemDetails(detail=InvalidFormat(field="name", value="1biblio"), context=CONTEXT),)
    assert format_problems("1biblio", _formats.NCNAME, "name", CONTEXT) == expected


def test_format_problems_match_is_for_the_whole_value() -> None:
    assert format_problems("biblio:", _formats.NCNAME, "name", None) != ()


def test_empty_problems_with_text() -> None:
    assert empty_problems("Bibliography", "label", CONTEXT) == ()


def test_empty_problems_without_value() -> None:
    assert empty_problems(None, "comment", CONTEXT) == ()


@pytest.mark.parametrize("value", ["", "  "])
def test_empty_problems_with_empty_value(value: str) -> None:
    expected = (ProblemDetails(detail=EmptyValue(field="label"), context=CONTEXT),)
    assert empty_problems(value, "label", CONTEXT) == expected


@pytest.mark.parametrize("value", ["biblio", "_x", "a.b-c_1"])
def test_ncname_valid(value: str) -> None:
    assert _formats.NCNAME.fullmatch(value)


@pytest.mark.parametrize("value", ["", "1a", "a:b", "a b"])
def test_ncname_invalid(value: str) -> None:
    assert not _formats.NCNAME.fullmatch(value)


@pytest.mark.parametrize("value", ["jdoe", "j.doe", "j_doe-1"])
def test_username_valid(value: str) -> None:
    assert _formats.USERNAME.fullmatch(value)


@pytest.mark.parametrize("value", ["jd", "_jdoe", "jdoe.", "j..doe", "j doe", "a" * 51])
def test_username_invalid(value: str) -> None:
    assert not _formats.USERNAME.fullmatch(value)


@pytest.mark.parametrize("value", ["jdoe@example.org", "j.doe+tag@uni-basel.ch"])
def test_email_valid(value: str) -> None:
    assert _formats.EMAIL.fullmatch(value)


@pytest.mark.parametrize("value", ["jdoe", "jdoe@", "@example.org", "j doe@example.org"])
def test_email_invalid(value: str) -> None:
    assert not _formats.EMAIL.fullmatch(value)


@pytest.mark.parametrize("value", ["http://example.org/a", "https://example.org"])
def test_iri_valid(value: str) -> None:
    assert _formats.IRI.fullmatch(value)


@pytest.mark.parametrize("value", ["example.org", "ftp://example.org", "https://"])
def test_iri_invalid(value: str) -> None:
    assert not _formats.IRI.fullmatch(value)


@pytest.mark.parametrize("value", ["editors", "Senior editors", "a-b.c"])
def test_group_name_valid(value: str) -> None:
    assert _formats.GROUP_NAME.fullmatch(value)


@pytest.mark.parametrize("value", ["", "a:b", "a/b"])
def test_group_name_invalid(value: str) -> None:
    assert not _formats.GROUP_NAME.fullmatch(value)


def test_empty_item_problems_one_for_each_empty_item() -> None:
    expected = (ProblemDetails(detail=EmptyValue(field="keywords"), context=CONTEXT),) * 2
    assert empty_item_problems(("art", "", " "), "keywords", CONTEXT) == expected
