"""Users: their factory and the operation."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre.models.texts import Language
from dsp_vre.permissions.models.users import User

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre.models.results import Result
    from dsp_vre.models.session import Session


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
    return User(
        username=username,
        email=email,
        given_name=given_name,
        family_name=family_name,
        password=password,
        language=language,
    )


def add_user(session: Session, *, users: User | Sequence[User]) -> Result:
    """Create one or more users on the server."""
    raise NotImplementedError
