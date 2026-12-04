from dsp_vre.project.models.project import Descriptions
from dsp_vre.project.models.project import Project
from dsp_vre.validation.validation_results import Problem


def test_project_defaults() -> None:
    project = Project(shortcode="0854", shortname="daschland", longname="Daschland")
    assert project.descriptions is None
    assert project.keywords == ()


def test_descriptions_defaults() -> None:
    descriptions = Descriptions(en="A project")
    assert descriptions.de is None


def test_descriptions_valid() -> None:
    assert Descriptions(en="A project").validate() == ()


def test_descriptions_without_language() -> None:
    assert Descriptions().validate() == (Problem(field="descriptions", message="Needs at least one language."),)


def test_descriptions_with_empty_string() -> None:
    assert Descriptions(en="A project", de=" ").validate() == (
        Problem(field="descriptions.de", message="Must not be empty."),
    )


def test_project_reports_problems_of_descriptions() -> None:
    project = Project(shortcode="0854", shortname="daschland", longname="Daschland", descriptions=Descriptions())
    assert project.validate() == (Problem(field="descriptions", message="Needs at least one language."),)


def test_project_without_descriptions_valid() -> None:
    assert Project(shortcode="0854", shortname="daschland", longname="Daschland").validate() == ()
