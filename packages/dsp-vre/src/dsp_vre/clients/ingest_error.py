from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from requests import Response

MAX_FALLBACK_MESSAGE_LENGTH = 200


@dataclass(frozen=True)
class IngestErrorDetails:
    """
    The details of an error answer of the DSP-INGEST service.

    Attributes:
        status_code: The HTTP status code of the answer
        correlation_id: The error ID that the server logged for this error, if the answer has one
        error_code: The machine-readable error code of the server, if the answer has one
        message: The message of the server, or the start of the body if the body has an unknown format
    """

    status_code: int | None
    correlation_id: str | None
    error_code: str | None
    message: str

    def describe(self) -> str:
        """
        Describes the error in one line, with the error ID and the code if they exist.

        Returns:
            The description
        """
        parts = []
        if self.correlation_id:
            parts.append(f"error ID {self.correlation_id}")
        if self.error_code:
            parts.append(f"code {self.error_code}")
        if parts:
            return f"({', '.join(parts)}): {self.message}"
        if self.status_code:
            return f"(HTTP {self.status_code}): {self.message}"
        return self.message


def parse_ingest_error(response: Response) -> IngestErrorDetails:
    """
    Reads the error details from a non-ok answer of the DSP-INGEST service.

    As of 2026-12, the server answers 422 and 500 with `correlation_id`, `error_code` and `message`,
    and 400 with a list `errors` of `argument` and `reason`.
    A proxy or an old server may answer with a body that is not JSON.

    Args:
        response: The non-ok response

    Returns:
        The details of the error
    """
    status_code = response.status_code
    try:
        body: Any = response.json()
    except ValueError:
        body = None
    if isinstance(body, dict):
        message = body.get("message")
        if isinstance(message, str):
            return IngestErrorDetails(
                status_code=status_code,
                correlation_id=_optional_str(body.get("correlation_id")),
                error_code=_optional_str(body.get("error_code")),
                message=message,
            )
        errors = body.get("errors")
        if isinstance(errors, list) and errors and all(_is_argument_error(x) for x in errors):
            msg = "; ".join(f"{x['argument']}: {x['reason']}" for x in errors)
            return IngestErrorDetails(status_code=status_code, correlation_id=None, error_code=None, message=msg)
    fallback = response.text.strip()[:MAX_FALLBACK_MESSAGE_LENGTH] or response.reason or ""
    return IngestErrorDetails(status_code=status_code, correlation_id=None, error_code=None, message=fallback)


def _optional_str(value: Any) -> str | None:
    return value if isinstance(value, str) and value else None


def _is_argument_error(item: Any) -> bool:
    return isinstance(item, dict) and isinstance(item.get("argument"), str) and isinstance(item.get("reason"), str)
