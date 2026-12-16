"""Users: their factories."""

from __future__ import annotations

from dsp_vre._models.texts import Language
from dsp_vre._permissions.models.users import User
from dsp_vre._permissions.models.users import UserAccount


def user_account(*, username: str, email: str) -> UserAccount:
    """Refer to a user on the server by username and email."""
    return UserAccount(username=username, email=email)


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
