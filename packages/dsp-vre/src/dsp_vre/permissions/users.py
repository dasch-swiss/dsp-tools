"""Users: their factory and the operation."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre.texts import Language

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre.permissions.models.users import User
    from dsp_vre.results import Result
    from dsp_vre.session import Session


def user(
    *,
    username: str,
    email: str,
    given_name: str,
    family_name: str,
    password: str,
    language: Language = Language.EN,
) -> User:
    """Build a user."""
    raise NotImplementedError


def add_user(session: Session, *, users: User | Sequence[User]) -> Result:
    """Create one or more users on the server."""
    raise NotImplementedError
