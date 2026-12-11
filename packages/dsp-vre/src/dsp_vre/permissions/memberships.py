"""Project memberships: their factory and the operation."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._sequences import to_tuple
from dsp_vre.permissions.models.users import ProjectMembership
from dsp_vre.permissions.models.users import UserAccount
from dsp_vre.set_up import add_to_project

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre.models.results import Result
    from dsp_vre.models.session import Session
    from dsp_vre.permissions.models.users import ProjectRole


def membership(*, user: UserAccount, role: ProjectRole, groups: Sequence[str] = ()) -> ProjectMembership:
    """Build a project membership."""
    return ProjectMembership(user=user, role=role, groups=to_tuple(groups, "groups"))


def add_membership(
    session: Session, *, shortcode: str, memberships: ProjectMembership | Sequence[ProjectMembership]
) -> Result:
    """
    Make one or more users members of the project, with their role and groups.
    The users and the groups must be on the server. A user on the server must have both the username and the email.
    A membership of a member of the project is skipped.
    `add_to_project()` with only memberships.
    """
    items = (memberships,) if isinstance(memberships, ProjectMembership) else to_tuple(memberships, "memberships")
    return add_to_project(session, shortcode=shortcode, memberships=items)
