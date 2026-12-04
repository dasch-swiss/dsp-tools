from __future__ import annotations

import json
import logging
import os
import random
import time
import warnings
from collections.abc import Callable
from collections.abc import Mapping
from dataclasses import dataclass
from dataclasses import field
from datetime import UTC
from datetime import datetime
from email.utils import parsedate_to_datetime
from http import HTTPStatus
from importlib.metadata import version
from typing import Any
from typing import Literal
from typing import Never

from requests import ConnectionError as RequestsConnectionError
from requests import ConnectTimeout
from requests import JSONDecodeError
from requests import ReadTimeout
from requests import RequestException
from requests import Response
from requests.exceptions import ProxyError
from requests.exceptions import SSLError
from urllib3.exceptions import ConnectTimeoutError
from urllib3.exceptions import MaxRetryError

from dsp_vre.clients.client_warnings import DspVreUnexpectedStatusCodeWarning
from dsp_vre.clients.exceptions import DspApiRequestError

logger = logging.getLogger(__name__)
# Messages for the user of a long operation, for example a retry. The caller decides where to show them.
# Write them only with notify(), which also writes the log record of the event.
_notices = logging.getLogger("dsp_vre.notices")
_notices.propagate = False
_notices.addHandler(logging.NullHandler())

USER_AGENT = f"DSP-VRE/{version('dsp-vre')}"

# DSP-API and the DSP edge set this header on a refusal: the request was not processed, so a write may be resent.
NOT_PROCESSED_HEADER = "DSP-Not-Processed"
_SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
_MAX_BACKOFF_SECONDS = 300
MAX_ATTEMPTS = 24


@dataclass
class ResponseCodeAndText:
    status_code: int
    text: str
    v3_errors: list[ApiV3ErrorDetails] | None = None
    not_processed: bool = False
    retry_after: float | None = None


def response_code_and_text(response: Response, v3_errors: list[ApiV3ErrorDetails] | None = None) -> ResponseCodeAndText:
    """Keep what a caller needs of a non-ok response, including whether the request may be resent."""
    headers: Mapping[str, str] = response.headers
    not_processed = headers.get(NOT_PROCESSED_HEADER)
    return ResponseCodeAndText(
        response.status_code,
        response.text,
        v3_errors,
        not_processed=isinstance(not_processed, str) and not_processed.strip().lower() == "true",
        retry_after=parse_retry_after(headers.get("Retry-After")),
    )


def parse_retry_after(value: str | None) -> float | None:
    """
    Return the seconds a Retry-After header value asks to wait (delay-seconds or HTTP date), or None.
    The result is capped at the longest backoff, so that a server cannot make the client wait for days.
    """
    if not isinstance(value, str) or not value.strip():
        return None
    value = value.strip()
    if value.isascii() and value.isdigit():
        return min(float(value), _MAX_BACKOFF_SECONDS)
    try:
        retry_at = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    if retry_at.tzinfo is None:
        retry_at = retry_at.replace(tzinfo=UTC)
    return min(max((retry_at - datetime.now(UTC)).total_seconds(), 0.0), _MAX_BACKOFF_SECONDS)


@dataclass
class ApiV3ErrorDetails:
    error_code: str
    message: str
    details: dict[str, str]


@dataclass
class PostFiles:
    """One or more files to be uploaded in a POST request."""

    files: list[PostFile]

    def to_dict(self) -> dict[str, tuple[str, Any, str] | tuple[str, Any]]:
        return {x.file_name: x.to_tuple() for x in self.files}


@dataclass
class PostFile:
    file_name: str
    fileobj: Any
    content_type: str | None = None

    def to_tuple(self) -> tuple[str, Any, str] | tuple[str, Any]:
        if self.content_type:
            return self.file_name, self.fileobj, self.content_type
        return self.file_name, self.fileobj


class SetEncoder(json.JSONEncoder):
    """Encoder used to serialize objects to JSON that would by default not be serializable"""

    def default(self, o: Any) -> Any:
        """Return a serializable object for o"""
        if isinstance(o, set):
            return list(o)
        return json.JSONEncoder.default(self, o)


@dataclass
class RequestParameters:
    method: Literal["POST", "GET", "PUT", "DELETE"]
    url: str
    timeout: int
    data: dict[str, Any] | None = None
    data_serialized: bytes | None = field(init=False, default=None)
    headers: dict[str, str] | None = None
    files: PostFiles | None = None

    def __post_init__(self) -> None:
        self.data_serialized = self._serialize_payload(self.data)

    def _serialize_payload(self, payload: dict[str, Any] | None) -> bytes | None:
        # If data is not encoded as bytes, issues can occur with non-ASCII characters,
        # where the content-length of the request will turn out to be different from the actual length.
        return json.dumps(payload, cls=SetEncoder, ensure_ascii=False).encode("utf-8") if payload else None

    def as_kwargs(self) -> dict[str, Any]:
        kwargs = {
            "method": self.method,
            "url": self.url,
            "timeout": self.timeout,
            "data": self.data_serialized,
            "headers": self.headers,
        }
        if self.files:
            kwargs["files"] = self.files.to_dict()
        return kwargs


