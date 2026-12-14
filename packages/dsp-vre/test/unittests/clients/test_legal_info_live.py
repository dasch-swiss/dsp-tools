from http import HTTPStatus
from unittest.mock import Mock
from unittest.mock import patch

import pytest
from requests import RequestException
from requests_mock import ANY as requests_mock_any
from requests_mock import Mocker

from dsp_vre.clients import LegalInfoClientLive
from dsp_vre.clients.exceptions import BadCredentialsError
from dsp_vre.clients.exceptions import DspApiRequestError
from dsp_vre.clients.exceptions import FatalNonOkApiResponseCodeError
from dsp_vre.clients.legal_info_client_live import _is_last_page
from dsp_vre.clients.request_utils import RequestParameters

AUTH = Mock()
AUTH.get_token = Mock(return_value="tkn")


LICENSE_1 = {
    "id": "http://rdfh.ch/1",
    "uri": "https://uri.org/1",
    "labelEn": "label 1",
    "isRecommended": True,
    "isEnabled": True,
}

LICENSE_2 = {
    "id": "http://rdfh.ch/2",
    "uri": "https://uri.org/2",
    "labelEn": "label 2",
    "isRecommended": True,
    "isEnabled": True,
}

DATA_PAGE_1_OF_1 = {
    "data": [
        LICENSE_1,
    ],
    "pagination": {"pageSize": 1, "totalItems": 1, "totalPages": 1, "currentPage": 1},
}

PAGE_1_OF_2 = {"data": [LICENSE_1], "pagination": {"pageSize": 1, "totalItems": 2, "totalPages": 2, "currentPage": 1}}

PAGE_2_OF_2 = {"data": [LICENSE_2], "pagination": {"pageSize": 1, "totalItems": 2, "totalPages": 2, "currentPage": 2}}


class TestPostCopyrightHolders:
    @patch("dsp_vre.clients.legal_info_client_live.log_response")
    @patch("dsp_vre.clients.legal_info_client_live.log_request")
    def test_log_request(self, log_request: Mock, log_response: Mock):  # noqa: ARG002
        client = LegalInfoClientLive("http://api.com", "9999", AUTH)
        url = "http://api.com/admin/projects/shortcode/9999/legal-info/copyright-holders"
        params = RequestParameters(
            method="POST",
            url=url,
            data={"data": ["1"]},
            timeout=60,
        )
        with patch("dsp_vre.clients.legal_info_client_live.requests.post") as post_mock:
            post_mock.return_value = Mock(status_code=200, ok=True)
            response = client._post_and_log_request(url, ["1"])
        assert response.status_code == 200
        assert response.ok
        log_request_call_params = log_request.call_args_list[0].args[0]
        assert isinstance(log_request_call_params, RequestParameters)
        del log_request_call_params.headers
        assert log_request_call_params == params

    @patch("dsp_vre.clients.legal_info_client_live.log_response")
    @patch("dsp_vre.clients.legal_info_client_live.log_request")
    def test_post_ok(self, log_request: Mock, log_response: Mock):  # noqa: ARG002
        client = LegalInfoClientLive("http://api.com", "9999", AUTH)
        url = "http://api.com/admin/projects/shortcode/9999/legal-info/copyright-holders"
        params = RequestParameters(
            method="POST",
            url=url,
            data={"data": ["1"]},
            timeout=60,
            headers={"Content-Type": "application/json", "Authorization": "Bearer tkn"},
        )
        with patch("dsp_vre.clients.legal_info_client_live.requests.post") as post_mock:
            post_mock.return_value = Mock(status_code=200, ok=True)
            client._post_and_log_request(url, ["1"])
            post_mock.assert_called_once_with(
                url=params.url, headers=params.headers, data=params.data_serialized, timeout=params.timeout
            )

    def test_client_post_copyright_holders_lacking_permissions(self):
        client = LegalInfoClientLive("http://api.com", "9999", AUTH)
        expected_response = Mock(status_code=HTTPStatus.FORBIDDEN.value, ok=False)
        client._post_and_log_request = Mock(return_value=expected_response)
        with pytest.raises(BadCredentialsError):
            client.post_copyright_holders(["1"])

    def test_client_post_copyright_holders_unknown_status_code(self):
        client = LegalInfoClientLive("http://api.com", "9999", AUTH)
        expected_response = Mock(status_code=404, ok=False, text="Not Found")
        client._post_and_log_request = Mock(return_value=expected_response)
        with pytest.raises(FatalNonOkApiResponseCodeError):
            client.post_copyright_holders(["1"])

    def test_client_post_copyright_holders_request_exception(self):
        client = LegalInfoClientLive("http://api.com", "9999", AUTH)
        request_error = RequestException("Connection timeout")
        client._post_and_log_request = Mock(side_effect=request_error)
        with pytest.raises(DspApiRequestError):
            client.post_copyright_holders(["1"])


