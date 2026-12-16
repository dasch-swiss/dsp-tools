"""Whether a membership names the same user as the server or the input."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

    from dsp_vre._permissions.models.users import ProjectMembership
    from dsp_vre._permissions.models.users import UserAccount


def is_user_mismatch(membership: ProjectMembership, accounts: Iterable[UserAccount]) -> bool:
    """A user has the username or the email of the membership, but not both."""
    accounts = tuple(accounts)
    user = membership.user
    same_username = any(x.username == user.username for x in accounts)
    same_email = any(x.email == user.email for x in accounts)
    return (same_username or same_email) and user not in accounts
