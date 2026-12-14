import io
import json

import pytest
from requests import Response

from dsp_vre.clients.ingest_error import IngestErrorDetails
from dsp_vre.clients.ingest_error import parse_ingest_error


def _response(status_code: int, body: str | bytes, reason: str = "") -> Response:
    res = Response()
    res.status_code = status_code
    res.raw = io.BytesIO(body.encode() if isinstance(body, str) else body)
    res.reason = reason
    return res


def test_parse_422_body() -> None:
    body = json.dumps({"correlation_id": "abc-1", "error_code": "unsupported_file_type", "message": "Bad type"})
    result = parse_ingest_error(_response(422, body))
    assert result == IngestErrorDetails(422, "abc-1", "unsupported_file_type", "Bad type")


def test_parse_replaces_control_characters() -> None:
    body = json.dumps({"correlation_id": "id\n1", "error_code": "c", "message": "a\x1b[2Jb\r\nforged line"})
    result = parse_ingest_error(_response(422, body))
    assert result == IngestErrorDetails(422, "id 1", "c", "a [2Jb forged line")


def test_parse_limits_the_message_length() -> None:
    body = json.dumps({"correlation_id": "id", "error_code": "c", "message": "x" * 1000})
    result = parse_ingest_error(_response(500, body))
    assert result.message == "x" * 500


def test_parse_400_with_two_errors() -> None:
    body = json.dumps(
        {"errors": [{"argument": "filename", "reason": "too long"}, {"argument": "path", "reason": "bad"}]}
    )
    result = parse_ingest_error(_response(400, body))
    assert result == IngestErrorDetails(400, None, None, "filename: too long; path: bad")


def test_parse_non_json_body_is_truncated() -> None:
    result = parse_ingest_error(_response(502, "  " + "x" * 300 + "  "))
    assert result == IngestErrorDetails(502, None, None, "x" * 200)


def test_parse_empty_body_uses_reason() -> None:
    result = parse_ingest_error(_response(503, "", reason="Service Unavailable"))
    assert result == IngestErrorDetails(503, None, None, "Service Unavailable")


def test_parse_empty_body_and_reason() -> None:
    result = parse_ingest_error(_response(503, ""))
    assert result == IngestErrorDetails(503, None, None, "")


@pytest.mark.parametrize(
    ("body", "expected_message"),
    [
        ("[1, 2]", "[1, 2]"),
        ('{"errors": []}', '{"errors": []}'),
        ('{"message": 5}', '{"message": 5}'),
        ('{"errors": [{"argument": "a"}]}', '{"errors": [{"argument": "a"}]}'),
    ],
)
def test_parse_unexpected_json_falls_back_to_text(body: str, expected_message: str) -> None:
    result = parse_ingest_error(_response(422, body))
    assert result == IngestErrorDetails(422, None, None, expected_message)


def test_parse_empty_correlation_id_becomes_none() -> None:
    body = json.dumps({"correlation_id": "", "error_code": "", "message": "msg"})
    result = parse_ingest_error(_response(422, body))
    assert result == IngestErrorDetails(422, None, None, "msg")


def test_describe_all_parts() -> None:
    assert IngestErrorDetails(422, "id1", "c1", "msg").describe() == "(error ID id1, code c1): msg"


def test_describe_only_id() -> None:
    assert IngestErrorDetails(500, "id1", None, "msg").describe() == "(error ID id1): msg"


def test_describe_only_code() -> None:
    assert IngestErrorDetails(422, None, "c1", "msg").describe() == "(code c1): msg"


def test_describe_http_fallback() -> None:
    assert IngestErrorDetails(400, None, None, "msg").describe() == "(HTTP 400): msg"


def test_describe_plain_message() -> None:
    assert IngestErrorDetails(None, None, None, "msg").describe() == "msg"


def test_label_without_answer_is_none() -> None:
    assert IngestErrorDetails(None, None, None, "msg").label() is None
