from pathlib import Path

import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from dsp_tools.commands.ingest_xmlupload.create_resources.user_information import IngestInformation
from dsp_vre.clients.ingest_error import FailedIngestFile
from dsp_vre.clients.ingest_error import IngestErrorDetails

SHORTCODE = "0001"


def _failed_file(original: str) -> FailedIngestFile:
    return FailedIngestFile(
        original=original,
        details=IngestErrorDetails(
            status_code=None, correlation_id="abc", error_code="decode_failed", message="Cannot decode"
        ),
    )


class TestIngestInformation:
    def test_no_problems(self) -> None:
        expected = (
            "All multimedia files referenced in the XML file were uploaded through dsp-ingest.\n"
            "All multimedia files uploaded through dsp-ingest were referenced in the XML file."
        )
        assert IngestInformation([], [], [], SHORTCODE, True).ok_msg() == expected

    def test_not_all_good(self) -> None:
        assert not IngestInformation(["unused_media"], [], [], SHORTCODE, True).ok_msg()

    def test_failed_on_server_is_not_ok(self) -> None:
        failed = [("res_id", _failed_file("media path"))]
        assert not IngestInformation([], [], failed, SHORTCODE, True).ok_msg()

    def test_unused_media(self) -> None:
        expected = (
            "The upload cannot continue as there are problems with the multimedia files referenced in the XML.\n"
            "    The data XML file does not reference the following multimedia files "
            "which were previously uploaded through dsp-ingest:\n"
            "    - unused_media"
        )
        res_info = IngestInformation(["unused_media"], [], [], SHORTCODE, True)._get_error_msg()
        assert res_info == expected

    def test_not_in_mapping_and_not_in_failed_files_csv(self) -> None:
        expected = (
            "The upload cannot continue as there are problems with the multimedia files referenced in the XML.\n"
            "    The data XML file contains references to the following multimedia files "
            "which are neither in 'mapping-0001.csv' nor in 'failed-0001.csv'. "
            "They were not uploaded through dsp-ingest:\n"
            "    - Resource ID: 'no upload id' | Filepath: 'media path'"
        )
        res_info = IngestInformation([], [("no upload id", "media path")], [], SHORTCODE, True)._get_error_msg()
        assert res_info == expected

    def test_not_in_mapping_without_failed_files_csv(self) -> None:
        expected = (
            "The upload cannot continue as there are problems with the multimedia files referenced in the XML.\n"
            "    The data XML file contains references to the following multimedia files "
            "which are not in 'mapping-0001.csv'. "
            "Either they were not uploaded through dsp-ingest, or they failed on the server. "
            "'failed-0001.csv' is missing or malformed, so dsp-tools cannot tell the two cases apart. "
            "The output of 'ingest-files' lists the files that failed on the server, with the error ID:\n"
            "    - Resource ID: 'no upload id' | Filepath: 'media path'"
        )
        res_info = IngestInformation([], [("no upload id", "media path")], [], SHORTCODE, False)._get_error_msg()
        assert res_info == expected

    def test_failed_on_server(self) -> None:
        expected = (
            "The upload cannot continue as there are problems with the multimedia files referenced in the XML.\n"
            "    The data XML file contains references to the following multimedia files "
            "which failed on the server, according to 'failed-0001.csv':\n"
            "    - Resource ID: 'res_id' | Filepath: 'media path' (error ID abc, code decode_failed): Cannot decode"
        )
        failed = [("res_id", _failed_file("media path"))]
        res_info = IngestInformation([], [], failed, SHORTCODE, True)._get_error_msg()
        assert res_info == expected

    def test_failed_on_server_too_many_to_print(self) -> None:
        expected = (
            "The upload cannot continue as there are problems with the multimedia files referenced in the XML.\n"
            "    The data XML file contains references to 2 multimedia files which failed on the server. "
            "'failed-0001.csv' lists them with the error ID and the message."
        )
        failed = [("res_0", _failed_file("file_0")), ("res_1", _failed_file("file_1"))]
        res_info = IngestInformation([], [], failed, SHORTCODE, True, maximum_prints=1)._get_error_msg()
        assert res_info == expected

    def test_all_problem_with_df_msg(self) -> None:
        expected = (
            "The upload cannot continue as there are problems with the multimedia files referenced in the XML.\n"
            "    The data XML file does not reference all the multimedia files "
            "which were previously uploaded through dsp-ingest.\n"
            "    The file with the unused filenames was saved at 'UnusedMediaUploaded.csv'.\n"
            "    The data XML file contains references to multimedia files "
            "which are not in 'mapping-0001.csv'. "
            "Either they were not uploaded through dsp-ingest, or they failed on the server. "
            "'failed-0001.csv' is missing or malformed, so dsp-tools cannot tell the two cases apart. "
            "The output of 'ingest-files' lists the files that failed on the server, with the error ID.\n"
            "    The file with the resource IDs and problematic filenames was saved at 'FilesNotInMapping.csv'."
        )
        res_info = IngestInformation(
            [
                "unused_media0",
                "unused_media1",
            ],
            [
                ("no_up0_id", "no_up0_file"),
                ("no_up1_id", "no_up1_file"),
            ],
            [],
            SHORTCODE,
            False,
            csv_directory_path=Path(),
            maximum_prints=1,
        )._get_error_msg()
        assert res_info == expected


def test_unused_media_to_df() -> None:
    unused_media_list = [
        "unused_media0",
        "unused_media1",
    ]
    expected = pd.DataFrame({"Multimedia Filenames": unused_media_list})
    res_df = IngestInformation(unused_media_list, [], [], SHORTCODE, True, maximum_prints=1)._unused_mediafiles_to_df()
    assert res_df is not None
    assert_frame_equal(res_df, expected)


def test_unused_media_to_df_not_enough() -> None:
    assert not IngestInformation(["unused_media"], [], [], SHORTCODE, True, maximum_prints=1)._unused_mediafiles_to_df()


def test_no_id_to_df() -> None:
    expected = pd.DataFrame(
        {
            "Resource ID": [
                "ID_no_up0",
                "ID_no_up1",
            ],
            "Filepath": [
                "fileno_up0.jpg",
                "fileno_up1.jpg",
            ],
        }
    )
    res_df = IngestInformation(
        [],
        [
            ("ID_no_up0", "fileno_up0.jpg"),
            ("ID_no_up1", "fileno_up1.jpg"),
        ],
        [],
        SHORTCODE,
        True,
        maximum_prints=1,
    )._mediafiles_no_id_to_df()
    assert res_df is not None
    assert_frame_equal(res_df, expected)


def test_no_id_to_df_not_enough() -> None:
    assert not IngestInformation([], [("ID_no_up0", "fileno_up0.jpg")], [], SHORTCODE, True)._mediafiles_no_id_to_df()


if __name__ == "__main__":
    pytest.main([__file__])
