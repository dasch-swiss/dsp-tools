from pathlib import Path
from unittest.mock import Mock

import pytest

from dsp_tools.commands.xmlupload.models.bitstream_info import BitstreamInfo
from dsp_tools.commands.xmlupload.models.file_upload_failure import FileUploadFailure
from dsp_tools.commands.xmlupload.models.processed.file_values import ProcessedFileBitstream
from dsp_tools.commands.xmlupload.models.upload_clients import DspIngestAssetClient
from dsp_vre.clients.exceptions import BadCredentialsError
from dsp_vre.clients.exceptions import FileIngestError
from dsp_vre.clients.exceptions import PermanentConnectionError
from dsp_vre.clients.ingest import DspIngestClientLive
from dsp_vre.clients.ingest import IngestResponse
from dsp_vre.clients.ingest_error import IngestErrorDetails

FILE_INFO = ProcessedFileBitstream(value="images/test.jpg", res_id="res_1")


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
