"""The project: its factory and its creation. A system admin creates the project."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._project.models.project import Project
from dsp_vre._sequences import to_tuple

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre._models.texts import Description


def project(
    *,
    shortcode: str,
    shortname: str,
    longname: str,
    description: Description,
    keywords: Sequence[str] = (),
) -> Project:
    """
    Build a project.

    Args:
        shortcode: The shortcode of the project: four characters from 0-9 and A-F.
        shortname: The short name of the project. It must be a valid XML name without a colon (NCName).
        longname: The long name of the project.
        description: The description of the project.
        keywords: The keywords of the project.

    Returns:
        The project.
    """
    return Project(
        shortcode=shortcode,
        shortname=shortname,
        longname=longname,
        description=description,
        keywords=to_tuple(keywords, "keywords"),
    )
