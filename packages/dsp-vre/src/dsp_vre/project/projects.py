"""The project: its factory and its creation. A system admin creates the project."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._sequences import to_tuple
from dsp_vre.project.models.project import Project

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre.models.results import Result
    from dsp_vre.models.session import Session
    from dsp_vre.models.texts import Descriptions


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
        keywords=to_tuple(keywords, "keywords"),
    )


def create_project(session: Session, *, project: Project) -> Result:
    """Create the project on the server. Needs a system admin."""
    raise NotImplementedError