class TestGetEnabledLicenses:
    def test_get_enabled_license_page(self):
        client = LegalInfoClientLive("http://api.com", "9999", AUTH)
        first_response = Mock(status_code=200, ok=True)
        first_response.json.return_value = PAGE_1_OF_2
        second_response = Mock(status_code=200, ok=True)
        second_response.json.return_value = PAGE_2_OF_2
        with patch.object(
            LegalInfoClientLive,
            attribute="_get_one_license_page",
            side_effect=[first_response, second_response],
        ):
            response = client.get_licenses_of_a_project()
            assert response == [LICENSE_1, LICENSE_2]

    def test_get_enabled_license_page_no_license(self):
        client = LegalInfoClientLive("http://api.com", "9999", AUTH)
        get_mock = Mock(
            status_code=200,
            ok=True,
        )
        get_mock.json.return_value = {
            "data": [],
            "pagination": {"pageSize": 0, "totalItems": 0, "totalPages": 1, "currentPage": 1},
        }
        with patch.object(
            LegalInfoClientLive,
            attribute="_get_one_license_page",
            side_effect=[get_mock],
        ):
            response = client.get_licenses_of_a_project(enabled_only=True)
            assert response == []

    @patch("dsp_vre.clients.legal_info_client_live.log_response")
    @patch("dsp_vre.clients.legal_info_client_live.log_request")
    def test_get_one_license_page(self, log_request: Mock, log_response: Mock):  # noqa: ARG002
        client = LegalInfoClientLive("http://api.com", "9999", AUTH)
        params = RequestParameters(
            method="GET",
            url="http://api.com/admin/projects/shortcode/9999/legal-info/licenses?page=1&page-size=25&order=Asc&showOnlyEnabled=true",
            timeout=60,
            headers={"Content-Type": "application/json", "Authorization": "Bearer tkn"},
        )
        with patch("dsp_vre.clients.legal_info_client_live.requests.get") as get_mock:
            mock_response = Mock(status_code=200, ok=True)
            mock_response.json.return_value = DATA_PAGE_1_OF_1
            get_mock.return_value = mock_response
            response = client._get_one_license_page(page_num=1, enabled_only=True)
            get_mock.assert_called_once_with(url=params.url, headers=params.headers, timeout=params.timeout)
        assert response.json() == DATA_PAGE_1_OF_1

    def test_unknown_status_code(self):
        client = LegalInfoClientLive("http://api.com", "9999", AUTH)
        mock_response = Mock(status_code=404, ok=False, text="Not Found")
        mock_response.json.return_value = {}
        mock_response.headers = {}
        with patch("dsp_vre.clients.legal_info_client_live.requests.get") as get_mock:
            get_mock.return_value = mock_response
            with pytest.raises(FatalNonOkApiResponseCodeError):
                client._get_one_license_page(page_num=1, enabled_only=True)

    def test_request_exception(self):
        client = LegalInfoClientLive("http://api.com", "9999", AUTH)
        request_error = RequestException("Connection timeout")
        with patch("dsp_vre.clients.legal_info_client_live.requests.get") as get_mock:
            get_mock.side_effect = request_error
            with pytest.raises(DspApiRequestError):
                client._get_one_license_page(page_num=1, enabled_only=True)


RESOURCE_SIDE_LEGAL_INFO = {
    "dataLicense": "http://rdfh.ch/licenses/cc-by-4.0",
    "dataCopyrightHolder": "holder",
    "defaultDataAuthorship": ["author 1", "author 2"],
}


