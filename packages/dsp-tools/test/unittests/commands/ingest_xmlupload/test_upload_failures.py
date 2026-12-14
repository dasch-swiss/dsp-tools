from pathlib import Path

import pandas as pd
import pytest

from dsp_tools.commands.ingest_xmlupload.upload_files.upload_failures import UploadFailures
from dsp_vre.clients.bulk_ingest_client import UploadFailure
from dsp_vre.clients.ingest_error import IngestErrorDetails

SHORTCODE = "0001"
DSP_INGEST_URL = "https://ingest.test.dasch.swiss"


def test_one_failure() -> None:
    num_of_all_files = 3
    failures = [UploadFailure(Path("path1"), "reason1")]
    aggregated_failures = UploadFailures(failures, num_of_all_files, SHORTCODE, DSP_INGEST_URL)
    msg = aggregated_failures.execute_error_protocol()
    expected = (
        f"Uploaded 2/3 files onto server {DSP_INGEST_URL}. Failed to upload the following 1 files:\n- path1: reason1"
    )
    assert msg == expected


def test_several_failures() -> None:
    num_of_all_files = 5
    failures = [
        UploadFailure(Path("path1"), "reason1"),
        UploadFailure(Path("path2"), "reason2", 500, IngestErrorDetails(500, "c1", "x", "m")),
        UploadFailure(Path("path3"), "reason3"),
    ]
    aggregated_failures = UploadFailures(failures, num_of_all_files, SHORTCODE, DSP_INGEST_URL)
    msg = aggregated_failures.execute_error_protocol()
    expected = (
        f"Uploaded 2/5 files onto server {DSP_INGEST_URL}. Failed to upload the following 3 files:\n"
        "- path1: reason1\n"
        "- path2 (error ID c1, code x): m\n"
        "    - Status code: 500\n"
        "- path3: reason3"
    )
    assert msg == expected


def test_failures_with_file_writing_contain_error_details(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    failures = [
        UploadFailure(Path("path1"), "reason1"),
        UploadFailure(Path("path2"), "reason2", 500, IngestErrorDetails(500, "c1", "x", "m")),
        UploadFailure(Path("path3"), "reason3"),
    ]
    aggregated_failures = UploadFailures(failures, 5, SHORTCODE, DSP_INGEST_URL, maximum_prints=2)
    aggregated_failures.execute_error_protocol()
    df = pd.read_csv(Path(f"upload_failures_{SHORTCODE}_ingest.test.dasch.swiss.csv"))
    assert list(df.columns) == ["Filepath", "Reason", "Status code", "Error ID", "Error code", "Message"]
    row = df.iloc[1]
    assert row["Status code"] == 500
    assert row["Error ID"] == "c1"
    assert row["Error code"] == "x"
    assert row["Message"] == "m"
    assert df["Error ID"].isna().tolist() == [True, False, True]


def test_all_failures() -> None:
    num_of_all_files = 3
    failures = [
        UploadFailure(Path("path1"), "reason1"),
        UploadFailure(Path("path2"), "reason2"),
        UploadFailure(Path("path3"), "reason3"),
    ]
    aggregated_failures = UploadFailures(failures, num_of_all_files, SHORTCODE, DSP_INGEST_URL)
    msg = aggregated_failures.execute_error_protocol()
    expected = (
        f"Uploaded 0/3 files onto server {DSP_INGEST_URL}. Failed to upload the following 3 files:\n"
        "- path1: reason1\n"
        "- path2: reason2\n"
        "- path3: reason3"
    )
    assert msg == expected


def test_several_failures_with_file_writing() -> None:
    num_of_all_files = 5
    failures = [
        UploadFailure(Path("path1"), "reason1"),
        UploadFailure(Path("path2"), "reason2"),
        UploadFailure(Path("path3"), "reason3"),
    ]
    aggregated_failures = UploadFailures(failures, num_of_all_files, SHORTCODE, DSP_INGEST_URL, maximum_prints=2)
    msg = aggregated_failures.execute_error_protocol()
    expected_output_path = Path(f"upload_failures_{SHORTCODE}_ingest.test.dasch.swiss.csv")
    expected = (
        f"Uploaded 2/5 files onto server {DSP_INGEST_URL}. Failed to upload 3 files. "
        f"The full list of failed files has been saved to '{expected_output_path}'."
    )
    assert msg == expected

    df = pd.read_csv(expected_output_path)
    assert df["Filepath"].tolist() == ["path1", "path2", "path3"]
    assert df["Reason"].tolist() == ["reason1", "reason2", "reason3"]
    expected_output_path.unlink()


def test_several_failures_with_file_writing_for_url_with_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    dsp_ingest_url = "https://api.dasch.swiss/ingest"
    failures = [
        UploadFailure(Path("path1"), "reason1"),
        UploadFailure(Path("path2"), "reason2"),
        UploadFailure(Path("path3"), "reason3"),
    ]
    aggregated_failures = UploadFailures(failures, 5, SHORTCODE, dsp_ingest_url, maximum_prints=2)
    msg = aggregated_failures.execute_error_protocol()
    expected_output_path = Path(f"upload_failures_{SHORTCODE}_api.dasch.swiss_ingest.csv")
    assert msg.endswith(f"The full list of failed files has been saved to '{expected_output_path}'.")
    assert list(tmp_path.iterdir()) == [tmp_path / expected_output_path]
    df = pd.read_csv(expected_output_path)
    assert df["Filepath"].tolist() == ["path1", "path2", "path3"]


def test_failure_details_without_label_keep_the_separator() -> None:
    failures = [UploadFailure(Path("path1"), "reason1", details=IngestErrorDetails(None, None, None, "m"))]
    msg = UploadFailures(failures, 1, SHORTCODE, DSP_INGEST_URL).execute_error_protocol()
    assert msg.endswith("\n- path1: m")
