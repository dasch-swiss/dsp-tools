import json
import logging
import re
import urllib
from pathlib import Path
from typing import Any

import pytest
from requests import RequestException
from requests.adapters import HTTPAdapter
from requests_mock import Mocker

from dsp_vre.clients import BulkIngestClient
from dsp_vre.clients.exceptions import BadCredentialsError
from dsp_vre.clients.exceptions import IngestError
from dsp_vre.clients.exceptions import NoIngestFileFoundError
from dsp_vre.clients.exceptions import PermanentConnectionError
from dsp_vre.clients.ingest_error import IngestErrorDetails
from test.unittests.clients.authentication_client_mock import AuthenticationClientMockBase

DSP_INGEST_URL = "https://example.com/ingest"
SHORTCODE = "0001"


@pytest.fixture
def ingest_client() -> BulkIngestClient:
    return BulkIngestClient(DSP_INGEST_URL, AuthenticationClientMockBase(), SHORTCODE)


@pytest.fixture
def tmp_file(tmp_path: Path) -> Path:
    return tmp_path / "filename_îïôœùûüÿ.xml"


def _make_url(file: Path) -> str:
    filename = str(file)[1:] if str(file).startswith("/") else str(file)
    filename = urllib.parse.quote(filename, safe="")
    return f"{DSP_INGEST_URL}/projects/{SHORTCODE}/bulk-ingest/ingest/{filename}"


def test_upload_file_success(ingest_client: BulkIngestClient, requests_mock: Mocker, tmp_file: Path) -> None:
    file_content = "<xml></xml>"
    tmp_file.write_text(file_content)
    url = _make_url(tmp_file)
    requests_mock.post(url, status_code=200)
    failure_detail = ingest_client.upload_file(tmp_file)
    assert not failure_detail
    assert len(requests_mock.request_history) == 1
    req = requests_mock.request_history[0]
    assert req.url == url
    assert req.method == "POST"
    assert req.headers["Authorization"] == "Bearer mocked_token"
    assert req.headers["Content-Type"] == "application/octet-stream"


def test_upload_file_with_inexisting_file(ingest_client: BulkIngestClient) -> None:
    failure_detail = ingest_client.upload_file(Path("inexisting.xml"))
    assert failure_detail
    assert failure_detail.filepath == Path("inexisting.xml")
    assert re.search(r"the file could not be opened/read", failure_detail.reason)


def test_upload_file_failure_upon_request_exception(
    ingest_client: BulkIngestClient, requests_mock: Mocker, tmp_file: Path
) -> None:
    tmp_file.write_text("<xml></xml>")
    requests_mock.post(_make_url(tmp_file), exc=RequestException("Test exception"))
    failure_detail = ingest_client.upload_file(tmp_file)
    assert failure_detail
    assert failure_detail.filepath == tmp_file
    assert failure_detail.reason == "Exception of requests library: Test exception"


def test_upload_file_failure_upon_server_error(
    ingest_client: BulkIngestClient, requests_mock: Mocker, tmp_file: Path
) -> None:
    tmp_file.write_text("<xml></xml>")
    requests_mock.post(_make_url(tmp_file), status_code=500)
    failure_detail = ingest_client.upload_file(tmp_file)
    assert failure_detail
    assert failure_detail.filepath == tmp_file
    assert failure_detail.status_code == 500


@pytest.mark.parametrize(
    ("status_code", "body", "expected"),
    [
        (
            400,
            {"errors": [{"argument": "filename", "reason": "bad"}]},
            IngestErrorDetails(400, None, None, "filename: bad"),
        ),
        (
            422,
            {"correlation_id": "c1", "error_code": "x", "message": "m"},
            IngestErrorDetails(422, "c1", "x", "m"),
        ),
        (
            500,
            {"correlation_id": "c1", "error_code": "x", "message": "m"},
            IngestErrorDetails(500, "c1", "x", "m"),
        ),
    ],
)
def test_upload_file_failure_holds_parsed_error_details(
    ingest_client: BulkIngestClient,
    requests_mock: Mocker,
    tmp_file: Path,
    status_code: int,
    body: dict[str, Any],
    expected: IngestErrorDetails,
) -> None:
    tmp_file.write_text("<xml></xml>")
    requests_mock.post(_make_url(tmp_file), status_code=status_code, text=json.dumps(body))
    failure_detail = ingest_client.upload_file(tmp_file)
    assert failure_detail
    assert failure_detail.filepath == tmp_file
    assert failure_detail.status_code == status_code
    assert failure_detail.details == expected


