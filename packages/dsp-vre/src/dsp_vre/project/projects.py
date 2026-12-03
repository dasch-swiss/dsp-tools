"""Factories for the project. A system admin creates the project."""

from collections.abc import Sequence

from dsp_vre.project.models.project import Descriptions
from dsp_vre.project.models.project import Project
from dsp_vre.utils.sequences import to_tuple


def project(
    *,
    shortcode: str,
    shortname: str,
    longname: str,
    descriptions: Descriptions | None = None,
    keywords: Sequence[str] = (),
) -> Project:
    """Build a project."""
    return Project(
        shortcode=shortcode,
        shortname=shortname,
        longname=longname,
        descriptions=descriptions,
        keywords=to_tuple(keywords),
    )


def descriptions(
    *,
    en: str | None = None,
    de: str | None = None,
    fr: str | None = None,
    it: str | None = None,
    rm: str | None = None,
) -> Descriptions:
    """Build the descriptions of a project, a maximum of one for each language."""
    return Descriptions(en=en, de=de, fr=fr, it=it, rm=rm)
