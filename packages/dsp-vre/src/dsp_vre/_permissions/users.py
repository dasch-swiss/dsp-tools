"""Users: their factories."""

from __future__ import annotations

from dsp_vre._models.texts import Language
from dsp_vre._permissions.models.users import User
from dsp_vre._permissions.models.users import UserAccount


def user_account(*, username: str, email: str) -> UserAccount:
    """
    Refer to a user on the server by username and email, for `membership`.
    If the username and the email do not belong to one user, the problem of the membership is
    [`UserMismatch`][dsp_vre.vre_results.UserMismatch].

    Args:
        username: The username of the user on the server.
        email: The email of the same user on the server.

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
    Build a user for [`create_users`][dsp_vre.vre_permissions.create_users]. A user has no project. `membership` adds
    the user to a project.

    Args:
        username: 3 to 50 letters, digits, `_`, `-` or `.`. A `_`, `-` or `.` is not at the start or the end,
            and not next to another one.
        email: A valid email address.
        given_name: Not empty.
        family_name: Not empty.
        password: Not empty.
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
