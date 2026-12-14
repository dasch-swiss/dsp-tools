from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from loguru import logger

from dsp_tools.commands.xmlupload.models.bitstream_info import BitstreamInfo
from dsp_tools.commands.xmlupload.models.file_upload_failure import FileUploadFailure
from dsp_tools.commands.xmlupload.models.permission import Permissions
from dsp_tools.commands.xmlupload.models.processed.file_values import ProcessedFileBitstream
from dsp_vre.clients.exceptions import FileIngestError
from dsp_vre.clients.exceptions import PermanentConnectionError
from dsp_vre.clients.ingest import DspIngestClientLive
from dsp_vre.clients.ingest_error import IngestErrorDetails
from dsp_vre.clients.legal_info_client import LegalInfoClient
from dsp_vre.clients.list_client import ListGetClient


class AssetClient(Protocol):
    """Protocol for asset handling clients."""

    def get_bitstream_info(
        self, file_info: ProcessedFileBitstream, permissions: Permissions | None
    ) -> BitstreamInfo | FileUploadFailure:
        """Uploads the file to the ingest service if applicable, and returns the upload results.

        Args:
            file_info: Information required for ingesting an asset
            permissions: Permission information of the File

        Returns:
            The upload results, or a FileUploadFailure if the server rejected the file or did not answer.
        """


@dataclass
class DspIngestAssetClient(AssetClient):
    """Uploads the assets of an XML file to the ingest service."""

    ingest_client: DspIngestClientLive
    imgdir: str

    def get_bitstream_info(
        self, file_info: ProcessedFileBitstream, permissions: Permissions | None
    ) -> BitstreamInfo | FileUploadFailure:
        """Uploads a file to the ingest service and returns the upload results, or the failure."""
        try:
            res = self.ingest_client.ingest(Path(self.imgdir) / Path(file_info.value))
            logger.info(f"Uploaded file '{file_info.value}'")
            return BitstreamInfo(res.internal_filename, permissions)
        except FileIngestError as err:
            return FileUploadFailure(file_info.res_id, file_info.value, err.details)
        except PermanentConnectionError:
            details = IngestErrorDetails(None, None, None, "The server did not answer.")
            return FileUploadFailure(file_info.res_id, file_info.value, details)


@dataclass(frozen=True)
class UploadClients:
    """Holds all the clients needed for the upload process."""

    asset_client: AssetClient
    list_client: ListGetClient
    legal_info_client: LegalInfoClient
