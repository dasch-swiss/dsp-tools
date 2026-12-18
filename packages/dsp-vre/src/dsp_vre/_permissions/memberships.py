"""Project memberships: their factory."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._permissions.models.users import ProjectMembership
from dsp_vre._permissions.models.users import UserAccount
from dsp_vre._sequences import to_tuple

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre._permissions.models.users import ProjectRole


def membership(*, user: UserAccount, role: ProjectRole, groups: Sequence[str] = ()) -> ProjectMembership:
    """
    Build a project membership.

    Args:
        user: The user on the server.
        role: The project role of the user.
        groups: The names of the custom groups of the project that the user joins.

    Returns:
        The membership.
    """
    return ProjectMembership(user=user, role=role, groups=to_tuple(groups, "groups"))
