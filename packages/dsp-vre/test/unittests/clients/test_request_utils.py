import json
import logging
from collections.abc import Mapping
from datetime import UTC
from datetime import datetime
from datetime import timedelta
from email.utils import format_datetime
from typing import Any
from unittest.mock import Mock
from unittest.mock import create_autospec
from unittest.mock import patch

import pytest
from requests import ConnectionError as RequestsConnectionError
from requests import ConnectTimeout
from requests import ReadTimeout
from requests import Response
from requests.exceptions import SSLError
from requests.structures import CaseInsensitiveDict
from urllib3.exceptions import MaxRetryError
from urllib3.exceptions import NewConnectionError
from urllib3.exceptions import ProtocolError

from dsp_vre.clients.exceptions import DspApiRequestError
from dsp_vre.clients.request_utils import MAX_ATTEMPTS
from dsp_vre.clients.request_utils import RequestParameters
from dsp_vre.clients.request_utils import ResponseCodeAndText
from dsp_vre.clients.request_utils import is_retryable_error
from dsp_vre.clients.request_utils import is_retryable_response
from dsp_vre.clients.request_utils import log_and_raise_request_exception
from dsp_vre.clients.request_utils import log_request
from dsp_vre.clients.request_utils import log_request_failure_and_sleep
from dsp_vre.clients.request_utils import log_response
from dsp_vre.clients.request_utils import notify_and_raise_timeouts
from dsp_vre.clients.request_utils import parse_api_v3_error
from dsp_vre.clients.request_utils import parse_retry_after
from dsp_vre.clients.request_utils import response_code_and_text
from dsp_vre.clients.request_utils import retry_delay
from dsp_vre.clients.request_utils import send_with_retries


def _make_response(status_code: int, headers: Mapping[str, Any], text: str):
    mock = create_autospec(Response, instance=True)
    mock.status_code = status_code
    mock.headers = headers
    mock.text = text
    try:
        mock.json.return_value = json.loads(text)
    except json.JSONDecodeError as e:
        mock.json.side_effect = e
    return mock


def test_log_request_writes_to_the_standard_logger_of_the_package(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.DEBUG, logger="dsp_vre"):
        log_request(RequestParameters("GET", "http://example.com", 1))
    assert [r.name for r in caplog.records] == ["dsp_vre.clients.request_utils"]
    assert caplog.records[0].getMessage().startswith("REQUEST: ")


def test_notify_and_raise_timeouts_writes_a_notice_and_a_log_record(
    notice_records: list[logging.LogRecord], capsys: pytest.CaptureFixture[str]
) -> None:
    error = TimeoutError("Request timed out")
    with pytest.raises(TimeoutError) as exc_info:
        notify_and_raise_timeouts(error)
    assert [(r.name, r.levelno) for r in notice_records] == [
        ("dsp_vre.notices", logging.INFO),
        ("dsp_vre.clients.request_utils", logging.INFO),
    ]
    assert all("TimeoutError" in r.getMessage() for r in notice_records)
    assert not capsys.readouterr().out
    assert exc_info.value is error


def test_log_request_failure_and_sleep_writes_the_text_once_as_a_log_record_and_once_as_a_notice(
    notice_records: list[logging.LogRecord], capsys: pytest.CaptureFixture[str]
) -> None:
    with (
        patch("dsp_vre.clients.request_utils.time.sleep"),
        patch("dsp_vre.clients.request_utils.random.uniform", return_value=1.0),
    ):
        log_request_failure_and_sleep("Transient Error", retry_counter=2, exc_info=False)
    msg = "Transient Error: Try reconnecting to DSP server, next attempt in 4 seconds..."
    assert [(r.name, r.getMessage()) for r in notice_records] == [
        ("dsp_vre.notices", msg),
        ("dsp_vre.clients.request_utils", msg),
    ]
    assert not capsys.readouterr().out


def test_log_response_debug() -> None:
    response_mock = _make_response(
        200,
        {"Set-Cookie": "KnoraAuthenticationMFYGSLT", "Content-Type": "application/json"},
        json.dumps({"foo": "bar"}),
    )
    expected_output = {
        "status_code": 200,
        "headers": {"Set-Cookie": "***", "Content-Type": "application/json"},
        "content": {"foo": "bar"},
    }
    with patch("dsp_vre.clients.request_utils.logger.debug") as debug_mock:
        log_response(response_mock, status_code=response_mock.status_code)
        debug_mock.assert_called_once_with(f"RESPONSE: {json.dumps(expected_output)}")


def test_log_response_warning() -> None:
    response_mock = _make_response(
        400,
        {"Set-Cookie": "KnoraAuthenticationMFYGSLT", "Content-Type": "application/json"},
        json.dumps({"foo": "bar"}),
    )
    expected_output = {
        "status_code": 400,
        "headers": {"Set-Cookie": "***", "Content-Type": "application/json"},
        "content": {"foo": "bar"},
    }
    with patch("dsp_vre.clients.request_utils.logger.warning") as warning_mock:
        log_response(response_mock, status_code=response_mock.status_code)
        warning_mock.assert_called_once_with(f"RESPONSE: {json.dumps(expected_output)}")


