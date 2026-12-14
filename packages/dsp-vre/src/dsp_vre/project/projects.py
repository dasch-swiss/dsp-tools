"""The project: its factory and its creation. A system admin creates the project."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._sequences import to_tuple
from dsp_vre.project.models.project import Project

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre.models.texts import Description


def project(
    *,
    shortcode: str,
    shortname: str,
    longname: str,
    description: Description,
    keywords: Sequence[str] = (),
) -> Project:
    """Build a project."""
    return Project(
        shortcode=shortcode,
        shortname=shortname,
        longname=longname,
        description=description,
        keywords=to_tuple(keywords, "keywords"),
    )
