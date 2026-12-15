import re
import urllib
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
import requests
from requests.adapters import HTTPAdapter
from requests_mock import Mocker

from dsp_vre.clients import DspIngestClientLive
from dsp_vre.clients.exceptions import BadCredentialsError
from dsp_vre.clients.exceptions import FileIngestError
from dsp_vre.clients.exceptions import PermanentConnectionError
from dsp_vre.clients.ingest_error import IngestErrorDetails
from test.unittests.clients.authentication_client_mock import AuthenticationClientMockBase


@pytest.fixture
def dsp_ingest_url() -> str:
    return "https://example.com"


@pytest.fixture
def shortcode() -> str:
    return "0001"


@pytest.fixture
def ingest_client(dsp_ingest_url: str, shortcode: str) -> DspIngestClientLive:
    return DspIngestClientLive(dsp_ingest_url, AuthenticationClientMockBase(), shortcode)


@pytest.fixture
def tmp_file(tmp_path: Path) -> Path:
    return tmp_path / "éèêëàâæç îïôœùûüÿ.xml"


def _make_url(dsp_ingest_url: str, shortcode: str, file: Path) -> str:
    filename = urllib.parse.quote(file.name)
    return f"{dsp_ingest_url}/projects/{shortcode}/assets/ingest/{filename}"


def test_ingest_success(
    dsp_ingest_url: str, ingest_client: DspIngestClientLive, requests_mock: Mocker, shortcode: str, tmp_file: Path
) -> None:
    tmp_file.write_text("<xml></xml>")
    requests_mock.post(_make_url(dsp_ingest_url, shortcode, tmp_file), json={"internalFilename": tmp_file.name})
    res = ingest_client.ingest(tmp_file)
    assert res.internal_filename == tmp_file.name


def test_ingest_failure_when_file_not_found(ingest_client: DspIngestClientLive, tmp_file: Path) -> None:
    with pytest.raises(FileNotFoundError):
        ingest_client.ingest(tmp_file)


@pytest.mark.parametrize("status_code", [401, 403])
def test_ingest_failure_when_no_write_access(
    dsp_ingest_url: str,
    ingest_client: DspIngestClientLive,
    requests_mock: Mocker,
    shortcode: str,
    tmp_file: Path,
    status_code: int,
) -> None:
    tmp_file.write_text("<xml></xml>")
    requests_mock.post(_make_url(dsp_ingest_url, shortcode, tmp_file), status_code=status_code)
    expected = re.escape(
        "The ingest server refused the upload to project 0001. "
        "Either you have no write access to the project, or your login token is invalid or expired. "
        "SystemAdmins always have write access. "
        "By default, ProjectAdmins and all project members have it, too."
    )
    with pytest.raises(BadCredentialsError, match=expected):
        ingest_client.ingest(tmp_file)


@pytest.mark.parametrize(
    ("status_code", "body", "expected"),
    [
        (
            400,
            {"errors": [{"argument": "filename", "reason": "invalid"}]},
            IngestErrorDetails(400, None, None, "filename: invalid"),
        ),
        (
            422,
            {"correlation_id": "id-1", "error_code": "bad_file", "message": "Unsupported"},
            IngestErrorDetails(422, "id-1", "bad_file", "Unsupported"),
        ),
        (
            500,
            {"correlation_id": "id-2", "error_code": "internal_error", "message": "Internal server error"},
            IngestErrorDetails(500, "id-2", "internal_error", "Internal server error"),
        ),
    ],
)
def test_ingest_failure_raises_file_ingest_error(
    dsp_ingest_url: str,
    ingest_client: DspIngestClientLive,
    requests_mock: Mocker,
    shortcode: str,
    tmp_file: Path,
    status_code: int,
    body: dict[str, Any],
    expected: IngestErrorDetails,
) -> None:
    tmp_file.write_text("<xml></xml>")
    requests_mock.post(_make_url(dsp_ingest_url, shortcode, tmp_file), status_code=status_code, json=body)
    with pytest.raises(FileIngestError) as exc_info:
        ingest_client.ingest(tmp_file)
    assert exc_info.value.details == expected
    assert exc_info.value.message == expected.describe()


def test_ingest_does_not_retry_on_error_status(dsp_ingest_url: str, ingest_client: DspIngestClientLive) -> None:
    # requests_mock replaces the transport adapter, so the adapter's Retry is asked instead.
    adapter = ingest_client.session.get_adapter(dsp_ingest_url)
    assert isinstance(adapter, HTTPAdapter)
    assert not adapter.max_retries.is_retry("POST", 500)


def test_ingest_logs_exception_on_request_failure(
    dsp_ingest_url: str, ingest_client: DspIngestClientLive, requests_mock: Mocker, shortcode: str, tmp_file: Path
) -> None:
    tmp_file.write_text("<xml></xml>")
    requests_mock.post(_make_url(dsp_ingest_url, shortcode, tmp_file), exc=requests.exceptions.ConnectionError)
    with patch("dsp_vre.clients.ingest.logger.exception") as mock_exc:
        with pytest.raises(PermanentConnectionError):
            ingest_client.ingest(tmp_file)
    assert mock_exc.call_count == 1
