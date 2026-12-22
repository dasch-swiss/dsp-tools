from typing import Any

import pytest
import requests
import requests_mock
import urllib3

from dsp_vre.vre_results import BadCredentials
from dsp_vre.vre_results import BadCredentialsError
from dsp_vre.vre_results import ConnectionLostError
from dsp_vre.vre_results import DefectError
from dsp_vre.vre_results import Failure
from dsp_vre.vre_results import MalformedAnswerError
from dsp_vre.vre_results import Report
from dsp_vre.vre_results import ServerContext
from dsp_vre.vre_results import ServerError
from dsp_vre.vre_results import Stopped
from dsp_vre.vre_results import UnexpectedStatusError
from dsp_vre.vre_session import connect

SERVER = "http://localhost:3333"
ROUTE = f"{SERVER}/v2/authentication"
CONTEXT = ServerContext(server=SERVER)


def test_connect_returns_a_session_with_the_login(requests_mock: requests_mock.Mocker) -> None:
    requests_mock.post(ROUTE, json={"token": "the-token"})
    session = connect(server=SERVER, email="root@example.com", password="secret").expect()
    assert session.server == SERVER
    login = session.authentication
    assert (login.server, login.email, login.password, login.get_token()) == (
        SERVER,
        "root@example.com",
        "secret",
        "the-token",
    )
    request = requests_mock.last_request
    assert request is not None
    assert request.json() == {"email": "root@example.com", "password": "secret"}
    assert request.headers["User-Agent"].startswith("DSP-VRE/")
    assert "Authorization" not in request.headers


def test_a_session_does_not_show_the_login(requests_mock: requests_mock.Mocker) -> None:
    requests_mock.post(ROUTE, json={"token": "the-token"})
    session = connect(server=SERVER, email="root@example.com", password="secret").expect()
    assert repr(session) == f"Session(server='{SERVER}')"
    assert "secret" not in repr(session.authentication)
    assert "the-token" not in repr(session.authentication)


@pytest.mark.parametrize("status", [400, 401])
def test_bad_credentials(requests_mock: requests_mock.Mocker, status: int) -> None:
    requests_mock.post(ROUTE, status_code=status)
    result = connect(server=SERVER, email="root@example.com", password="wrong")
    assert result == Failure(BadCredentials(context=CONTEXT))
    with pytest.raises(BadCredentialsError):
        result.expect()


@pytest.mark.parametrize(
    ("answer", "defect"),
    [
        ({"exc": requests.ConnectionError}, ConnectionLostError),
        ({"exc": requests.ReadTimeout}, ConnectionLostError),
        ({"exc": urllib3.exceptions.LocationParseError("host")}, ConnectionLostError),
        ({"status_code": 500}, ServerError),
        ({"status_code": 418}, UnexpectedStatusError),
        ({"text": "<html>"}, MalformedAnswerError),
        ({"json": {}}, MalformedAnswerError),
        ({"json": {"token": 1}}, MalformedAnswerError),
    ],
)
def test_a_defect_is_a_stopped_run_with_an_empty_report(
    requests_mock: requests_mock.Mocker, answer: dict[str, Any], defect: type[DefectError]
) -> None:
    requests_mock.post(ROUTE, **answer)
    result = connect(server=SERVER, email="root@example.com", password="secret")
    assert isinstance(result, Failure)
    assert isinstance(result.problem, Stopped)
    assert (result.problem.context, result.problem.report) == (CONTEXT, Report(()))
    assert type(result.problem.cause) is defect
    with pytest.raises(defect) as error:
        result.expect()
    assert error.value is result.problem.cause


@pytest.mark.parametrize(
    ("server", "cause"), [("localhost:3333", "InvalidSchema"), ("", "MissingSchema"), ("http://a..b", "Location")]
)
def test_the_problem_of_a_mistyped_server_names_the_cause(server: str, cause: str) -> None:
    result = connect(server=server, email="root@example.com", password="secret")
    assert isinstance(result, Failure)
    assert cause in result.problem.to_string()
