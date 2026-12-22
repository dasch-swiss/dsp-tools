"""The roles of the user of the session."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True)
class UserRights:
    """`admin_of` has the IRI of each project that the user is a project admin of."""

    is_system_admin: bool
    admin_of: frozenset[str]
