from pathlib import Path
from typing import Any
from unittest.mock import Mock
from unittest.mock import patch

import pytest
from requests_mock import Mocker

from dsp_tools.commands.xmlupload.models.bitstream_info import BitstreamInfo
from dsp_tools.commands.xmlupload.models.file_upload_failure import FileUploadFailure
from dsp_tools.commands.xmlupload.models.processed.file_values import ProcessedFileBitstream
from dsp_tools.commands.xmlupload.models.upload_clients import DspIngestAssetClient
from dsp_tools.commands.xmlupload.models.upload_clients import get_retry_waits
from dsp_vre.clients.exceptions import BadCredentialsError
from dsp_vre.clients.exceptions import FileIngestError
from dsp_vre.clients.exceptions import PermanentConnectionError
from dsp_vre.clients.ingest import DspIngestClientLive
from dsp_vre.clients.ingest import IngestResponse
from dsp_vre.clients.ingest_error import IngestErrorDetails

FILE_INFO = ProcessedFileBitstream(value="images/test.jpg", res_id="res_1")
SLEEP = "dsp_tools.commands.xmlupload.models.upload_clients.time.sleep"
TQDM_WRITE = "dsp_tools.commands.xmlupload.models.upload_clients.tqdm.write"


def _make_asset_client(ingest_client: Mock) -> DspIngestAssetClient:
    return DspIngestAssetClient(ingest_client=ingest_client, imgdir="imgdir")


class TestDspIngestAssetClient:
    def test_success_returns_bitstream_info(self) -> None:
        ingest_client = Mock(spec=DspIngestClientLive)
        ingest_client.ingest.return_value = IngestResponse(internal_filename="internal.jp2")
        result = _make_asset_client(ingest_client).get_bitstream_info(FILE_INFO, None)
        assert result == BitstreamInfo("internal.jp2", None)
        ingest_client.ingest.assert_called_once_with(Path("imgdir/images/test.jpg"))

    def test_file_ingest_error_returns_failure_with_details(self) -> None:
        ingest_client = Mock(spec=DspIngestClientLive)
        details = IngestErrorDetails(422, "id-1", "bad_file", "Unsupported")
        ingest_client.ingest.side_effect = FileIngestError(details)
        result = _make_asset_client(ingest_client).get_bitstream_info(FILE_INFO, None)
        assert result == FileUploadFailure("res_1", "images/test.jpg", details)

    def test_permanent_connection_error_returns_failure(self) -> None:
        ingest_client = Mock(spec=DspIngestClientLive)
        ingest_client.ingest.side_effect = PermanentConnectionError()
        result = _make_asset_client(ingest_client).get_bitstream_info(FILE_INFO, None)
        assert isinstance(result, FileUploadFailure)
        assert result.details.status_code is None
        assert result.details.message == "The server did not answer."

    def test_bad_credentials_propagate(self) -> None:
        ingest_client = Mock(spec=DspIngestClientLive)
        ingest_client.ingest.side_effect = BadCredentialsError("expired")
        with pytest.raises(BadCredentialsError):
            _make_asset_client(ingest_client).get_bitstream_info(FILE_INFO, None)


def _failing_client(*details: IngestErrorDetails) -> Mock:
    ingest_client = Mock(spec=DspIngestClientLive)
    ingest_client.ingest.side_effect = [FileIngestError(d) for d in details]
    return ingest_client


