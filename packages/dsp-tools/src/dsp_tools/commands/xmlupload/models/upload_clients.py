import time
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from http import HTTPStatus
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
from dsp_vre.clients.request_utils import retries_are_off

# The error codes are those of the ingest service (dsp-api, docs/03-endpoints/ingest.md, section "Errors").
INTERNAL_ERROR_WAITS_SECONDS = (1, 2, 4, 8, 16, 32)
SIPI_KILLED_WAITS_SECONDS = (60, 120)


def get_retry_waits(details: IngestErrorDetails) -> tuple[int, ...] | None:
    """
    Decides if a failed upload is retried, and how long to wait before each retry.

    Args:
        details: The answer of the ingest service to the failed attempt

    Returns:
        The waits in seconds, one per retry, or None if a retry cannot help
    """
    if details.status_code != HTTPStatus.INTERNAL_SERVER_ERROR:
        return None
    if details.error_code is None or details.error_code == "internal":
        return INTERNAL_ERROR_WAITS_SECONDS
    if details.error_code == "sipi_killed":
        return SIPI_KILLED_WAITS_SECONDS
    return None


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
        # Each wait table counts its own retries, so a mix of error codes cannot exceed the sum of the tables.
        retries_done: Counter[tuple[int, ...]] = Counter()
        while True:
            try:
                res = self.ingest_client.ingest(path)
            except FileIngestError as err:
                failure = FileUploadFailure(file_info.res_id, file_info.value, err.details)
                waits = None if retries_are_off() else get_retry_waits(err.details)
                if waits is None or retries_done[waits] == len(waits):
                    return failure
                retries_done[waits] += 1
                retry = retries_done[waits]
                _announce_retry(failure, retry, len(waits), waits[retry - 1])
                time.sleep(waits[retry - 1])
            except PermanentConnectionError:
                details = IngestErrorDetails(None, None, None, "The server did not answer.")
                return FileUploadFailure(file_info.res_id, file_info.value, details)
            else:
                logger.info(f"Uploaded file '{file_info.value}'")
                return BitstreamInfo(res.internal_filename, permissions)


def _announce_retry(failure: FileUploadFailure, retry: int, max_retries: int, wait: int) -> None:
    # tqdm.write, not the dsp_vre notices: the notices print with print(), which breaks the progress bar.
    msg = f"{failure.describe()} (retry {retry} of {max_retries} in {wait} s)"
    tqdm.write(f"{datetime.now()}: WARNING: {msg}")
    logger.warning(msg)


@dataclass(frozen=True)
class UploadClients:
    """Holds all the clients needed for the upload process."""

    asset_client: AssetClient
    list_client: ListGetClient
    legal_info_client: LegalInfoClient
