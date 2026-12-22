"""The primitives of the users: each function creates one user, or reads one."""

from __future__ import annotations

from typing import TYPE_CHECKING
from typing import Literal
from urllib.parse import quote

from dsp_vre._core.http import call
from dsp_vre._core.models.problems import NotFound
from dsp_vre._core.models.problems import RequiredRole
from dsp_vre._core.models.problems import UserMismatch
from dsp_vre._core.models.results import Created
from dsp_vre._core.models.results import Failure
from dsp_vre._core.models.results import Success
from dsp_vre._core.refusals import ABSENT
from dsp_vre._core.refusals import known_answer
from dsp_vre._core.refusals import refused_create
from dsp_vre._models.contexts import UserContext
from dsp_vre._permissions.models.handles import UserHandle

if TYPE_CHECKING:
    from dsp_vre._core.models.answer import JsonObject
    from dsp_vre._core.models.problems import AlreadyExists
    from dsp_vre._core.models.results import Result
    from dsp_vre._models.session import Session
    from dsp_vre._permissions.models.problems import UserProblem
    from dsp_vre._permissions.models.users import User
    from dsp_vre._permissions.models.users import UserAccount


def create_user(session: Session, user: User) -> Result[Created, AlreadyExists | UserProblem]:
    """
    Create the user, without a project. Needs a system admin or an admin of any project.
    A user exists if a user on the server has its username or its email. If two users have them, `AlreadyExists` has the
    IRI of the one with the username.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    context = user.as_context()
    payload = {
        "username": user.username,
        "email": user.email,
        "givenName": user.given_name,
        "familyName": user.family_name,
        "password": user.password,
        "lang": user.language.name.lower(),
        "status": True,
        "systemAdmin": False,
    }
    answer = call(session, "POST", "/admin/users", payload=payload)
    if answer.ok:
        return Success(Created(context=context, iri=answer.json().text("user", "id")))

    def find_iri() -> str | None:
        found = _find_user(session, "username", user.username) or _find_user(session, "email", user.email)
        return found.text("id") if found else None

    return refused_create(answer, context, find_iri, needs=RequiredRole.PROJECT_ADMIN)


def read_user(session: Session, account: UserAccount) -> Result[UserHandle, NotFound | UserMismatch]:
    """
    Read the handle of the user that has both the username and the email. Needs no right.

    The server shows the email of a user only to a system admin and to the user.
    For another caller, the primitive also reads by the email, and compares the IRIs of the two users.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    by_username = _find_user(session, "username", account.username)
    if by_username and by_username.text("email") == account.email:
        return Success(UserHandle(server=session.server, account=account, iri=by_username.text("id")))
    by_email = _find_user(session, "email", account.email)
    if by_username and by_email and by_username.text("id") == by_email.text("id"):
        return Success(UserHandle(server=session.server, account=account, iri=by_username.text("id")))
    context = UserContext(username=account.username)
    if by_username or by_email:
        return Failure(
            UserMismatch(
                context=context,
                email=account.email,
                username_exists=by_username is not None,
                email_exists=by_email is not None,
            )
        )
    return Failure(NotFound(context=context))


def _find_user(session: Session, key: Literal["username", "email"], value: str) -> JsonObject | None:
    answer = known_answer(call(session, "GET", f"/admin/users/{key}/{quote(value, safe='')}"), *ABSENT)
    return answer.json().nested("user") if answer.ok else None
