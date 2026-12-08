"""Log in to a DSP server."""

from __future__ import annotations

from dsp_vre.clients.authentication_client_live import AuthenticationClientLive
from dsp_vre.clients.exceptions import BadCredentialsError
from dsp_vre.clients.exceptions import DspApiRequestError
from dsp_vre.clients.exceptions import FatalNonOkApiResponseCodeError
from dsp_vre.models.contexts import ServerContext
from dsp_vre.models.problem_types import BadCredentials
from dsp_vre.models.problem_types import ProblemType
from dsp_vre.models.problem_types import RejectedByServer
from dsp_vre.models.problem_types import ServerUnreachable
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.results import Failure
from dsp_vre.models.session import Connected
from dsp_vre.models.session import Session


def connect(*, server: str, email: str, password: str) -> Connected | Failure:
    """Log in. Bad credentials or an unreachable server return a `Failure`."""
    authentication = AuthenticationClientLive(server, email, password)
    try:
        authentication.get_token()
    except BadCredentialsError:
        return _failure(BadCredentials(), server)
    except DspApiRequestError:
        return _failure(ServerUnreachable(), server)
    except FatalNonOkApiResponseCodeError as error:
        return _failure(RejectedByServer(reason=str(error)), server)
    return Connected(session=Session(server=server, authentication=authentication))


def _failure(detail: ProblemType, server: str) -> Failure:
    return Failure(problems=(ProblemDetails(detail=detail, context=ServerContext(server=server)),))
