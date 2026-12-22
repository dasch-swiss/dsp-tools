"""The users and the custom groups on the server, which the writes of a membership need."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from dsp_vre._permissions.models.users import UserAccount


@dataclass(frozen=True, kw_only=True)
class UserHandle:
    """
    The known value of one user: `read_user` gives it after the check that the username and the email belong together.
    `server` and `account` say where the IRI is valid.
    """

    server: str
    account: UserAccount
    iri: str


@dataclass(frozen=True, kw_only=True)
class GroupHandles:
    """
    The known value of all custom groups of one project: `read_groups` gives it.
    `iris` has the name of each group as key. `server` and `shortcode` say where the IRIs are valid.
    """

    server: str
    shortcode: str
    iris: Mapping[str, str]
