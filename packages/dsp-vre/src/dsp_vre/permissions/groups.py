"""Custom groups of a project: their factory and the operation."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre.permissions.models.users import Group

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre.models.results import Result
    from dsp_vre.models.session import Session
    from dsp_vre.models.texts import Descriptions


def group(*, name: str, descriptions: Descriptions | None = None) -> Group:
    """Build a custom group."""
    return Group(name=name, descriptions=descriptions)


def add_group(session: Session, *, shortcode: str, groups: Group | Sequence[Group]) -> Result:
    """Create one or more custom groups in the project."""
    raise NotImplementedError
