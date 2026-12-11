"""The targets of the memberships on the server, and the parts of a membership to write."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from dataclasses import field

from dsp_vre._create.models.server_project_info import ServerUser


@dataclass(frozen=True, kw_only=True)
class MembershipTargets:
    """
    The project, the users and the groups on the server that the memberships refer to, by their names.
    `member_groups` are the IRIs of the groups of each member in the project, the group `ProjectAdmin` included.
    """

    project_iri: str
    shortcode: str
    users: Mapping[str, ServerUser]
    group_iris: Mapping[str, str]
    member_usernames: frozenset[str]
    member_groups: Mapping[str, frozenset[str]] = field(default_factory=dict)


@dataclass(frozen=True, kw_only=True)
class MembershipParts:
    """The parts of a membership to add to the server."""

    member: bool
    admin: bool
    group_iris: tuple[str, ...]

    def is_empty(self) -> bool:
        return not (self.member or self.admin or self.group_iris)
