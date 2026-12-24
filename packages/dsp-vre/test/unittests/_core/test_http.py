from __future__ import annotations

import logging
from typing import Any

import pytest
import requests
import requests_mock

from dsp_vre._core.http import Method
from dsp_vre._core.http import call
from dsp_vre._core.http import reading
from dsp_vre._core.models.answer import Answer
from dsp_vre._core.models.errors import ConnectionLostError
from dsp_vre._core.models.errors import MalformedAnswerError
from dsp_vre._core.models.errors import NotLoggedInError
from dsp_vre._core.models.errors import ServerError
from dsp_vre._core.models.login import Login
from dsp_vre._models.session import Session

SERVER = "http://localhost:3333"
URL = f"{SERVER}/path"
LOGIN_URL = f"{SERVER}/v2/authentication"
READ: Method = "GET"
WRITES: list[Method] = ["POST", "PUT", "DELETE"]


@pytest.fixture
def session() -> Session:
    login = Login(server=SERVER, email="root@example.com", password="secret", token="old")
    return Session(server=SERVER, authentication=login)


def _requests(mocker: requests_mock.Mocker) -> list[tuple[str, str, str | None]]:
    return [(x.method, x.url, x.headers.get("Authorization")) for x in mocker.request_history]


@pytest.mark.parametrize(("status", "ok"), [(200, True), (204, True), (400, False), (403, False), (404, False)])
def test_a_status_is_an_answer(requests_mock: requests_mock.Mocker, session: Session, status: int, ok: bool) -> None:
    requests_mock.get(URL, status_code=status, text="body")
    answer = call(session, "GET", "/path")
    assert answer == Answer(status=status, body="body")
    assert answer.ok is ok


def test_the_request(requests_mock: requests_mock.Mocker, session: Session) -> None:
    requests_mock.post(URL)
    call(session, "POST", "/path", payload={"label": "Bücher"}, headers={"X-Extra": "x"})
    request = requests_mock.last_request
    assert request is not None
    assert request.json() == {"label": "Bücher"}
    assert request.headers["Authorization"] == "Bearer old"
    assert request.headers["Content-Type"] == "application/json; charset=UTF-8"
    assert request.headers["User-Agent"].startswith("DSP-VRE/")
    assert request.headers["X-Extra"] == "x"
    assert request.timeout is not None


def test_a_text_without_a_charset_is_utf_8(requests_mock: requests_mock.Mocker, session: Session) -> None:
    requests_mock.get(URL, content="Bücher".encode(), headers={"Content-Type": "text/turtle"})
    assert call(session, "GET", "/path").body == "Bücher"


@pytest.mark.parametrize("method", [READ, *WRITES])
@pytest.mark.parametrize("error", [requests.ConnectionError, requests.ReadTimeout])
def test_no_answer_is_a_lost_connection_and_no_request_is_sent_again(
    requests_mock: requests_mock.Mocker, session: Session, method: Method, error: type[requests.RequestException]
) -> None:
    requests_mock.register_uri(method, URL, exc=error)
    with pytest.raises(ConnectionLostError):
        call(session, method, "/path")
    assert requests_mock.call_count == 1


@pytest.mark.parametrize("method", [READ, *WRITES])
@pytest.mark.parametrize("status", [500, 503, 520])
def test_a_5xx_is_a_server_error_and_no_request_is_sent_again(
    requests_mock: requests_mock.Mocker, session: Session, method: Method, status: int
) -> None:
    requests_mock.register_uri(method, URL, status_code=status, json={"message": "no"})
    with pytest.raises(ServerError, match=f"{method} {URL}: .* {status}: no"):
        call(session, method, "/path")
    assert requests_mock.call_count == 1


def test_a_read_after_a_401_is_sent_again_with_a_new_token(
    requests_mock: requests_mock.Mocker, session: Session
) -> None:
    requests_mock.get(URL, [{"status_code": 401}, {"text": "body"}])
    requests_mock.post(LOGIN_URL, json={"token": "new"})
    assert call(session, "GET", "/path") == Answer(status=200, body="body")
    assert _requests(requests_mock) == [
        ("GET", URL, "Bearer old"),
        ("POST", LOGIN_URL, None),
        ("GET", URL, "Bearer new"),
    ]


def test_a_read_with_two_401_is_not_logged_in(requests_mock: requests_mock.Mocker, session: Session) -> None:
    requests_mock.get(URL, status_code=401)
    requests_mock.post(LOGIN_URL, json={"token": "new"})
    with pytest.raises(NotLoggedInError):
        call(session, "GET", "/path")
    assert [x[0] for x in _requests(requests_mock)] == ["GET", "POST", "GET"]


@pytest.mark.parametrize("method", WRITES)
def test_a_write_after_a_401_is_not_sent_again_but_the_next_request_has_a_new_token(
    requests_mock: requests_mock.Mocker, session: Session, method: Method
) -> None:
    requests_mock.register_uri(method, URL, [{"status_code": 401}, {"text": "body"}])
    requests_mock.post(LOGIN_URL, json={"token": "new"})
    with pytest.raises(NotLoggedInError):
        call(session, method, "/path")
    assert call(session, method, "/path") == Answer(status=200, body="body")
    assert _requests(requests_mock) == [
        (method, URL, "Bearer old"),
        ("POST", LOGIN_URL, None),
        (method, URL, "Bearer new"),
    ]


@pytest.mark.parametrize(
    ("login_answer", "defect"),
    [
        ({"status_code": 401}, NotLoggedInError),
        ({"exc": requests.ConnectionError}, ConnectionLostError),
        ({"status_code": 500}, ServerError),
        ({"json": {}}, MalformedAnswerError),
    ],
)
def test_a_failed_new_login_is_a_defect(
    requests_mock: requests_mock.Mocker, session: Session, login_answer: dict[str, Any], defect: type[Exception]
) -> None:
    requests_mock.get(URL, status_code=401)
    requests_mock.post(LOGIN_URL, **login_answer)
    with pytest.raises(defect):
        call(session, "GET", "/path")
    assert session.authentication.get_token() == "old"


def test_the_log_has_no_secret(
    requests_mock: requests_mock.Mocker, session: Session, caplog: pytest.LogCaptureFixture
) -> None:
    requests_mock.get(URL, [{"status_code": 401}, {"text": "body"}])
    requests_mock.post(LOGIN_URL, json={"token": "new-token"})
    session.authentication.token = "old-token"
    with caplog.at_level(logging.DEBUG, logger="dsp_vre"):
        call(session, "GET", "/path")
    assert URL in caplog.text
    assert not [x for x in ("secret", "old-token", "new-token") if x in caplog.text]


def test_an_exception_of_a_parser_is_a_defect() -> None:
    raised = KeyError("a")
    with pytest.raises(MalformedAnswerError, match="not valid Turtle") as error, reading("Turtle"):
        raise raised
    assert error.value.__cause__ is raised
