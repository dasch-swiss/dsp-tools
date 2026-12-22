import pytest

from dsp_vre import vre_project
from dsp_vre.vre_project import Project
from dsp_vre.vre_results import EmptyValue
from dsp_vre.vre_results import InvalidFormat
from dsp_vre.vre_results import InvalidShortcode
from dsp_vre.vre_results import MissingLanguage
from dsp_vre.vre_results import MissingValue
from dsp_vre.vre_results import ProblemDetails
from dsp_vre.vre_results import ProjectContext
from dsp_vre.vre_texts import Description

CONTEXT = ProjectContext(shortcode="0854")


def test_factory_converts_sequences() -> None:
    result = vre_project.project(
        shortcode="0854",
        shortname="daschland",
        longname="Daschland",
        description=Description(en="A project"),
        keywords=["art"],
    )
    assert result == Project(
        shortcode="0854",
        shortname="daschland",
        longname="Daschland",
        description=Description(en="A project"),
        keywords=("art",),
    )


def test_factory_string_for_keywords_raises() -> None:
    with pytest.raises(TypeError, match="keywords expects"):
        vre_project.project(
            shortcode="0854",
            shortname="daschland",
            longname="Daschland",
            description=Description(en="A project"),
            keywords="art",
        )


def test_wrong_types_raise() -> None:
    with pytest.raises(TypeError, match=r"(?s)shortcode expects.*description expects.*keywords expects"):
        Project(shortcode=854, shortname="daschland", longname="Daschland", description="A", keywords=(1,))  # type: ignore[arg-type]


def test_as_context() -> None:
    assert (
        Project(
            shortcode="0854",
            shortname="daschland",
            longname="Daschland",
            description=Description(en="A project"),
            keywords=("art",),
        ).as_context()
        == CONTEXT
    )


def test_valid_project_has_no_problems() -> None:
    project = Project(
        shortcode="08AB",
        shortname="daschland",
        longname="Daschland",
        description=Description(en="A project"),
        keywords=("art", "history"),
    )
    assert project.validate() == ()


@pytest.mark.parametrize("shortcode", ["854", "08ab", "0854A", "08G4"])
def test_invalid_shortcode(shortcode: str) -> None:
    project = Project(
        shortcode=shortcode,
        shortname="daschland",
        longname="Daschland",
        description=Description(en="A project"),
        keywords=("art",),
    )
    context = ProjectContext(shortcode=shortcode)
    assert project.validate() == (ProblemDetails(detail=InvalidShortcode(shortcode=shortcode), context=context),)


def test_other_problems() -> None:
    project = Project(
        shortcode="0854", shortname="dasch land", longname=" ", description=Description(), keywords=("art", "")
    )
    expected = (
        ProblemDetails(detail=InvalidFormat(field="shortname", value="dasch land"), context=CONTEXT),
        ProblemDetails(detail=EmptyValue(field="longname"), context=CONTEXT),
        ProblemDetails(detail=EmptyValue(field="keywords"), context=CONTEXT),
        ProblemDetails(detail=MissingLanguage(field="description"), context=CONTEXT),
    )
    assert project.validate() == expected


def test_descriptions_are_required() -> None:
    with pytest.raises(TypeError, match="description"):
        Project(shortcode="0854", shortname="daschland", longname="Daschland", keywords=("art",))  # type: ignore[call-arg]


def test_descriptions_without_text_are_a_problem() -> None:
    project = Project(
        shortcode="0854", shortname="daschland", longname="Daschland", description=Description(), keywords=("art",)
    )
    assert project.validate() == (ProblemDetails(detail=MissingLanguage(field="description"), context=CONTEXT),)


def test_keywords_are_required() -> None:
    with pytest.raises(TypeError, match="keywords"):
        vre_project.project(  # type: ignore[call-arg]
            shortcode="0854", shortname="daschland", longname="Daschland", description=Description(en="A project")
        )


def test_no_keywords_are_a_problem() -> None:
    project = Project(
        shortcode="0854", shortname="daschland", longname="Daschland", description=Description(en="A"), keywords=()
    )
    assert project.validate() == (ProblemDetails(detail=MissingValue(field="keywords"), context=CONTEXT),)


def _project_with_longname(longname: str) -> Project:
    return Project(
        shortcode="0854", shortname="daschland", longname=longname, description=Description(en="A"), keywords=("art",)
    )


@pytest.mark.parametrize("longname", ["abc", "a" * 256, "Dasch Land"])
def test_valid_longname(longname: str) -> None:
    assert _project_with_longname(longname).validate() == ()


@pytest.mark.parametrize("longname", ["ab", "a" * 257, "Dasch\nLand"])
def test_invalid_longname(longname: str) -> None:
    expected = (ProblemDetails(detail=InvalidFormat(field="longname", value=longname), context=CONTEXT),)
    assert _project_with_longname(longname).validate() == expected


def _project_with_shortname(shortname: str) -> Project:
    return Project(
        shortcode="0854", shortname=shortname, longname="Daschland", description=Description(en="A"), keywords=("art",)
    )


@pytest.mark.parametrize("shortname", ["abc", "Bi-Z_1", "a" * 20])
def test_valid_shortname(shortname: str) -> None:
    assert _project_with_shortname(shortname).validate() == ()


@pytest.mark.parametrize("shortname", ["ab", "a" * 21, "a.b.c", "_abc", "-abc", "1abc", "dasch land"])
def test_invalid_shortname(shortname: str) -> None:
    expected = (ProblemDetails(detail=InvalidFormat(field="shortname", value=shortname), context=CONTEXT),)
    assert _project_with_shortname(shortname).validate() == expected
