"""Users: their factories and the operation."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._create.progress import StepTracker
from dsp_vre._create.progress import ignore_event
from dsp_vre._create.to_result import to_result
from dsp_vre._create.users import read_server_users
from dsp_vre._create.users import write_users
from dsp_vre._sequences import to_tuple
from dsp_vre._server_errors import SERVER_ERRORS
from dsp_vre._server_errors import server_problem
from dsp_vre.clients.group_user_clients_live import UserClientLive
from dsp_vre.models.results import Failure
from dsp_vre.models.results import PartialSuccess
from dsp_vre.models.results import ProgressStep
from dsp_vre.models.texts import Language
from dsp_vre.permissions.models.users import User
from dsp_vre.permissions.models.users import UserAccount

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Sequence

    from dsp_vre.models.results import ProgressEvent
    from dsp_vre.models.results import Result
    from dsp_vre.models.session import Session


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


def add_user(
    session: Session, *, users: User | Sequence[User], on_progress: Callable[[ProgressEvent], None] | None = None
) -> Result:
    """
    Create one or more users on the server. Validates the users first.
    An error of the server before the first write is a `Failure`, during the writes a `PartialSuccess`.
    A user whose username or email is on the server exists: the result reports it as skipped.
    """
    items = (users,) if isinstance(users, User) else to_tuple(users, "users")
    if problems := tuple(problem for item in items for problem in item.validate()):
        return Failure(problems=problems)
    client = UserClientLive(session.server, session.authentication)
    try:
        on_server = read_server_users(client)
    except SERVER_ERRORS as error:
        return Failure(problems=(server_problem(error, session.server),))
    tracker = StepTracker(send=on_progress or ignore_event, step=ProgressStep.USERS, total=len(items))
    tracker.start()
    try:
        step = write_users(items, client, on_server=on_server, on_done=tracker.item_done)
    except SERVER_ERRORS as error:
        return PartialSuccess(failed=(server_problem(error, session.server),))
    return to_result([step])
