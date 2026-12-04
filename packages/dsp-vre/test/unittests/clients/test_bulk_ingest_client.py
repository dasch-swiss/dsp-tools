import json
import logging
import re
import urllib
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from requests import RequestException
from requests_mock import Mocker

from dsp_vre.clients import BulkIngestClient
from dsp_vre.clients.exceptions import BadCredentialsError
from dsp_vre.clients.exceptions import IngestError
from dsp_vre.clients.exceptions import NoIngestFileFoundError
from dsp_vre.clients.exceptions import PermanentConnectionError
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


def test_upload_file_failure_upon_server_error_with_response_text(
    ingest_client: BulkIngestClient, requests_mock: Mocker, tmp_file: Path
) -> None:
    tmp_file.write_text("<xml></xml>")
    requests_mock.post(_make_url(tmp_file), status_code=500, text="response text")
    failure_detail = ingest_client.upload_file(tmp_file)
    assert failure_detail
    assert failure_detail.filepath == tmp_file
    assert failure_detail.status_code == 500
    assert failure_detail.response_text == "response text"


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


@pytest.fixture
def retries_on(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DSP_VRE_NO_RETRY", raising=False)  # in CI, this variable suppresses the retrying mechanism


@pytest.mark.usefixtures("retries_on")
def test_upload_file_retried_after_not_processed_503_sends_the_whole_file_again(
    ingest_client: BulkIngestClient, requests_mock: Mocker, tmp_file: Path
) -> None:
    tmp_file.write_text("<xml>content</xml>")
    bodies: list[bytes] = []

    def read_body(request: Any, _context: Any) -> str:
        bodies.append(request.body.read())
        return ""

    refusal_headers = {"DSP-Not-Processed": "true", "Retry-After": "5"}
    requests_mock.post(
        _make_url(tmp_file),
        [{"status_code": 503, "headers": refusal_headers, "text": read_body}, {"text": read_body}],
    )
    with patch("dsp_vre.clients.request_utils.time.sleep"):
        failure = ingest_client.upload_file(tmp_file)
    assert not failure
    assert bodies == [b"<xml>content</xml>", b"<xml>content</xml>"]


@pytest.mark.usefixtures("retries_on")
def test_upload_file_503_without_header_is_not_retried(
    ingest_client: BulkIngestClient, requests_mock: Mocker, tmp_file: Path
) -> None:
    tmp_file.write_text("<xml></xml>")
    requests_mock.post(_make_url(tmp_file), status_code=503)
    failure = ingest_client.upload_file(tmp_file)
    assert failure
    assert failure.status_code == 503
    assert requests_mock.call_count == 1


@pytest.mark.usefixtures("retries_on")
def test_retrieve_mapping_retries_a_503(ingest_client: BulkIngestClient, requests_mock: Mocker) -> None:
    url = f"{DSP_INGEST_URL}/projects/{SHORTCODE}/bulk-ingest/mapping.csv"
    requests_mock.get(url, [{"status_code": 503}, {"text": "original,derivative\n"}])
    with patch("dsp_vre.clients.request_utils.time.sleep"):
        results = list(ingest_client.retrieve_mapping_generator())
    assert results == ["original,derivative\n"]
    assert requests_mock.call_count == 2
