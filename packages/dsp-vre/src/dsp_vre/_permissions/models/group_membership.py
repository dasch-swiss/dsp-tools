"""One custom group of one user: a part of a membership that has its own write."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre._permissions.models.users import UserAccount


@dataclass(frozen=True, kw_only=True)
class GroupMembership:
    """The user joins the custom group with the name `group`."""

    group: str
    user: UserAccount
