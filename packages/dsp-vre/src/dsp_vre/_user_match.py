"""Whether a membership names the same user as the server or the input."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

    from dsp_vre.models.complete_input import UserAccount
    from dsp_vre.permissions.models.users import ProjectMembership


def is_user_mismatch(membership: ProjectMembership, accounts: Iterable[UserAccount]) -> bool:
    """A user has the username or the email of the membership, but not both."""
    accounts = tuple(accounts)
    same_username = any(x.username == membership.username for x in accounts)
    same_email = any(x.email == membership.email for x in accounts)
    exact = any(x.username == membership.username and x.email == membership.email for x in accounts)
    return (same_username or same_email) and not exact
