from __future__ import annotations

import json
import logging
import os
import time
import warnings
from dataclasses import dataclass
from dataclasses import field
from http import HTTPStatus
from importlib.metadata import version
from typing import Any
from typing import Literal
from typing import Never

from requests import ReadTimeout
from requests import RequestException
from requests import Response

from dsp_vre.clients.client_warnings import DspVreUnexpectedStatusCodeWarning
from dsp_vre.clients.exceptions import DspApiRequestError

logger = logging.getLogger(__name__)
# Messages for the user of a long operation, for example a retry. The caller decides where to show them.
# Write them only with notify(), which also writes the log record of the event.
_notices = logging.getLogger("dsp_vre.notices")
_notices.propagate = False
_notices.addHandler(logging.NullHandler())

USER_AGENT = f"DSP-VRE/{version('dsp-vre')}"


@dataclass
class ResponseCodeAndText:
    status_code: int
    text: str
    v3_errors: list[ApiV3ErrorDetails] | None = None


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
        dumpobj["data"] = _mask_passwords(params.data)
    if params.files:
        dumpobj["files"] = [x.file_name for x in params.files.files]
    logger.debug(f"REQUEST: {json.dumps(dumpobj, cls=SetEncoder)}")


def _mask_passwords(value: Any) -> Any:
    """A copy of the payload that is safe to log. A password can be at any depth."""
    if isinstance(value, dict):
        return {k: "***" if "password" in str(k).lower() else _mask_passwords(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_mask_passwords(x) for x in value]
    return value


def log_response(response: Response, status_code: int, include_response_content: bool = True) -> None:
    """Log the response of a request."""
    dumpobj: dict[str, Any] = {
        "status_code": response.status_code,
        "headers": sanitize_headers(dict(response.headers)) if response.headers else "",
    }
    if include_response_content:
        try:
            dumpobj["content"] = response.json()
        except (ValueError, RecursionError):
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
        if key.lower() == "authorization" and value.startswith("Bearer "):
            return "Bearer ***"
        if key.lower() == "set-cookie":
            return "***"
        return value

    return {k: _mask(k, v) for k, v in headers.items()}


def notify(module_logger: logging.Logger, msg: str, level: int = logging.INFO, exc_info: bool = False) -> None:
    """Show the message to the user of a long operation (logger "dsp_vre.notices"), and log it once."""
    _notices.info(msg)
    module_logger.log(level, msg, exc_info=exc_info)


def log_request_failure_and_sleep(reason: str, retry_counter: int, exc_info: bool) -> None:
    """
    Log the reason for a request failure and sleep.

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
    sleep_time = min(2**retry_counter, 300)
    msg = f"{reason}: Try reconnecting to DSP server, next attempt in {sleep_time} seconds..."
    notify(logger, msg, logging.ERROR, exc_info=exc_info)
    time.sleep(sleep_time)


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
    raise DspApiRequestError(msg) from None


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


def should_retry_request(response: ResponseCodeAndText) -> bool:
    """Returns the decision if a retry of a request is sensible."""
    retriable_status = _is_retriable_status_code(response.status_code)
    try_again_later = "try again later" in response.text.lower()
    return (retriable_status or try_again_later) and not retries_are_off()


def retries_are_off() -> bool:
    """Returns True if DSP_VRE_NO_RETRY=true turns off all retry loops (the test workflows set it)."""
    return os.getenv("DSP_VRE_NO_RETRY") == "true"


def _is_retriable_status_code(status_code: int) -> bool:
    in_500_range = is_server_error(status_code)
    rate_limiting = status_code == HTTPStatus.TOO_MANY_REQUESTS
    return in_500_range or rate_limiting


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
    return ResponseCodeAndText(response.status_code, response.text, v3_errors)
