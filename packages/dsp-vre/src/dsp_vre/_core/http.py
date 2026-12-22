"""
The requests of the primitives, and the login.

The functions know no route except the login, and no workflow. The primitive decides what an answer means.
They do not send a request again after a lost connection or a 5xx.
"""

from __future__ import annotations

import logging
from contextlib import contextmanager
from http import HTTPStatus
from typing import TYPE_CHECKING
from typing import Any
from typing import Literal

import requests
import urllib3

from dsp_vre._core.models.answer import Answer
from dsp_vre._core.models.errors import ConnectionLostError
from dsp_vre._core.models.errors import MalformedAnswerError
from dsp_vre._core.models.errors import NotLoggedInError
from dsp_vre._core.models.errors import ServerError
from dsp_vre._core.models.errors import UnexpectedStatusError
from dsp_vre._core.models.problems import BadCredentials
from dsp_vre._core.models.results import Failure
from dsp_vre._core.models.results import Success
from dsp_vre._models.contexts import ServerContext
from dsp_vre.clients.request_utils import USER_AGENT
from dsp_vre.clients.request_utils import RequestParameters
from dsp_vre.clients.request_utils import log_request
from dsp_vre.clients.request_utils import log_response

if TYPE_CHECKING:
    from collections.abc import Iterator

    from dsp_vre._core.models.login import Login
    from dsp_vre._core.models.results import Result
    from dsp_vre._models.session import Session

type Method = Literal["GET", "POST", "PUT", "DELETE"]

logger = logging.getLogger(__name__)

TIMEOUT = 60


def call(
    session: Session,
    method: Method,
    path: str,
    *,
    payload: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
) -> Answer:
    """
    Send one request with the login of the session. `path` starts with a slash.

    After a 401, the function logs in again one time, so that the session has a valid token for the next request.
    It then sends only a read again. A 401 is no proof that the server did not process a write.

    Raises:
        ConnectionLostError: The server gave no answer.
        NotLoggedInError: The server did not accept the login of the session (401).
        ServerError: The server answered 5xx.
        InternalError: The package does not understand the answer to the new login.
    """
    answer = _send_logged_in(session, method, path, payload, headers)
    if answer.status == HTTPStatus.UNAUTHORIZED:
        _renew_token(session.authentication)
        if method == "GET":
            answer = _send_logged_in(session, method, path, payload, headers)
    if answer.status == HTTPStatus.UNAUTHORIZED:
        raise NotLoggedInError(f"{method} {session.server}{path}: {answer.to_string()}")
    return answer


def log_in(*, server: str, email: str, password: str) -> Result[str, BadCredentials]:
    """
    Get a token for the credentials.

    Raises:
        ConnectionLostError: The server gave no answer.
        ServerError: The server answered 5xx.
        UnexpectedStatusError: The package does not know the status code.
        MalformedAnswerError: The answer has no token.
    """
    url = f"{server}/v2/authentication"
    parameters = RequestParameters(
        "POST", url, TIMEOUT, {"email": email, "password": password}, _all_headers({}, has_payload=True)
    )
    # the answer holds the token, thus its body does not go into the log
    answer = _send(parameters, log_body=False)
    if answer.status in (HTTPStatus.BAD_REQUEST, HTTPStatus.UNAUTHORIZED):
        return Failure(BadCredentials(context=ServerContext(server=server)))
    if not answer.ok:
        raise UnexpectedStatusError(f"POST {url}: {answer.to_string()}")
    return Success(answer.json().text("token"))


@contextmanager
def reading(what: str) -> Iterator[None]:
    """
    Wrap each call of a parser on an answer, for example the RDF parser. `what` names the format for the message.

    Raises:
        MalformedAnswerError: The parser raised an exception.
    """
    try:
        yield
    except Exception as error:  # rdflib has no common base class for the exceptions of its parsers
        raise MalformedAnswerError(f"The answer of the server is not valid {what}: {error}") from error


def _renew_token(login: Login) -> None:
    result = log_in(server=login.server, email=login.email, password=login.password)
    if isinstance(result, Failure):
        raise NotLoggedInError(f"The new login failed. {result.problem.to_string()}")
    login.token = result.value


def _send_logged_in(
    session: Session, method: Method, path: str, payload: dict[str, Any] | None, headers: dict[str, str] | None
) -> Answer:
    all_headers = _all_headers(
        {"Authorization": f"Bearer {session.authentication.get_token()}", **(headers or {})},
        has_payload=bool(payload),
    )
    return _send(RequestParameters(method, f"{session.server}{path}", TIMEOUT, payload, all_headers))


def _all_headers(headers: dict[str, str], *, has_payload: bool) -> dict[str, str]:
    content_type = {"Content-Type": "application/json; charset=UTF-8"} if has_payload else {}
    return {"User-Agent": USER_AGENT, **content_type, **headers}


def _send(parameters: RequestParameters, *, log_body: bool = True) -> Answer:
    log_request(parameters)
    place = f"{parameters.method} {parameters.url}"
    try:
        response = requests.request(
            parameters.method,
            parameters.url,
            data=parameters.data_serialized,
            headers=parameters.headers,
            timeout=parameters.timeout,
        )
    # requests does not wrap each exception of urllib3, for example the one for a host name that is not valid
    except (requests.RequestException, urllib3.exceptions.HTTPError) as error:
        message = f"{place}: the server gave no answer ({type(error).__name__})."
        logger.warning(message, exc_info=True)
        raise ConnectionLostError(message) from error
    log_response(response, response.status_code, include_response_content=log_body)
    answer = Answer(status=response.status_code, body=response.content.decode("utf-8", errors="replace"))
    if answer.status >= HTTPStatus.INTERNAL_SERVER_ERROR:
        raise ServerError(f"{place}: {answer.to_string()}")
    return answer
