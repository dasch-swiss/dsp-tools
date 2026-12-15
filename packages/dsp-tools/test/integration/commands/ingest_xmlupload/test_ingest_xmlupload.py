import shutil
from collections.abc import Iterator
from pathlib import Path

import pytest
import regex

from dsp_tools.cli.args import ServerCredentials
from dsp_tools.commands.ingest_xmlupload.create_resources.upload_xml import ingest_xmlupload
from dsp_tools.commands.ingest_xmlupload.exceptions import IngestIdForFileNotFoundError
from dsp_tools.error.exceptions import UserFilepathNotFoundError

ON_BEHALF_OF_USER = "my-proj@admin.dasch.swiss"


@pytest.fixture(autouse=True)
def _retrieve_mapping_file() -> Iterator[None]:
    """Put the mapping file into the cwd."""
    mapping_file = Path("testdata/dsp-ingest-data/mapping-00A2.csv")
    shutil.copy(mapping_file, ".")
    yield
    Path(mapping_file.name).unlink()


@pytest.fixture
def creds() -> ServerCredentials:
    return ServerCredentials(
        user="root@example.com",
        password="test",
        server="http://localhost:3333",
        dsp_ingest_url="http://localhost:3333/ingest",
    )


def test_ingest_xmlupload(creds: ServerCredentials) -> None:
    expected_msg = regex.escape(
        "The upload cannot continue as there are problems with the multimedia files referenced in the XML.\n"
        "    The data XML file does not reference the following multimedia files "
        "which were previously uploaded through dsp-ingest:\n"
        "    - extra.jpg\n"
        "    The data XML file contains references to the following multimedia files "
        "which are not in 'mapping-00A2.csv'. "
        "Either they were not uploaded through dsp-ingest, or they failed on the server. "
        "'failed-00A2.csv' is missing or malformed, so dsp-tools cannot tell the two cases apart. "
        "The output of 'ingest-files' lists the files that failed on the server, with the error ID:\n"
        "    - Resource ID: 'GoodGirlImage' | Filepath: 'images/GoodGirl.jpg'"
    )
    with pytest.raises(IngestIdForFileNotFoundError, match=expected_msg):
        ingest_xmlupload(
            xml_file=Path("testdata/dsp-ingest-data/dsp-ingest.xml"), creds=creds, on_behalf_of_user=ON_BEHALF_OF_USER
        )


@pytest.fixture
def _failed_files_csv() -> Iterator[None]:
    """Put a failed-files CSV that lists the file which is missing from the mapping into the cwd."""
    failed_files_csv = Path("failed-00A2.csv")
    failed_files_csv.write_text(
        "original,error_code,message,correlation_id\nimages/GoodGirl.jpg,decode_failed,Cannot decode,abc\n",
        encoding="utf-8",
    )
    yield
    failed_files_csv.unlink()


@pytest.mark.usefixtures("_failed_files_csv")
def test_ingest_xmlupload_with_failed_files(creds: ServerCredentials) -> None:
    expected_msg = regex.escape(
        "    The data XML file contains references to the following multimedia files "
        "which failed on the server, according to 'failed-00A2.csv':\n"
        "    - Resource ID: 'GoodGirlImage' | Filepath: 'images/GoodGirl.jpg' "
        "(error ID abc, code decode_failed): Cannot decode"
    )
    with pytest.raises(IngestIdForFileNotFoundError, match=expected_msg):
        ingest_xmlupload(
            xml_file=Path("testdata/dsp-ingest-data/dsp-ingest.xml"), creds=creds, on_behalf_of_user=ON_BEHALF_OF_USER
        )


def test_ingest_xmlupload_no_mapping(creds: ServerCredentials) -> None:
    expected_msg = regex.escape("No mapping CSV file was found at mapping-00A5.csv.")
    with pytest.raises(UserFilepathNotFoundError, match=expected_msg):
        ingest_xmlupload(
            xml_file=Path("testdata/dsp-ingest-data/dsp_ingest_no_mapping.xml"),
            creds=creds,
            on_behalf_of_user=ON_BEHALF_OF_USER,
        )


if __name__ == "__main__":
    pytest.main([__file__])
