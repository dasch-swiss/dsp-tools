from dsp_vre.project import projects
from dsp_vre.project.models.project import Descriptions
from dsp_vre.project.models.project import Project


def test_project_converts_keywords_to_tuple() -> None:
    result = projects.project(shortcode="0854", shortname="daschland", longname="Daschland", keywords=["art"])
    assert result == Project(shortcode="0854", shortname="daschland", longname="Daschland", keywords=("art",))


def test_project_with_descriptions() -> None:
    descriptions = projects.descriptions(en="A project", de="Ein Projekt")
    result = projects.project(shortcode="0854", shortname="daschland", longname="Daschland", descriptions=descriptions)
    assert result.descriptions == Descriptions(en="A project", de="Ein Projekt")
