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
    Build a membership for [`add_membership`][dsp_vre.vre_permissions.add_membership].

    Args:
        user: A user on the server, from [`user_account`][dsp_vre.vre_permissions.user_account]. Run
            [`add_user`][dsp_vre.vre_permissions.add_user] first.
        role: The project role of the user.
        groups: The names of the custom groups that the user joins. Run [`add_group`][dsp_vre.vre_permissions.add_group]
            first.

    Returns:
        The membership.
    """
    return ProjectMembership(user=user, role=role, groups=to_tuple(groups, "groups"))
