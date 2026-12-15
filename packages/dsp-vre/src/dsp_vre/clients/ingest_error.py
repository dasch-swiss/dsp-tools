import csv
import io
from dataclasses import dataclass
from typing import Any

import regex
from requests import Response

MAX_FALLBACK_MESSAGE_LENGTH = 200
MAX_MESSAGE_LENGTH = 500
MAX_ID_LENGTH = 128
_FAILED_FILES_CSV_COLUMNS = ("original", "error_code", "message", "correlation_id")
_CONTROL_CHARACTERS = regex.compile(r"[\x00-\x1f\x7f-\x9f]+")


@dataclass(frozen=True)
class IngestErrorDetails:
    """
    The details of an error answer of the DSP-INGEST service.

    Attributes:
        status_code: The HTTP status code of the answer, if there was an answer
        correlation_id: The error ID that the server logged for this error, if the answer has one
        error_code: The machine-readable error code of the server, if the answer has one
        message: The message of the server, or the start of the body if the body has an unknown format
    """

    status_code: int | None
    correlation_id: str | None
    error_code: str | None
    message: str

    def label(self) -> str | None:
        """
        Names the error ID and the code, or the HTTP status if the answer has neither.

        Returns:
            For example "(error ID abc, code decode_failed)" or "(HTTP 502)", or None if there was no answer
        """
        parts = []
        if self.correlation_id:
            parts.append(f"error ID {self.correlation_id}")
        if self.error_code:
            parts.append(f"code {self.error_code}")
        if parts:
            return f"({', '.join(parts)})"
        if self.status_code:
            return f"(HTTP {self.status_code})"
        return None

    def describe(self, subject: str | None = None) -> str:
        """
        Describes the error in one line, with the error ID and the code if they exist.

        Args:
            subject: What failed, for example a file path. It comes before the error ID and the code.

        Returns:
            For example "<subject> (error ID abc, code decode_failed): <message>"
        """
        head = " ".join(part for part in (subject, self.label()) if part)
        return f"{head}: {self.message}" if head else self.message


def parse_ingest_error(response: Response) -> IngestErrorDetails:
    """
    Reads the error details from a non-ok answer of the DSP-INGEST service.

    As of 2026-12, the server answers 422 and 500 with `correlation_id`, `error_code` and `message`,
    and 400 with a list `errors` of `argument` and `reason`.
    A proxy or an older server may answer with a body that is not JSON.
    The texts are printed on the terminal, so control characters are replaced and the length is limited.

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
                message=_clean(message, MAX_MESSAGE_LENGTH),
            )
        errors = body.get("errors")
        if isinstance(errors, list) and errors and all(_is_argument_error(x) for x in errors):
            msg = "; ".join(f"{x['argument']}: {x['reason']}" for x in errors)
            return IngestErrorDetails(status_code, None, None, _clean(msg, MAX_MESSAGE_LENGTH))
    fallback = _clean(response.text, MAX_FALLBACK_MESSAGE_LENGTH) or response.reason or ""
    return IngestErrorDetails(status_code, None, None, fallback)


@dataclass(frozen=True)
class FailedIngestFile:
    """A file that the server could not ingest, with the details of the failure."""

    original: str
    details: IngestErrorDetails


def parse_failed_files_csv(text: str) -> list[FailedIngestFile] | None:
    """
    Reads the failed.csv of a bulk ingest, which has one row per failed file.
    The texts are printed on the terminal, so control characters are replaced and the length is limited.

    Args:
        text: The content of failed.csv

    Returns:
        The failed files, or None if the header is not `_FAILED_FILES_CSV_COLUMNS` or the CSV is malformed
    """
    reader = csv.DictReader(io.StringIO(text))
    try:
        if reader.fieldnames is None or tuple(reader.fieldnames) != _FAILED_FILES_CSV_COLUMNS:
            return None
        rows = list(reader)
    except csv.Error:
        return None
    return [
        FailedIngestFile(
            original=_clean(row["original"] or "", MAX_MESSAGE_LENGTH),
            details=IngestErrorDetails(
                status_code=None,
                correlation_id=_optional_str(row["correlation_id"]),
                error_code=_optional_str(row["error_code"]),
                message=_clean(row["message"] or "", MAX_MESSAGE_LENGTH),
            ),
        )
        for row in rows
    ]


def _clean(text: str, max_length: int) -> str:
    return _CONTROL_CHARACTERS.sub(" ", text).strip()[:max_length]


def _optional_str(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    return _clean(value, MAX_ID_LENGTH) or None


def _is_argument_error(item: object) -> bool:
    return isinstance(item, dict) and isinstance(item.get("argument"), str) and isinstance(item.get("reason"), str)