class TestSetResourceSideLegalInfo:
    @patch("dsp_vre.clients.legal_info_client_live.log_response")
    @patch("dsp_vre.clients.legal_info_client_live.log_request")
    def test_put_ok(self, log_request: Mock, log_response: Mock):  # noqa: ARG002
        client = LegalInfoClientLive("http://api.com", "9999", AUTH)
        params = RequestParameters(
            method="PUT",
            url="http://api.com/admin/projects/shortcode/9999/legal-info/resource",
            timeout=60,
            data=RESOURCE_SIDE_LEGAL_INFO,
            headers={"Content-Type": "application/json", "Authorization": "Bearer tkn"},
        )
        with patch("dsp_vre.clients.legal_info_client_live.requests.put") as put_mock:
            put_mock.return_value = Mock(status_code=200, ok=True)
            client.set_resource_side_legal_info(RESOURCE_SIDE_LEGAL_INFO)
            put_mock.assert_called_once_with(
                url=params.url, headers=params.headers, data=params.data_serialized, timeout=params.timeout
            )

    def test_lacking_permissions(self):
        client = LegalInfoClientLive("http://api.com", "9999", AUTH)
        mock_response = Mock(status_code=HTTPStatus.FORBIDDEN.value, ok=False, headers={})
        mock_response.json.return_value = {}
        with patch("dsp_vre.clients.legal_info_client_live.requests.put") as put_mock:
            put_mock.return_value = mock_response
            with pytest.raises(BadCredentialsError):
                client.set_resource_side_legal_info(RESOURCE_SIDE_LEGAL_INFO)

    def test_unknown_status_code(self):
        client = LegalInfoClientLive("http://api.com", "9999", AUTH)
        mock_response = Mock(status_code=404, ok=False, text="Not Found", headers={})
        mock_response.json.return_value = {}
        with patch("dsp_vre.clients.legal_info_client_live.requests.put") as put_mock:
            put_mock.return_value = mock_response
            with pytest.raises(FatalNonOkApiResponseCodeError):
                client.set_resource_side_legal_info(RESOURCE_SIDE_LEGAL_INFO)

    def test_request_exception(self):
        client = LegalInfoClientLive("http://api.com", "9999", AUTH)
        with patch("dsp_vre.clients.legal_info_client_live.requests.put") as put_mock:
            put_mock.side_effect = RequestException("Connection timeout")
            with pytest.raises(DspApiRequestError):
                client.set_resource_side_legal_info(RESOURCE_SIDE_LEGAL_INFO)


def test_is_last_page_no():
    assert not _is_last_page(PAGE_1_OF_2)


def test_is_last_page_yes():
    assert _is_last_page(DATA_PAGE_1_OF_1)


class TestEnableLicense:
    def test_enable_license_puts_the_quoted_iri(self, requests_mock: Mocker) -> None:
        url = "http://api.com/admin/projects/shortcode/9999/legal-info/licenses/http%3A%2F%2Frdfh.ch%2F1/enable"
        requests_mock.put(url, status_code=200)
        LegalInfoClientLive("http://api.com", "9999", AUTH).enable_license("http://rdfh.ch/1")
        assert requests_mock.request_history[0].headers["Authorization"] == "Bearer tkn"

    def test_enable_license_lacking_permissions(self, requests_mock: Mocker) -> None:
        requests_mock.put(requests_mock_any, status_code=HTTPStatus.FORBIDDEN)
        with pytest.raises(BadCredentialsError):
            LegalInfoClientLive("http://api.com", "9999", AUTH).enable_license("http://rdfh.ch/1")

    def test_enable_license_unknown_status_code(self, requests_mock: Mocker) -> None:
        requests_mock.put(requests_mock_any, status_code=HTTPStatus.BAD_REQUEST, text="no")
        with pytest.raises(FatalNonOkApiResponseCodeError):
            LegalInfoClientLive("http://api.com", "9999", AUTH).enable_license("http://rdfh.ch/1")


class TestGetResourceSideLegalInfo:
    def test_returns_the_three_fields_of_the_project(self, requests_mock: Mocker) -> None:
        project = {"dataLicense": "http://rdfh.ch/1", "dataCopyrightHolder": "DaSCH", "defaultDataAuthorship": ["A"]}
        requests_mock.get("http://api.com/admin/projects/shortcode/9999", json={"project": project | {"x": 1}})
        result = LegalInfoClientLive("http://api.com", "9999", AUTH).get_resource_side_legal_info()
        assert result == project

    def test_missing_fields_are_empty(self, requests_mock: Mocker) -> None:
        requests_mock.get("http://api.com/admin/projects/shortcode/9999", json={"project": {}})
        result = LegalInfoClientLive("http://api.com", "9999", AUTH).get_resource_side_legal_info()
        assert result == {"dataLicense": None, "dataCopyrightHolder": None, "defaultDataAuthorship": []}

    def test_unknown_status_code(self, requests_mock: Mocker) -> None:
        requests_mock.get("http://api.com/admin/projects/shortcode/9999", status_code=500, text="no")
        with pytest.raises(FatalNonOkApiResponseCodeError):
            LegalInfoClientLive("http://api.com", "9999", AUTH).get_resource_side_legal_info()
