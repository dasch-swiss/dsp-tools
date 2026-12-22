from unittest.mock import Mock
from unittest.mock import patch

from dsp_vre.clients.exceptions import BadCredentialsError
from dsp_vre.clients.exceptions import DspApiRequestError
from dsp_vre.clients.exceptions import FatalNonOkApiResponseCodeError
from dsp_vre.vre_results import BadCredentials
from dsp_vre.vre_results import ProblemDetails
from dsp_vre.vre_results import RejectedByServer
from dsp_vre.vre_results import ServerContext
from dsp_vre.vre_results import ServerUnreachable
from dsp_vre.vre_results import SummaryFailure
from dsp_vre.vre_session import Connected
from dsp_vre.vre_session import connect

SERVER = "http://localhost:3333"


@patch("dsp_vre._session.AuthenticationClientLive")
def test_connect_returns_a_session_with_the_logged_in_client(mock_auth_class: Mock) -> None:
    auth = mock_auth_class.return_value
    result = connect(server=SERVER, email="root@example.com", password="test")
    assert isinstance(result, Connected)
    assert result.session.server == SERVER
    assert result.session.authentication is auth
    mock_auth_class.assert_called_once_with(SERVER, "root@example.com", "test")
    mock_auth_class.return_value.get_token.assert_called_once_with()


@patch("dsp_vre._session.AuthenticationClientLive")
def test_connect_with_bad_credentials_returns_a_failure(mock_auth_class: Mock) -> None:
    mock_auth_class.return_value.get_token.side_effect = BadCredentialsError("rejected")
    result = connect(server=SERVER, email="root@example.com", password="wrong")
    assert result == SummaryFailure(
        problems=(ProblemDetails(detail=BadCredentials(), context=ServerContext(server=SERVER)),)
    )


@patch("dsp_vre._session.AuthenticationClientLive")
def test_connect_to_an_unreachable_server_returns_a_failure(mock_auth_class: Mock) -> None:
    mock_auth_class.return_value.get_token.side_effect = DspApiRequestError("no connection")
    result = connect(server=SERVER, email="root@example.com", password="test")
    assert result == SummaryFailure(
        problems=(ProblemDetails(detail=ServerUnreachable(), context=ServerContext(server=SERVER)),)
    )


def test_session_does_not_show_the_authentication() -> None:
    with patch("dsp_vre._session.AuthenticationClientLive"):
        result = connect(server=SERVER, email="root@example.com", password="test")
    assert isinstance(result, Connected)
    assert repr(result.session) == f"Session(server='{SERVER}')"


@patch("dsp_vre._session.AuthenticationClientLive")
def test_connect_with_an_unexpected_answer_returns_a_failure(mock_auth_class: Mock) -> None:
    error = FatalNonOkApiResponseCodeError(f"{SERVER}/v2/authentication", 500, "Internal Server Error")
    mock_auth_class.return_value.get_token.side_effect = error
    result = connect(server=SERVER, email="root@example.com", password="test")
    assert result == SummaryFailure(
        problems=(ProblemDetails(detail=RejectedByServer(reason=str(error)), context=ServerContext(server=SERVER)),)
    )
