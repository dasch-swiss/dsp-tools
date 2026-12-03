import re
import urllib
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
import requests
from requests_mock import Mocker
from urllib3.exceptions import ProtocolError

from dsp_vre.clients import DspIngestClientLive
from dsp_vre.clients.exceptions import BadCredentialsError
from dsp_vre.clients.exceptions import PermanentConnectionError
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


def test_ingest_failure_when_other_error(
    dsp_ingest_url: str, ingest_client: DspIngestClientLive, requests_mock: Mocker, shortcode: str, tmp_file: Path
) -> None:
    tmp_file.write_text("<xml></xml>")
    requests_mock.post(_make_url(dsp_ingest_url, shortcode, tmp_file), status_code=500)
    with pytest.raises(PermanentConnectionError):
        ingest_client.ingest(tmp_file)


def test_ingest_logs_exception_on_request_failure(
    dsp_ingest_url: str, ingest_client: DspIngestClientLive, requests_mock: Mocker, shortcode: str, tmp_file: Path
) -> None:
    tmp_file.write_text("<xml></xml>")
    requests_mock.post(_make_url(dsp_ingest_url, shortcode, tmp_file), exc=requests.exceptions.ConnectionError)
    with patch("dsp_vre.clients.ingest.logger.exception") as mock_exc:
        with pytest.raises(PermanentConnectionError):
            ingest_client.ingest(tmp_file)
    assert mock_exc.call_count == 1


@pytest.fixture
def retries_on(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DSP_VRE_NO_RETRY", raising=False)  # in CI, this variable suppresses the retrying mechanism


@pytest.mark.usefixtures("retries_on")
def test_ingest_retried_after_not_processed_503_sends_the_whole_file_again(
    dsp_ingest_url: str, ingest_client: DspIngestClientLive, requests_mock: Mocker, shortcode: str, tmp_file: Path
) -> None:
    tmp_file.write_text("<xml>content</xml>")
    bodies: list[bytes] = []

    def refuse(request: Any, _context: Any) -> str:
        bodies.append(request.body.read())
        return ""

    def accept(request: Any, _context: Any) -> dict[str, str]:
        bodies.append(request.body.read())
        return {"internalFilename": "internal.xml"}

    refusal_headers = {"DSP-Not-Processed": "true", "Retry-After": "5"}
    requests_mock.post(
        _make_url(dsp_ingest_url, shortcode, tmp_file),
        [{"status_code": 503, "headers": refusal_headers, "text": refuse}, {"json": accept}],
    )
    with patch("dsp_vre.clients.request_utils.time.sleep") as sleep_mock:
        res = ingest_client.ingest(tmp_file)
    assert res.internal_filename == "internal.xml"
    assert bodies == [b"<xml>content</xml>", b"<xml>content</xml>"]
    assert sleep_mock.call_args.args[0] >= 5


@pytest.mark.usefixtures("retries_on")
@pytest.mark.parametrize("status_code", [500, 503])
def test_ingest_5xx_without_header_is_not_retried(
    dsp_ingest_url: str,
    ingest_client: DspIngestClientLive,
    requests_mock: Mocker,
    shortcode: str,
    tmp_file: Path,
    status_code: int,
) -> None:
    tmp_file.write_text("<xml></xml>")
    requests_mock.post(_make_url(dsp_ingest_url, shortcode, tmp_file), status_code=status_code)
    with pytest.raises(PermanentConnectionError):
        ingest_client.ingest(tmp_file)
    assert requests_mock.call_count == 1


@pytest.mark.usefixtures("retries_on")
def test_ingest_reset_after_send_is_not_retried(
    dsp_ingest_url: str, ingest_client: DspIngestClientLive, requests_mock: Mocker, shortcode: str, tmp_file: Path
) -> None:
    tmp_file.write_text("<xml></xml>")
    reset = requests.exceptions.ConnectionError(ProtocolError("Connection aborted.", ConnectionResetError()))
    requests_mock.post(_make_url(dsp_ingest_url, shortcode, tmp_file), exc=reset)
    with pytest.raises(PermanentConnectionError):
        ingest_client.ingest(tmp_file)
    assert requests_mock.call_count == 1
