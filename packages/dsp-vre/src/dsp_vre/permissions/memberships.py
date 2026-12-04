"""Project memberships: their factory and the operation."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._sequences import to_tuple
from dsp_vre.permissions.models.users import ProjectMembership

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre.models.results import Result
    from dsp_vre.models.session import Session
    from dsp_vre.permissions.models.users import ProjectRole


def membership(*, username: str, role: ProjectRole, groups: Sequence[str] = ()) -> ProjectMembership:
    """Build a project membership."""
    return ProjectMembership(username=username, role=role, groups=to_tuple(groups, "groups"))


def add_membership(
    session: Session, *, shortcode: str, memberships: ProjectMembership | Sequence[ProjectMembership]
) -> Result:
    """Make one or more users members of the project, with their role and groups."""
    raise NotImplementedError
