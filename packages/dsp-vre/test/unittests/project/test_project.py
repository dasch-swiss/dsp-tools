from dsp_vre.project.models.project import Descriptions
from dsp_vre.project.models.project import Project


def test_project_defaults() -> None:
    project = Project(shortcode="0854", shortname="daschland", longname="Daschland")
    assert project.descriptions is None
    assert project.keywords == ()


def test_descriptions_defaults() -> None:
    descriptions = Descriptions(en="A project")
    assert descriptions.de is None