def log_request(params: RequestParameters, extra_headers: dict[str, Any] | None = None) -> None:
    """Logs the request."""
    dumpobj = {
        "method": params.method,
        "url": params.url,
        "timeout": params.timeout,
    }
    headers_to_log = {}
    if extra_headers:
        headers_to_log = extra_headers
    if params.headers:
        headers_to_log = headers_to_log | params.headers
    dumpobj["headers"] = sanitize_headers(headers_to_log)
    if params.data:
        data = params.data.copy()
        if "password" in data:
            data["password"] = "***"
        dumpobj["data"] = data
    if params.files:
        dumpobj["files"] = [x.file_name for x in params.files.files]
    logger.debug(f"REQUEST: {json.dumps(dumpobj, cls=SetEncoder)}")


def log_response(response: Response, status_code: int, include_response_content: bool = True) -> None:
    """Log the response of a request."""
    dumpobj: dict[str, Any] = {
        "status_code": response.status_code,
        "headers": sanitize_headers(dict(response.headers)) if response.headers else "",
    }
    if include_response_content:
        try:
            dumpobj["content"] = response.json()
        except JSONDecodeError:
            dumpobj["content"] = response.text
    else:
        dumpobj["content"] = "too big to be logged"
    log_str = f"RESPONSE: {json.dumps(dumpobj)}"

    debug_log_levels = [HTTPStatus.OK, HTTPStatus.ACCEPTED, HTTPStatus.NO_CONTENT]

    if status_code in debug_log_levels:
        logger.debug(log_str)
    else:
        logger.warning(log_str)


def sanitize_headers(headers: dict[str, str | bytes]) -> dict[str, str]:
    """Remove sensitive information from request headers."""

    def _mask(key: str, value: str | bytes) -> str:
        if isinstance(value, bytes):
            value = value.decode("utf-8")
        if key == "Authorization" and value.startswith("Bearer "):
            return "Bearer ***"
        if key == "Set-Cookie":
            return "***"
        return value

    return {k: _mask(k, v) for k, v in headers.items()}


def notify(module_logger: logging.Logger, msg: str, level: int = logging.INFO, exc_info: bool = False) -> None:
    """Show the message to the user of a long operation (logger "dsp_vre.notices"), and log it once."""
    _notices.info(msg)
    module_logger.log(level, msg, exc_info=exc_info)


def log_request_failure_and_sleep(
    reason: str, retry_counter: int, exc_info: bool, retry_after: float | None = None
) -> None:
    """
    Log the reason for a request failure and sleep.
    The sleep is the backoff below, or the Retry-After of the server if that is longer, with jitter (see retry_delay).

    The table is before jitter and Retry-After.

    =============  ================  =============================
    retry_counter  seconds to sleep  cumulative waiting time (min)
    =============  ================  =============================
    0              1                 0
    1              2                 0
    2              4                 0
    3              8                 0
    4              16                0
    5              32                1
    6              64                2
    7              128               4
    8              256               9
    9              300               14
    10             300               19
    11             300               24
    12             300               29
    15             300               44
    18             300               59
    24             300               89
    30             300               119
    =============  ================  =============================
    """
    sleep_time = retry_delay(min(2**retry_counter, _MAX_BACKOFF_SECONDS), retry_after)
    msg = f"{reason}: Try reconnecting to DSP server, next attempt in {sleep_time:.0f} seconds..."
    notify(logger, msg, logging.ERROR, exc_info=exc_info)
    time.sleep(sleep_time)


def retry_delay(backoff: float, retry_after: float | None) -> float:
    """
    Seconds to wait before a retry: the longer of the backoff and the server's Retry-After, plus 0-30 % jitter.
    The jitter only lengthens the wait, so a retry never comes earlier than the backoff or the Retry-After;
    it keeps many clients from retrying in lock-step against a server that has just started.
    """
    delay = backoff * random.uniform(1.0, 1.3)  # noqa: S311 (not for cryptography)
    if retry_after is not None:
        delay = max(delay, retry_after * random.uniform(1.0, 1.3))  # noqa: S311 (not for cryptography)
    return delay


def notify_and_raise_timeouts(error: TimeoutError | ReadTimeout) -> Never:
    """Write a notice about the timeout, then re-raise it."""
    notify(logger, f"A '{error.__class__.__name__}' occurred during the connection to the DSP server.")
    raise error


