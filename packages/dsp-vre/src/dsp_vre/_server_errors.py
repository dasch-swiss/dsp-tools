"""The errors of the clients that an operation returns as a problem, not as an exception."""

from __future__ import annotations

from dsp_vre._models.contexts import ServerContext
from dsp_vre._models.problem_types import RejectedByServer
from dsp_vre._models.problem_types import ServerProblem
from dsp_vre._models.problem_types import ServerUnreachable
from dsp_vre._models.problems import ProblemDetails
from dsp_vre.clients.exceptions import BadCredentialsError
from dsp_vre.clients.exceptions import DspApiRequestError
from dsp_vre.clients.exceptions import FatalNonOkApiResponseCodeError
from dsp_vre.clients.exceptions import PermanentConnectionError

SERVER_ERRORS = (BadCredentialsError, DspApiRequestError, PermanentConnectionError, FatalNonOkApiResponseCodeError)


def server_problem(error: Exception, server: str) -> ProblemDetails[ServerProblem]:
    """A lost connection is `ServerUnreachable`. Each other error is `RejectedByServer` with the message."""
    if isinstance(error, DspApiRequestError | PermanentConnectionError):
        detail: ServerProblem = ServerUnreachable()
    else:
        detail = RejectedByServer(reason=str(error))
    return ProblemDetails(detail=detail, context=ServerContext(server=server))