class TestRetry:
    @pytest.fixture(autouse=True)
    def _retries_on(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("DSP_VRE_NO_RETRY", raising=False)  # CI sets it, and it turns the retries off

    @pytest.mark.parametrize("code", [None, "internal"])
    def test_500_without_code_or_internal_is_retried_six_times(self, code: str | None) -> None:
        answers = [IngestErrorDetails(500, None, code, "Internal Server Error")] * 6
        last = IngestErrorDetails(500, None, code, "last answer")
        ingest_client = _failing_client(*answers, last)
        with patch(SLEEP) as sleep, patch(TQDM_WRITE):
            result = _make_asset_client(ingest_client).get_bitstream_info(FILE_INFO, None)
        assert [c.args[0] for c in sleep.call_args_list] == [1, 2, 4, 8, 16, 32]
        assert ingest_client.ingest.call_count == 7
        assert result == FileUploadFailure("res_1", "images/test.jpg", last)

    def test_each_code_counts_its_own_retries(self) -> None:
        internal = IngestErrorDetails(500, "id-1", "internal", "m")
        killed = IngestErrorDetails(500, "id-2", "sipi_killed", "m")
        ingest_client = _failing_client(internal, killed, internal, killed, killed)
        with patch(SLEEP) as sleep, patch(TQDM_WRITE):
            result = _make_asset_client(ingest_client).get_bitstream_info(FILE_INFO, None)
        assert [c.args[0] for c in sleep.call_args_list] == [1, 60, 2, 120]
        assert result == FileUploadFailure("res_1", "images/test.jpg", killed)

    def test_500_sipi_killed_is_retried_twice(self) -> None:
        details = IngestErrorDetails(500, "id-1", "sipi_killed", "m")
        ingest_client = _failing_client(*[details] * 3)
        with patch(SLEEP) as sleep, patch(TQDM_WRITE):
            result = _make_asset_client(ingest_client).get_bitstream_info(FILE_INFO, None)
        assert [c.args[0] for c in sleep.call_args_list] == [60, 120]
        assert ingest_client.ingest.call_count == 3
        assert isinstance(result, FileUploadFailure)

    @pytest.mark.parametrize("code", ["sipi_crashed", "sipi_no_report", "write_failed"])
    def test_other_500_codes_are_not_retried(self, code: str) -> None:
        ingest_client = _failing_client(IngestErrorDetails(500, "id-1", code, "m"))
        with patch(SLEEP) as sleep:
            result = _make_asset_client(ingest_client).get_bitstream_info(FILE_INFO, None)
        assert ingest_client.ingest.call_count == 1
        sleep.assert_not_called()
        assert isinstance(result, FileUploadFailure)

    @pytest.mark.parametrize("status", [400, 422, 502, 503, 504])
    def test_other_statuses_are_not_retried(self, status: int) -> None:
        ingest_client = _failing_client(IngestErrorDetails(status, "id-1", "internal", "m"))
        with patch(SLEEP) as sleep:
            result = _make_asset_client(ingest_client).get_bitstream_info(FILE_INFO, None)
        assert ingest_client.ingest.call_count == 1
        sleep.assert_not_called()
        assert isinstance(result, FileUploadFailure)

    def test_success_after_one_retry(self) -> None:
        ingest_client = Mock(spec=DspIngestClientLive)
        ingest_client.ingest.side_effect = [
            FileIngestError(IngestErrorDetails(500, "id-1", "internal", "m")),
            IngestResponse(internal_filename="internal.jp2"),
        ]
        with patch(SLEEP) as sleep, patch(TQDM_WRITE):
            result = _make_asset_client(ingest_client).get_bitstream_info(FILE_INFO, None)
        assert result == BitstreamInfo("internal.jp2", None)
        sleep.assert_called_once_with(1)

    def test_each_attempt_sends_the_full_file(self, tmp_path: Path, requests_mock: Mocker) -> None:
        content = b"x" * 5000
        (tmp_path / "file.jp2").write_bytes(content)
        bodies: list[bytes] = []

        def _record(request: Any, context: Any) -> str:
            bodies.append(request.body.read())
            if len(bodies) == 1:
                context.status_code = 500
                return '{"correlation_id":"c1","error_code":"internal","message":"m"}'
            context.status_code = 200
            return '{"internalFilename":"x.jp2"}'

        requests_mock.post("https://example.com/projects/0001/assets/ingest/file.jp2", text=_record)
        auth = Mock()
        auth.get_token.return_value = "token"
        client = DspIngestAssetClient(DspIngestClientLive("https://example.com", auth, "0001"), str(tmp_path))
        file_info = ProcessedFileBitstream(value="file.jp2", res_id="res_1")
        with patch(SLEEP), patch(TQDM_WRITE):
            result = client.get_bitstream_info(file_info, None)
        assert result == BitstreamInfo("x.jp2", None)
        assert bodies == [content, content]

    def test_no_retry_env_turns_retries_off(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("DSP_VRE_NO_RETRY", "true")
        ingest_client = _failing_client(IngestErrorDetails(500, "id-1", "internal", "m"))
        with patch(SLEEP) as sleep:
            result = _make_asset_client(ingest_client).get_bitstream_info(FILE_INFO, None)
        assert ingest_client.ingest.call_count == 1
        sleep.assert_not_called()
        assert isinstance(result, FileUploadFailure)

    def test_retry_writes_notice(self) -> None:
        details = IngestErrorDetails(500, "id-1", "sipi_killed", "m")
        ingest_client = _failing_client(details, details, details)
        logger_path = "dsp_tools.commands.xmlupload.models.upload_clients.logger"
        with patch(SLEEP), patch(TQDM_WRITE) as write, patch(logger_path) as logger:
            _make_asset_client(ingest_client).get_bitstream_info(FILE_INFO, None)
        assert write.call_count == 2
        line = write.call_args_list[1].args[0]
        expected = (
            "Upload failed for file 'images/test.jpg' of resource 'res_1' (error ID id-1, code sipi_killed): m "
            "(retry 2 of 2 in 120 s)"
        )
        assert line.endswith(f"WARNING: {expected}")
        assert logger.warning.call_args_list[1].args[0] == expected

    def test_keyboard_interrupt_from_sleep_propagates(self) -> None:
        ingest_client = _failing_client(IngestErrorDetails(500, "id-1", "internal", "m"))
        with patch(SLEEP, side_effect=KeyboardInterrupt), patch(TQDM_WRITE):
            with pytest.raises(KeyboardInterrupt):
                _make_asset_client(ingest_client).get_bitstream_info(FILE_INFO, None)


class TestGetRetryWaits:
    def test_no_answer_is_not_retried(self) -> None:
        assert get_retry_waits(IngestErrorDetails(None, None, None, "m")) is None


class TestFileUploadFailure:
    def test_describe(self) -> None:
        details = IngestErrorDetails(422, "id-1", "bad_file", "Unsupported")
        result = FileUploadFailure("res_1", "images/test.jpg", details).describe()
        assert result == (
            "Upload failed for file 'images/test.jpg' of resource 'res_1' (error ID id-1, code bad_file): Unsupported"
        )

    def test_describe_without_answer(self) -> None:
        details = IngestErrorDetails(None, None, None, "The server did not answer.")
        result = FileUploadFailure("res_1", "images/test.jpg", details).describe()
        assert result == "Upload failed for file 'images/test.jpg' of resource 'res_1': The server did not answer."
