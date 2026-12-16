from pathlib import Path
from time import sleep
from typing import cast

from loguru import logger

from dsp_tools.cli.args import ServerCredentials
from dsp_tools.commands.ingest_xmlupload.csv_files import failed_files_csv_path
from dsp_tools.commands.ingest_xmlupload.csv_files import mapping_csv_path
from dsp_tools.commands.ingest_xmlupload.exceptions import NoFilesUploadedForIngestError
from dsp_tools.commands.xmlupload.execute_upload import MAX_FAILED_FILES_ON_TERMINAL
from dsp_tools.error.exceptions import UnreachableCodeError
from dsp_tools.setup.logger_config import LOGGER_SAVEPATH
from dsp_tools.utils.spinners import get_green_bouncy_ball_spinner
from dsp_vre.clients import BulkIngestClient
from dsp_vre.clients.authentication_client_live import AuthenticationClientLive
from dsp_vre.clients.exceptions import NoIngestFileFoundError
from dsp_vre.clients.ingest_error import FailedIngestFile
from dsp_vre.clients.ingest_error import parse_failed_files_csv

MAPPING_RETRIEVAL_SLEEP = 60
NO_LIST_OF_FAILED_FILES = "The server sent no list of failed files. See the log for details."


def ingest_files(creds: ServerCredentials, shortcode: str) -> bool:
    """
    Kick off the ingest process on the server, and wait until it has finished.
    Then, retrieve the mapping CSV from the server and save it in the CWD.
    Report the files that failed on the server, and save the list in the CWD.

    Args:
        creds: credentials to log in on the server
        shortcode: shortcode of the project

    Returns:
        success status
    """
    auth = AuthenticationClientLive(creds.server, creds.user, creds.password)
    bulk_ingest_client = BulkIngestClient(creds.dsp_ingest_url, auth, shortcode, log_file=LOGGER_SAVEPATH)
    try:
        bulk_ingest_client.trigger_ingest_process()
    except NoIngestFileFoundError as err:
        logger.exception(err)
        raise NoFilesUploadedForIngestError(err.message) from None
    sleep(5)
    mapping = _retrieve_mapping(bulk_ingest_client)
    _save_mapping(mapping, shortcode)
    _report_failed_files(bulk_ingest_client, shortcode)
    return True


def _retrieve_mapping(bulk_ingest_client: BulkIngestClient) -> str:
    status_start_text = "Processing files on the server"
    sp = get_green_bouncy_ball_spinner(status_start_text)
    logger.debug(status_start_text)

    mapping_generator = bulk_ingest_client.retrieve_mapping_generator()
    num_of_attempts = 0
    with sp:
        for result in mapping_generator:
            num_of_attempts += 1
            match result:
                case True:
                    logger.debug(f"Attempt {num_of_attempts}: in progress")
                case False:
                    logger.warning(f"Attempt {num_of_attempts}: server error")
                case str():
                    logger.info(f"Attempt {num_of_attempts}: ingest complete, retrieved CSV mapping.")
                    sp.ok("✔")
                    break
                case _:
                    raise UnreachableCodeError()
            sleep(MAPPING_RETRIEVAL_SLEEP)
        return cast(str, result)


def _save_mapping(mapping: str, shortcode: str) -> None:
    filepath = _save_file(mapping, mapping_csv_path(shortcode).stem)
    print(f"Saved mapping CSV to '{filepath}'")
    logger.info(f"Saved mapping CSV to '{filepath}'")


def _save_file(text: str, stem: str) -> Path:
    filepath = Path(f"{stem}.csv")
    _rename_existing_file(filepath)
    filepath.write_text(text, encoding="utf-8")
    return filepath


def _rename_existing_file(filepath: Path) -> None:
    if not filepath.exists():
        return
    i = 1
    while (new_name_for_existing := filepath.with_stem(f"{filepath.stem}-{i}")).exists():
        i += 1
    filepath.rename(new_name_for_existing)


def _report_failed_files(bulk_ingest_client: BulkIngestClient, shortcode: str) -> None:
    # ingest-xmlupload reads this file, so a file of an earlier run must not stay under this name
    _rename_existing_file(failed_files_csv_path(shortcode))
    text = bulk_ingest_client.retrieve_failed_files_csv()
    if text is None:
        logger.info(NO_LIST_OF_FAILED_FILES)
        print(NO_LIST_OF_FAILED_FILES)
        return
    failed_files = parse_failed_files_csv(text)
    if failed_files is None:
        logger.warning("The list of failed files from the server has an unexpected header or is malformed.")
        print(NO_LIST_OF_FAILED_FILES)
        return
    if not failed_files:
        logger.info("No file failed on the server.")
        print("No file failed on the server.")
        return
    filepath = _save_file(text, failed_files_csv_path(shortcode).stem)
    lines = [_format_failed_file(f) for f in failed_files]
    summary = f"{len(failed_files)} file(s) failed on the server. Saved the list to '{filepath}'."
    print(summary)
    for line in lines[:MAX_FAILED_FILES_ON_TERMINAL]:
        print(line)
    if (hidden := len(lines) - MAX_FAILED_FILES_ON_TERMINAL) > 0:
        print(f"... and {hidden} more, see '{filepath}' for the complete list")
    logger.warning("\n".join([summary, *lines]))


def _format_failed_file(failed_file: FailedIngestFile) -> str:
    return f"- {failed_file.details.describe(failed_file.original)}"
