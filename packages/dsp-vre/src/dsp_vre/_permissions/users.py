"""Users: their factories."""

from __future__ import annotations

from dsp_vre._models.texts import Language
from dsp_vre._permissions.models.users import User
from dsp_vre._permissions.models.users import UserAccount


def user_account(*, username: str, email: str) -> UserAccount:
    """
    Refer to a user on the server by username and email.

    Args:
        username: The username of the user on the server.
        email: The email of the user on the server.

    Returns:
        The user account.
    """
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
    """
    Build a user.

    Args:
        username: The username of the user.
        email: The email of the user.
        given_name: The given name of the user.
        family_name: The family name of the user.
        password: The password of the user.
        language: The preferred language of the user.

    Returns:
        The user.
    """
    return User(
        username=username,
        email=email,
        given_name=given_name,
        family_name=family_name,
        password=password,
        language=language,
    )
