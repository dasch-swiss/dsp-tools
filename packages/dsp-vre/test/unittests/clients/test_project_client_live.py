from http import HTTPStatus
from typing import Any
from unittest.mock import Mock
from unittest.mock import patch

import pytest
import requests
from requests_mock import ANY as requests_mock_any
from requests_mock import Mocker

from dsp_vre.clients import AuthenticationClient
from dsp_vre.clients.exceptions import BadCredentialsError
from dsp_vre.clients.exceptions import DspApiRequestError
from dsp_vre.clients.exceptions import FatalNonOkApiResponseCodeError
from dsp_vre.clients.exceptions import ProjectNotFoundError
from dsp_vre.clients.project_client_live import ProjectClientLive
from dsp_vre.clients.request_utils import ResponseCodeAndText


@pytest.fixture
def api_url() -> str:
    return "http://localhost:3333"


@pytest.fixture
def mock_auth_client() -> Mock:
    mock = Mock(spec=AuthenticationClient)
    mock.server = "http://localhost:3333"
    mock.get_token.return_value = "test-token-123"
    return mock


@pytest.fixture
def project_client(api_url: str, mock_auth_client) -> ProjectClientLive:
    return ProjectClientLive(server=api_url, auth=mock_auth_client)


@pytest.fixture
def project_info() -> dict[str, Any]:
    return {
        "shortcode": "0003",
        "shortname": "test-proj",
        "longname": "Long Project Name",
        "description": [{"value": "project description", "language": "en"}],
        "keywords": ["Test"],
        "status": True,
        "selfjoin": False,
    }


class TestProjectGetIri:
    def test_get_project_iri_success(self, project_client: ProjectClientLive) -> None:
        mock_response = Mock(status_code=200, ok=True, headers={})
        mock_response.json.return_value = {
            "project": {
                "id": "http://rdfh.ch/projects/0001",
                "shortcode": "0001",
                "shortname": "test-project",
            }
        }
        with patch("dsp_vre.clients.project_client_live.requests.get", return_value=mock_response) as mock_get:
            result = project_client.get_project_iri("0001")
        assert result == "http://rdfh.ch/projects/0001"
        assert mock_get.call_args[0][0] == f"{project_client.server}/admin/projects/shortcode/0001"

    def test_get_project_iri_not_found(self, project_client: ProjectClientLive) -> None:
        mock_response = Mock(status_code=404, ok=False, headers={}, text="")
        mock_response.json.return_value = {}
        with patch("dsp_vre.clients.project_client_live.requests.get", return_value=mock_response):
            with pytest.raises(ProjectNotFoundError):
                project_client.get_project_iri("9999")

    def test_get_project_iri_timeout(self, project_client: ProjectClientLive) -> None:
        with patch("dsp_vre.clients.project_client_live.requests.get", side_effect=requests.ReadTimeout("Timeout")):
            with pytest.raises(DspApiRequestError):
                project_client.get_project_iri("0001")

    def test_get_project_iri_other_error(self, project_client: ProjectClientLive) -> None:
        mock_response = Mock(status_code=500, ok=False, headers={}, text="Internal Server Error")
        mock_response.json.return_value = {}
        with patch("dsp_vre.clients.project_client_live.requests.get", return_value=mock_response):
            with pytest.raises(FatalNonOkApiResponseCodeError):
                project_client.get_project_iri("0001")


class TestGetProjectShortname:
    def test_success(self, project_client: ProjectClientLive) -> None:
        mock_response = Mock(status_code=200, ok=True, headers={})
        mock_response.json.return_value = {"project": {"id": "http://rdfh.ch/projects/0001", "shortname": "test-proj"}}
        with patch("dsp_vre.clients.project_client_live.requests.get", return_value=mock_response) as mock_get:
            result = project_client.get_project_shortname("0001")
        assert result == "test-proj"
        assert mock_get.call_args[0][0] == f"{project_client.server}/admin/projects/shortcode/0001"

    def test_not_found(self, project_client: ProjectClientLive) -> None:
        mock_response = Mock(status_code=404, ok=False, headers={}, text="")
        mock_response.json.return_value = {}
        with patch("dsp_vre.clients.project_client_live.requests.get", return_value=mock_response):
            with pytest.raises(ProjectNotFoundError):
                project_client.get_project_shortname("9999")

    def test_timeout(self, project_client: ProjectClientLive) -> None:
        with patch("dsp_vre.clients.project_client_live.requests.get", side_effect=requests.ReadTimeout("Timeout")):
            with pytest.raises(DspApiRequestError):
                project_client.get_project_shortname("0001")

    def test_other_error(self, project_client: ProjectClientLive) -> None:
        mock_response = Mock(status_code=500, ok=False, headers={}, text="Internal Server Error")
        mock_response.json.return_value = {}
        with patch("dsp_vre.clients.project_client_live.requests.get", return_value=mock_response):
            with pytest.raises(FatalNonOkApiResponseCodeError):
                project_client.get_project_shortname("0001")