def log_and_raise_request_exception(error: RequestException) -> Never:
    """Log an exception of the requests library, and raise it as DspApiRequestError."""
    msg = (
        f"During an API call the following exception occurred. "
        "Please contact support@dasch.swiss with the log file "
        "if you required help resolving the issue.\n"
        f"Original exception name: {error.__class__.__name__}\n"
    )
    if error.request:
        msg += f"Original request: {error.request.method} {error.request.url}"
    logger.exception(msg)
    raise DspApiRequestError(msg, never_sent=connection_never_established(error)) from error


def log_and_warn_unexpected_non_ok_response(status_code: int, response_text: str) -> None:
    """Log and warn about an API response with a status code that the client does not handle."""
    resp_txt = response_text[:400] if len(response_text) > 400 else response_text
    msg = (
        "We got an unexpected API response during the following request. "
        "Please contact DaSCH support (at support@dasch.swiss) with your log file "
        "so that we can handle this more gracefully in the future.\n"
        f"Response status code: {status_code}\n"
        f"Original Message: {resp_txt}"
    )
    logger.warning(msg)
    warnings.warn(DspVreUnexpectedStatusCodeWarning(msg))


def is_retryable_response(method: str, response: ResponseCodeAndText) -> bool:
    """
    Whether a request that got this non-ok response may be sent again.

    A read is retried on a 5xx, a 429 or a "try again later".
    A write (any other method) may already have been processed by the server,
    so it is retried only on a 429 or on a response that says it was not processed (DSP-Not-Processed: true).
    """
    if _retries_off():
        return False
    if response.status_code == HTTPStatus.TOO_MANY_REQUESTS:
        return True
    if method.upper() in _SAFE_METHODS:
        return is_server_error(response.status_code) or "try again later" in response.text.lower()
    return response.not_processed


def is_retryable_error(method: str, error: BaseException) -> bool:
    """
    Whether a request that failed with this exception may be sent again.

    A read is always retried.
    A write is retried only if no connection to the server was established (see connection_never_established):
    after a reset or a read timeout, the server may have processed it.
    """
    if _retries_off():
        return False
    return method.upper() in _SAFE_METHODS or connection_never_established(error)


def connection_never_established(error: BaseException) -> bool:
    """
    True if the request failed before a connection to the server existed (refused, unresolvable, connect timeout),
    so that no byte of it reached the server. TLS and proxy failures do not count: they may happen after the send.
    """
    if isinstance(error, DspApiRequestError):
        return error.never_sent
    if isinstance(error, (SSLError, ProxyError)):
        return False
    if isinstance(error, (ConnectTimeout, ConnectionRefusedError)):
        return True
    if not isinstance(error, RequestsConnectionError) or not error.args:
        return False
    reason = error.args[0]
    if isinstance(reason, MaxRetryError):
        reason = reason.reason
    return isinstance(reason, ConnectTimeoutError)  # NewConnectionError is a subclass


def send_with_retries(method: str, send: Callable[[], Response]) -> Response:
    """
    Send a request, and send it again while is_retryable_error or is_retryable_response allow it,
    at most MAX_ATTEMPTS times, waiting as log_request_failure_and_sleep does.
    `send` builds the whole request on every call, so that a file body is read from its start again.

    Returns:
        the first ok response, the first response that does not allow a retry, or the response of the last attempt

    Raises:
        RequestException: the exception of the last attempt, or of an attempt that does not allow a retry
    """
    for retry_counter in range(MAX_ATTEMPTS - 1):
        try:
            response = send()
        except RequestException as err:
            if not is_retryable_error(method, err):
                raise
            log_request_failure_and_sleep("Connection Error raised", retry_counter, exc_info=True)
            continue
        if response.ok:
            return response
        result = response_code_and_text(response)
        if not is_retryable_response(method, result):
            return response
        log_request_failure_and_sleep("Transient Error", retry_counter, exc_info=False, retry_after=result.retry_after)
    return send()


def _retries_off() -> bool:
    return os.getenv("DSP_VRE_NO_RETRY") == "true"  # set in the test workflows in .github/workflows/


def is_server_error(status_code: int) -> bool:
    """Return True if the status code is in the range of server errors (5xx)."""
    return HTTPStatus.INTERNAL_SERVER_ERROR <= status_code <= HTTPStatus.NETWORK_AUTHENTICATION_REQUIRED


def parse_api_v3_error(response: Response) -> ResponseCodeAndText:
    """Parse the error details of an API v3 response, if it has any."""
    v3_errors = None
    try:
        error_list = response.json()["errors"]
        if error_list:
            v3_errors = [
                ApiV3ErrorDetails(
                    error_code=err["code"],
                    message=err["message"],
                    details=err.get("details", {}),
                )
                for err in error_list
            ]
    except (json.decoder.JSONDecodeError, KeyError):
        pass
    return response_code_and_text(response, v3_errors)
