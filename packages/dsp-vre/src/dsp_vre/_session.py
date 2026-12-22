"""Log in to a DSP server."""

from __future__ import annotations

from dsp_vre._models.contexts import ServerContext
from dsp_vre._models.problem_types import BadCredentials
from dsp_vre._models.problems import ProblemDetails
from dsp_vre._models.results import SummaryFailure
from dsp_vre._models.session import Connected
from dsp_vre._models.session import Session
from dsp_vre._server_errors import SERVER_ERRORS
from dsp_vre._server_errors import server_problem
from dsp_vre.clients.authentication_client_live import AuthenticationClientLive
from dsp_vre.clients.exceptions import BadCredentialsError


def connect(*, server: str, email: str, password: str) -> Connected | SummaryFailure:
    """
    Log in. Bad credentials or an unreachable server return a [`SummaryFailure`][dsp_vre.vre_results.SummaryFailure].

    Args:
        server: The URL of the DSP-API of the server, for example `http://localhost:3333`.
        email: The email of the user account. The username does not work.
        password: The password of the user account.

    Returns:
        [`Connected`][dsp_vre.vre_session.Connected] with the session, or a
        [`SummaryFailure`][dsp_vre.vre_results.SummaryFailure].
    """
    authentication = AuthenticationClientLive(server, email, password)
    try:
        authentication.get_token()
    except BadCredentialsError:
        return SummaryFailure(problems=(ProblemDetails(detail=BadCredentials(), context=ServerContext(server=server)),))
    except SERVER_ERRORS as error:
        return SummaryFailure(problems=(server_problem(error, server),))
    return Connected(session=Session(server=server, authentication=authentication))