class TestGetDefaultDataAuthorship:
    def test_present(self, project_client: ProjectClientLive) -> None:
        mock_response = Mock(status_code=200, ok=True, headers={})
        mock_response.json.return_value = {
            "project": {"id": "http://rdfh.ch/projects/0001", "defaultDataAuthorship": ["Daisy Duck", "Donald Duck"]}
        }
        with patch("dsp_vre.clients.project_client_live.requests.get", return_value=mock_response) as mock_get:
            result = project_client.get_default_data_authorship("0001")
        assert result == ["Daisy Duck", "Donald Duck"]
        assert mock_get.call_args[0][0] == f"{project_client.server}/admin/projects/shortcode/0001"

    def test_absent_returns_empty(self, project_client: ProjectClientLive) -> None:
        mock_response = Mock(status_code=200, ok=True, headers={})
        mock_response.json.return_value = {"project": {"id": "http://rdfh.ch/projects/0001"}}
        with patch("dsp_vre.clients.project_client_live.requests.get", return_value=mock_response):
            result = project_client.get_default_data_authorship("0001")
        assert result == []

    def test_not_found(self, project_client: ProjectClientLive) -> None:
        mock_response = Mock(status_code=404, ok=False, headers={}, text="")
        mock_response.json.return_value = {}
        with patch("dsp_vre.clients.project_client_live.requests.get", return_value=mock_response):
            with pytest.raises(ProjectNotFoundError):
                project_client.get_default_data_authorship("9999")


class TestPostNewProject:
    def test_good(self, project_client: ProjectClientLive, project_info: dict[str, Any]) -> None:
        mock_response = Mock(status_code=HTTPStatus.OK.value, ok=True, headers={})
        mock_response.json.return_value = {
            "project": {
                "id": "http://rdfh.ch/projects/0003",
                "shortcode": "0003",
                "shortname": "test-proj",
            }
        }
        with patch("dsp_vre.clients.project_client_live.requests.post", return_value=mock_response) as mock_post:
            result = project_client.post_new_project(project_info)
        assert result == "http://rdfh.ch/projects/0003"
        assert mock_post.call_args.args[0] == f"{project_client.server}/admin/projects"

    def test_exception(self, project_client: ProjectClientLive, project_info: dict[str, Any]) -> None:
        with patch("dsp_vre.clients.project_client_live.requests.post", side_effect=requests.ReadTimeout("Timeout")):
            with pytest.raises(DspApiRequestError):
                project_client.post_new_project(project_info)

    def test_bad_credentials(self, project_client: ProjectClientLive, project_info: dict[str, Any]) -> None:
        mock_response = Mock(status_code=HTTPStatus.FORBIDDEN.value, ok=False, headers={}, text="Forbidden")
        mock_response.json.return_value = {}
        with patch("dsp_vre.clients.project_client_live.requests.post", return_value=mock_response):
            with pytest.raises(BadCredentialsError):
                project_client.post_new_project(project_info)

    def test_non_ok(self, project_client: ProjectClientLive, project_info: dict[str, Any]) -> None:
        mock_response = Mock(
            status_code=HTTPStatus.INTERNAL_SERVER_ERROR.value, ok=False, headers={}, text="Internal Server Error"
        )
        mock_response.json.return_value = {}
        with patch("dsp_vre.clients.project_client_live.requests.post", return_value=mock_response):
            result = project_client.post_new_project(project_info)
        assert isinstance(result, ResponseCodeAndText)
        assert result.status_code == HTTPStatus.INTERNAL_SERVER_ERROR
        assert result.text == "Internal Server Error"


if __name__ == "__main__":
    pytest.main([__file__])


class TestSetRestrictedView:
    def test_posts_the_payload(self, project_client: ProjectClientLive, requests_mock: Mocker) -> None:
        url = "http://localhost:3333/admin/projects/shortcode/0854/RestrictedViewSettings"
        requests_mock.post(url, status_code=200, json={})
        project_client.set_restricted_view("0854", {"watermark": True})
        assert requests_mock.request_history[0].json() == {"watermark": True}

    def test_lacking_permissions(self, project_client: ProjectClientLive, requests_mock: Mocker) -> None:
        requests_mock.post(requests_mock_any, status_code=HTTPStatus.FORBIDDEN)
        with pytest.raises(BadCredentialsError):
            project_client.set_restricted_view("0854", {"watermark": True})

    def test_other_error(self, project_client: ProjectClientLive, requests_mock: Mocker) -> None:
        requests_mock.post(requests_mock_any, status_code=HTTPStatus.BAD_REQUEST, text="no")
        with pytest.raises(FatalNonOkApiResponseCodeError):
            project_client.set_restricted_view("0854", {"size": "pct:0"})