class TestParseApiV3Errors:
    def test_several_errors(self):
        response_json = {
            "message": "complete message",
            "errors": [
                {
                    "code": "code_1",
                    "message": "msg_1",
                    "details": {"iri": "detail_iri_1"},
                },
                {
                    "code": "code_2",
                    "message": "msg_2",
                    "details": {"iri": "detail_iri_2"},
                },
            ],
        }
        json_str = json.dumps(response_json)
        response_mocked = _make_response(404, {}, json_str)
        result = parse_api_v3_error(response_mocked)
        assert result.status_code == 404
        assert result.text == json_str
        assert result.v3_errors is not None
        assert len(result.v3_errors) == 2
        first = next(x for x in result.v3_errors if x.error_code == "code_1")
        assert first.message == "msg_1"
        assert first.details == {"iri": "detail_iri_1"}

        second = next(x for x in result.v3_errors if x.error_code == "code_2")
        assert second.message == "msg_2"
        assert second.details == {"iri": "detail_iri_2"}

    def test_no_error_code(self):
        response_json = {"message": "complete message", "errors": []}
        json_str = json.dumps(response_json)
        response_mocked = _make_response(404, {}, json_str)
        result = parse_api_v3_error(response_mocked)
        assert result.status_code == 404
        assert result.text == json_str
        assert result.v3_errors is None

    def test_not_v3_error_style(self):
        response_message = "Invalid value for: path parameter classIri"
        response_mocked = _make_response(400, {}, response_message)
        result = parse_api_v3_error(response_mocked)
        assert result.status_code == 400
        assert result.text == response_message
        assert result.v3_errors is None


@pytest.fixture
def retries_on(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DSP_VRE_NO_RETRY", raising=False)  # in CI, this variable suppresses the retrying mechanism


def _refused() -> RequestsConnectionError:
    return RequestsConnectionError(MaxRetryError(None, "http://x", NewConnectionError(None, "refused")))  # type: ignore[arg-type]


def _reset_after_send() -> RequestsConnectionError:
    return RequestsConnectionError(ProtocolError("Connection aborted.", ConnectionResetError()))


@pytest.mark.usefixtures("retries_on")
@pytest.mark.parametrize(
    ("method", "response", "expected"),
    [
        ("POST", ResponseCodeAndText(503, "", not_processed=True, retry_after=5), True),
        ("POST", ResponseCodeAndText(503, ""), False),
        ("POST", ResponseCodeAndText(500, "try again later"), False),
        ("PUT", ResponseCodeAndText(502, ""), False),
        ("DELETE", ResponseCodeAndText(503, "", not_processed=True), True),
        ("POST", ResponseCodeAndText(429, ""), True),
        ("POST", ResponseCodeAndText(400, ""), False),
        ("GET", ResponseCodeAndText(503, ""), True),
        ("GET", ResponseCodeAndText(500, ""), True),
        ("GET", ResponseCodeAndText(200, "try again later"), True),
        ("GET", ResponseCodeAndText(404, ""), False),
        ("GET", ResponseCodeAndText(429, ""), True),
        ("GET", ResponseCodeAndText(511, ""), True),
    ],
)
def test_is_retryable_response(method: str, response: ResponseCodeAndText, expected: bool) -> None:
    assert is_retryable_response(method, response) == expected


@pytest.mark.usefixtures("retries_on")
@pytest.mark.parametrize(
    ("method", "error", "expected"),
    [
        ("POST", _refused(), True),
        ("POST", ConnectTimeout(), True),
        ("POST", ConnectionRefusedError(), True),
        ("POST", _reset_after_send(), False),
        ("POST", RequestsConnectionError(), False),
        ("POST", ReadTimeout(), False),
        ("POST", SSLError(MaxRetryError(None, "http://x", NewConnectionError(None, "tls"))), False),  # type: ignore[arg-type]
        ("POST", DspApiRequestError("msg", never_sent=True), True),
        ("POST", DspApiRequestError("msg"), False),
        ("GET", _reset_after_send(), True),
        ("GET", DspApiRequestError("msg"), True),
    ],
)
def test_is_retryable_error(method: str, error: BaseException, expected: bool) -> None:
    assert is_retryable_error(method, error) == expected


def test_no_retry_env_disables_all_retries(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DSP_VRE_NO_RETRY", "true")
    assert not is_retryable_response("POST", ResponseCodeAndText(503, "", not_processed=True))
    assert not is_retryable_response("GET", ResponseCodeAndText(503, ""))
    assert not is_retryable_error("POST", _refused())
    assert not is_retryable_error("GET", _reset_after_send())


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("5", 5.0),
        (" 120 ", 120.0),
        ("Wed, 21 Oct 2015 07:28:00 GMT", 0.0),  # a date in the past means: retry now
        ("soon", None),
        ("-1", None),
        ("86400", 300.0),
        ("9" * 400, 300.0),
        ("²", None),
        ("Wed, 21 Oct 2999 07:28:00 GMT", 300.0),
        ("", None),
        (None, None),
    ],
)
def test_parse_retry_after(value: str | None, expected: float | None) -> None:
    assert parse_retry_after(value) == expected