def test_status_retry_is_configured_to_keep_the_last_answer(ingest_client: BulkIngestClient) -> None:
    # requests_mock replaces the transport adapter, so the adapter's Retry is asked instead.
    adapter = ingest_client.session.get_adapter(DSP_INGEST_URL)
    assert isinstance(adapter, HTTPAdapter)
    assert adapter.max_retries.is_retry("POST", 500)
    assert adapter.max_retries.is_retry("POST", 503)
    assert adapter.max_retries.raise_on_status is False


@pytest.mark.parametrize("status_code", [401, 403])
def test_upload_file_if_no_write_access(
    ingest_client: BulkIngestClient, requests_mock: Mocker, tmp_file: Path, status_code: int
) -> None:
    tmp_file.write_text("<xml></xml>")
    requests_mock.post(_make_url(tmp_file), status_code=status_code)
    expected = re.escape(
        "The ingest server refused the upload to project 0001. "
        "Either you have no write access to the project, or your login token is invalid or expired. "
        "SystemAdmins always have write access. "
        "By default, ProjectAdmins and all project members have it, too."
    )
    with pytest.raises(BadCredentialsError, match=expected):
        ingest_client.upload_file(tmp_file)


@pytest.mark.parametrize(
    ("filepath", "url_suffix"),
    [
        (Path("Côté gauche/Süd.png"), "C%C3%B4t%C3%A9%20gauche%2FS%C3%BCd.png"),
        (Path("/absolute/path/to/file.txt"), "absolute%2Fpath%2Fto%2Ffile.txt"),
    ],
)
def test_build_url_for_bulk_ingest_ingest_route(
    ingest_client: BulkIngestClient, filepath: Path, url_suffix: str
) -> None:
    res = ingest_client._build_url_for_bulk_ingest_ingest_route(filepath)
    common_part = f"{DSP_INGEST_URL}/projects/{SHORTCODE}/bulk-ingest/ingest/"
    assert res == f"{common_part}{url_suffix}"


def test_trigger_if_success(ingest_client: BulkIngestClient, requests_mock: Mocker) -> None:
    url = f"{DSP_INGEST_URL}/projects/{SHORTCODE}/bulk-ingest"
    requests_mock.post(url, status_code=202, text=json.dumps({"id": SHORTCODE}))
    ingest_client.trigger_ingest_process()
    assert len(requests_mock.request_history) == 1
    req = requests_mock.request_history[0]
    assert req.url == url
    assert req.method == "POST"
    assert req.headers["Authorization"] == "Bearer mocked_token"


@pytest.mark.parametrize("status_code", [401, 403])
def test_trigger_if_no_write_access(ingest_client: BulkIngestClient, requests_mock: Mocker, status_code: int) -> None:
    url = f"{DSP_INGEST_URL}/projects/{SHORTCODE}/bulk-ingest"
    requests_mock.post(url, status_code=status_code)
    expected = re.escape(
        "The ingest server refused to start the ingest process for project 0001. "
        "Either you have no write access to the project, or your login token is invalid or expired. "
        "SystemAdmins always have write access. "
        "By default, ProjectAdmins and all project members have it, too."
    )
    with pytest.raises(BadCredentialsError, match=expected):
        ingest_client.trigger_ingest_process()


def test_trigger_wrong_shortcode(ingest_client: BulkIngestClient, requests_mock: Mocker) -> None:
    ingest_client.shortcode = "9999"
    url = f"{DSP_INGEST_URL}/projects/9999/bulk-ingest"
    requests_mock.post(url, status_code=404)
    with pytest.raises(NoIngestFileFoundError) as exc_info:
        ingest_client.trigger_ingest_process()
    assert exc_info.value.message == "No assets have been uploaded for project 9999."


def test_trigger_when_ingest_already_running(
    ingest_client: BulkIngestClient,
    requests_mock: Mocker,
    capsys: pytest.CaptureFixture[str],
    notice_records: list[logging.LogRecord],
) -> None:
    url = f"{DSP_INGEST_URL}/projects/{SHORTCODE}/bulk-ingest"
    requests_mock.post(url, status_code=409)
    ingest_client.trigger_ingest_process()
    expected = f"Ingest process on the server {DSP_INGEST_URL} is already running. Wait until it completes..."
    assert [r.getMessage() for r in notice_records if r.name == "dsp_vre.notices"] == [expected]
    assert expected in [r.getMessage() for r in notice_records if r.name == "dsp_vre.clients.bulk_ingest_client"]
    assert not capsys.readouterr().out


