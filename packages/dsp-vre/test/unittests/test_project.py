import pytest

from dsp_vre.models.contexts import ProjectContext
from dsp_vre.models.problem_types import EmptyValue
from dsp_vre.models.problem_types import InvalidFormat
from dsp_vre.models.problem_types import InvalidShortcode
from dsp_vre.models.problem_types import MissingLanguage
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.texts import Descriptions
from dsp_vre.project import projects
from dsp_vre.project.models.project import Project

CONTEXT = ProjectContext(shortcode="0854")


def test_factory_converts_sequences() -> None:
    result = projects.project(
        shortcode="0854",
        shortname="daschland",
        longname="Daschland",
        descriptions=Descriptions(en="A project"),
        keywords=["art"],
    )
    assert result == Project(
        shortcode="0854",
        shortname="daschland",
        longname="Daschland",
        descriptions=Descriptions(en="A project"),
        keywords=("art",),
    )


def test_factory_string_for_keywords_raises() -> None:
    with pytest.raises(TypeError, match="keywords expects"):
        projects.project(
            shortcode="0854",
            shortname="daschland",
            longname="Daschland",
            descriptions=Descriptions(en="A project"),
            keywords="art",
        )


def test_wrong_types_raise() -> None:
    with pytest.raises(TypeError, match=r"(?s)shortcode expects.*descriptions expects.*keywords expects"):
        Project(shortcode=854, shortname="daschland", longname="Daschland", descriptions="A", keywords=(1,))  # type: ignore[arg-type]


def test_as_context() -> None:
    assert (
        Project(
            shortcode="0854", shortname="daschland", longname="Daschland", descriptions=Descriptions(en="A project")
        ).as_context()
        == CONTEXT
    )


def test_valid_project_has_no_problems() -> None:
    project = Project(
        shortcode="08AB",
        shortname="daschland",
        longname="Daschland",
        descriptions=Descriptions(en="A project"),
        keywords=("art", "history"),
    )
    assert project.validate() == ()


@pytest.mark.parametrize("shortcode", ["854", "08ab", "0854A", "08G4"])
def test_invalid_shortcode(shortcode: str) -> None:
    project = Project(
        shortcode=shortcode, shortname="daschland", longname="Daschland", descriptions=Descriptions(en="A project")
    )
    context = ProjectContext(shortcode=shortcode)
    assert project.validate() == (ProblemDetails(detail=InvalidShortcode(shortcode=shortcode), context=context),)


def test_other_problems() -> None:
    project = Project(
        shortcode="0854", shortname="dasch land", longname=" ", descriptions=Descriptions(), keywords=("art", "")
    )
    expected = (
        ProblemDetails(detail=InvalidFormat(field="shortname", value="dasch land"), context=CONTEXT),
        ProblemDetails(detail=EmptyValue(field="longname"), context=CONTEXT),
        ProblemDetails(detail=EmptyValue(field="keywords"), context=CONTEXT),
        ProblemDetails(detail=MissingLanguage(field="descriptions"), context=CONTEXT),
    )
    assert project.validate() == expected


def test_descriptions_are_required() -> None:
    with pytest.raises(TypeError, match="descriptions"):
        Project(shortcode="0854", shortname="daschland", longname="Daschland")  # type: ignore[call-arg]


def test_descriptions_without_text_are_a_problem() -> None:
    project = Project(shortcode="0854", shortname="daschland", longname="Daschland", descriptions=Descriptions())
    assert project.validate() == (ProblemDetails(detail=MissingLanguage(field="descriptions"), context=CONTEXT),)
