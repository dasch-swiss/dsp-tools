import os
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Protocol

from loguru import logger
from tqdm import tqdm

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

INTERNAL_ERROR_WAITS_SECONDS = (1, 2, 4, 8, 16, 32)
SIPI_KILLED_WAITS_SECONDS = (60, 120)


def get_retry_wait(details: IngestErrorDetails, attempt: int) -> int | None:
    """
    Decides if a failed upload is retried, and how long to wait before the retry.

    Args:
        details: The answer of the ingest service to the failed attempt
        attempt: The number of the retry that would follow, starting with 1

    Returns:
        The wait in seconds, or None if the upload is not retried
    """
    if os.getenv("DSP_VRE_NO_RETRY") == "true" or details.status_code != 500:
        return None
    waits: tuple[int, ...]
    if details.error_code is None or details.error_code == "internal":
        waits = INTERNAL_ERROR_WAITS_SECONDS
    elif details.error_code == "sipi_killed":
        waits = SIPI_KILLED_WAITS_SECONDS
    else:
        return None
    return waits[attempt - 1] if attempt <= len(waits) else None


def _max_retries(details: IngestErrorDetails) -> int:
    return len(SIPI_KILLED_WAITS_SECONDS if details.error_code == "sipi_killed" else INTERNAL_ERROR_WAITS_SECONDS)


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
        path = Path(self.imgdir) / Path(file_info.value)
        attempt = 0
        while True:
            try:
                res = self.ingest_client.ingest(path)
            except FileIngestError as err:
                attempt += 1
                wait = get_retry_wait(err.details, attempt)
                if wait is None:
                    return FileUploadFailure(file_info.res_id, file_info.value, err.details)
                self._announce_retry(file_info, err.details, attempt, wait)
                time.sleep(wait)
            except PermanentConnectionError:
                details = IngestErrorDetails(None, None, None, "The server did not answer.")
                return FileUploadFailure(file_info.res_id, file_info.value, details)
            else:
                logger.info(f"Uploaded file '{file_info.value}'")
                return BitstreamInfo(res.internal_filename, permissions)

    def _announce_retry(
        self, file_info: ProcessedFileBitstream, details: IngestErrorDetails, attempt: int, wait: int
    ) -> None:
        label = details.label() or "without an answer"
        msg = (
            f"Upload of file '{file_info.value}' failed {label}. "
            f"Retry {attempt} of {_max_retries(details)} in {wait} s."
        )
        tqdm.write(f"{datetime.now()}: WARNING: {msg}")
        logger.warning(msg)


@dataclass(frozen=True)
class UploadClients:
    """Holds all the clients needed for the upload process."""

    asset_client: AssetClient
    list_client: ListGetClient
    legal_info_client: LegalInfoClient