def test_parse_retry_after_future_http_date() -> None:
    in_one_minute = format_datetime(datetime.now(UTC) + timedelta(seconds=60), usegmt=True)
    result = parse_retry_after(in_one_minute)
    assert result is not None
    assert 55 <= result <= 60


def test_response_code_and_text_reads_the_retry_headers() -> None:
    response = _make_response(503, CaseInsensitiveDict({"dsp-not-processed": "true", "Retry-After": "5"}), "")
    assert response_code_and_text(response) == ResponseCodeAndText(503, "", None, not_processed=True, retry_after=5.0)


def test_response_code_and_text_without_retry_headers() -> None:
    response = _make_response(503, CaseInsensitiveDict(), "")
    assert response_code_and_text(response) == ResponseCodeAndText(503, "")


def test_retry_delay_is_the_longer_of_backoff_and_retry_after() -> None:
    with patch("dsp_vre.clients.request_utils.random.uniform", return_value=1.0):
        assert retry_delay(1, 5) == 5
        assert retry_delay(16, 5) == 16
        assert retry_delay(2, None) == 2


def test_retry_delay_never_undercuts_retry_after() -> None:
    delays = [retry_delay(4, 5) for _ in range(200)]
    assert min(delays) >= 5
    assert max(delays) <= 5 * 1.3


def test_retry_delay_jitter_only_lengthens_the_backoff() -> None:
    delays = [retry_delay(10, None) for _ in range(200)]
    assert all(10 <= x <= 13 for x in delays)
    assert len(set(delays)) > 1


def test_log_and_raise_request_exception_keeps_the_cause() -> None:
    err = _refused()
    with pytest.raises(DspApiRequestError) as exc_info:
        log_and_raise_request_exception(err)
    assert exc_info.value.__cause__ is err
    assert exc_info.value.never_sent


def test_log_and_raise_request_exception_after_send() -> None:
    with pytest.raises(DspApiRequestError) as exc_info:
        log_and_raise_request_exception(_reset_after_send())
    assert not exc_info.value.never_sent


def _sent(*outcomes: Any) -> Mock:
    def response(outcome: Any) -> Any:
        if isinstance(outcome, BaseException):
            return outcome
        status_code, headers = outcome
        return Mock(status_code=status_code, ok=status_code < 400, text="", headers=CaseInsensitiveDict(headers))

    return Mock(side_effect=[response(x) for x in outcomes])


NOT_PROCESSED_HEADERS = {"DSP-Not-Processed": "true", "Retry-After": "5"}


@pytest.mark.usefixtures("retries_on")
class TestSendWithRetries:
    def test_not_processed_503_is_sent_again(self) -> None:
        send = _sent((503, NOT_PROCESSED_HEADERS), (200, {}))
        with patch("dsp_vre.clients.request_utils.time.sleep") as sleep_mock:
            response = send_with_retries("POST", send)
        assert response.status_code == 200
        assert send.call_count == 2
        assert sleep_mock.call_args.args[0] >= 5

    def test_write_503_without_header_is_returned_at_once(self) -> None:
        send = _sent((503, {}), (200, {}))
        with patch("dsp_vre.clients.request_utils.time.sleep") as sleep_mock:
            response = send_with_retries("POST", send)
        assert response.status_code == 503
        assert send.call_count == 1
        sleep_mock.assert_not_called()

    def test_read_503_is_sent_again(self) -> None:
        send = _sent((503, {}), (200, {}))
        with patch("dsp_vre.clients.request_utils.time.sleep"):
            response = send_with_retries("GET", send)
        assert response.status_code == 200

    def test_refused_write_is_sent_again(self) -> None:
        send = _sent(_refused(), (200, {}))
        with patch("dsp_vre.clients.request_utils.time.sleep"):
            response = send_with_retries("POST", send)
        assert response.status_code == 200

    def test_write_reset_after_send_is_raised(self) -> None:
        reset = _reset_after_send()
        send = _sent(reset, (200, {}))
        with patch("dsp_vre.clients.request_utils.time.sleep"):
            with pytest.raises(RequestsConnectionError) as exc_info:
                send_with_retries("POST", send)
        assert exc_info.value is reset
        assert send.call_count == 1

    def test_last_attempt_is_returned(self) -> None:
        send = _sent(*[(503, NOT_PROCESSED_HEADERS)] * MAX_ATTEMPTS)
        with patch("dsp_vre.clients.request_utils.time.sleep"):
            response = send_with_retries("POST", send)
        assert response.status_code == 503
        assert send.call_count == MAX_ATTEMPTS