def test_trigger_on_internal_server_error(ingest_client: BulkIngestClient, requests_mock: Mocker) -> None:
    url = f"{DSP_INGEST_URL}/projects/{SHORTCODE}/bulk-ingest"
    requests_mock.post(url, status_code=500)
    with pytest.raises(PermanentConnectionError, match=re.escape("Server is unavailable. Please try again later.")):
        ingest_client.trigger_ingest_process()


def test_trigger_on_server_unavailable(ingest_client: BulkIngestClient, requests_mock: Mocker) -> None:
    url = f"{DSP_INGEST_URL}/projects/{SHORTCODE}/bulk-ingest"
    requests_mock.post(url, status_code=503)
    with pytest.raises(PermanentConnectionError, match=re.escape("Server is unavailable. Please try again later.")):
        ingest_client.trigger_ingest_process()


def test_trigger_when_server_response_doesnt_contain_right_shortcode(
    ingest_client: BulkIngestClient, requests_mock: Mocker
) -> None:
    url = f"{DSP_INGEST_URL}/projects/{SHORTCODE}/bulk-ingest"
    requests_mock.post(url, status_code=202)
    err_msg = re.escape("Failed to trigger the ingest process. Please check the server logs, or try again later.")
    with pytest.raises(IngestError, match=err_msg):
        ingest_client.trigger_ingest_process()


@pytest.mark.parametrize("status_code", [401, 403])
def test_retrieve_mapping_if_no_write_access(
    ingest_client: BulkIngestClient, requests_mock: Mocker, status_code: int
) -> None:
    url = f"{DSP_INGEST_URL}/projects/{SHORTCODE}/bulk-ingest/mapping.csv"
    requests_mock.get(url, status_code=status_code)
    expected = re.escape(
        "The ingest server refused to send the mapping CSV for project 0001. "
        "Either you have no write access to the project, or your login token is invalid or expired. "
        "SystemAdmins always have write access. "
        "By default, ProjectAdmins and all project members have it, too."
    )
    with pytest.raises(BadCredentialsError, match=expected):
        next(ingest_client.retrieve_mapping_generator())
    assert len(requests_mock.request_history) == 1


FAILED_CSV_URL = f"{DSP_INGEST_URL}/projects/{SHORTCODE}/bulk-ingest/failed.csv"


def test_retrieve_failed_files_csv_ok(ingest_client: BulkIngestClient, requests_mock: Mocker) -> None:
    text = "original,error_code,message,correlation_id\na.jpg,c,m,id\n"
    requests_mock.get(FAILED_CSV_URL, text=text)
    assert ingest_client.retrieve_failed_files_csv() == text
    assert requests_mock.request_history[0].headers["Authorization"] == "Bearer mocked_token"


def test_retrieve_failed_files_csv_replaces_undecodable_bytes(
    ingest_client: BulkIngestClient, requests_mock: Mocker
) -> None:
    requests_mock.get(FAILED_CSV_URL, content=b"original,error_code,message,correlation_id\n\xff.jpg,c,m,id\n")
    assert ingest_client.retrieve_failed_files_csv() == "original,error_code,message,correlation_id\n�.jpg,c,m,id\n"


def test_retrieve_failed_files_csv_not_found(ingest_client: BulkIngestClient, requests_mock: Mocker) -> None:
    requests_mock.get(FAILED_CSV_URL, status_code=404)
    assert ingest_client.retrieve_failed_files_csv() is None


@pytest.mark.parametrize("status_code", [409, 500])
def test_retrieve_failed_files_csv_other_status_warns(
    status_code: int,
    ingest_client: BulkIngestClient,
    requests_mock: Mocker,
    caplog: pytest.LogCaptureFixture,
) -> None:
    requests_mock.get(FAILED_CSV_URL, status_code=status_code)
    with caplog.at_level(logging.WARNING):
        assert ingest_client.retrieve_failed_files_csv() is None
    assert any(str(status_code) in r.getMessage() and r.levelno == logging.WARNING for r in caplog.records)


@pytest.mark.parametrize("status_code", [401, 403])
def test_retrieve_failed_files_csv_refused(
    status_code: int, ingest_client: BulkIngestClient, requests_mock: Mocker
) -> None:
    requests_mock.get(FAILED_CSV_URL, status_code=status_code)
    with pytest.raises(BadCredentialsError):
        ingest_client.retrieve_failed_files_csv()


def test_retrieve_failed_files_csv_request_exception(ingest_client: BulkIngestClient, requests_mock: Mocker) -> None:
    requests_mock.get(FAILED_CSV_URL, exc=RequestException)
    assert ingest_client.retrieve_failed_files_csv() is None
