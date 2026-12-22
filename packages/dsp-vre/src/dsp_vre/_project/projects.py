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
    keywords: Sequence[str],
) -> Project:
    """
    Build a project for [`create_project`][dsp_vre.vre_project.create_project].

    Args:
        shortcode: Four characters from 0-9 and A-F, in upper case. The shortcode identifies the project on the server.
        shortname: A name that no other project on the server has. 3 to 20 characters from a-z, A-Z, 0-9, `_` and
            `-`. The first character is a letter.
        longname: The full name of the project. 3 to 256 characters, without a line break.
        description: The description of the project. Give the text in one or more languages.
        keywords: The keywords of the project. Give at least one keyword.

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
