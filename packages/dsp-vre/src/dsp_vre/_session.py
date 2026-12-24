"""Log in to a DSP server."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._core.http import log_in
from dsp_vre._core.models.login import Login
from dsp_vre._core.models.results import Failure
from dsp_vre._core.models.results import Success
from dsp_vre._core.run import read_or_stop
from dsp_vre._models.contexts import ServerContext
from dsp_vre._models.session import Session

if TYPE_CHECKING:
    from typing import Never

    from dsp_vre._core.models.problems import BadCredentials
    from dsp_vre._core.models.problems import Stopped
    from dsp_vre._core.models.results import Result


def connect(*, server: str, email: str, password: str) -> Result[Session, BadCredentials | Stopped[Never, Never]]:
    """
    Log in.

    Args:
        server: The URL of the DSP-API of the server, for example `http://localhost:3333`.
        email: The email of the user account. The username does not work.
        password: The password of the user account.

    Returns:
        A [`Success`][dsp_vre.vre_results.Success] with the [`Session`][dsp_vre.vre_session.Session], or a
        [`Failure`][dsp_vre.vre_results.Failure]. The problem is [`BadCredentials`][dsp_vre.vre_results.BadCredentials]
        if the server did not accept
        the email and the password. It is [`Stopped`][dsp_vre.vre_results.Stopped] if the server gave no answer, or an
        answer that is no login.
        The report of [`Stopped`][dsp_vre.vre_results.Stopped] is always empty, because `connect` writes nothing.
    """
    token = read_or_stop(ServerContext(server=server), lambda: log_in(server=server, email=email, password=password))
    if isinstance(token, Failure):
        return token
    login = Login(server=server, email=email, password=password, token=token.value)
    return Success(Session(server=server, authentication=login))
