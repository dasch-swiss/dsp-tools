from collections.abc import Iterator
from pathlib import Path
from typing import cast
from unittest.mock import MagicMock
from unittest.mock import patch

import pytest

from dsp_tools.cli.args import ServerCredentials
from dsp_tools.commands.ingest_xmlupload.exceptions import NoFilesUploadedForIngestError
from dsp_tools.commands.ingest_xmlupload.ingest_files.ingest_files import ingest_files
from dsp_vre.clients.exceptions import NoIngestFileFoundError

MODULE = "dsp_tools.commands.ingest_xmlupload.ingest_files.ingest_files"
CREDS = ServerCredentials(
    server="http://localhost:3333", user="u", password="p", dsp_ingest_url="http://localhost:3333/ingest"
)


def test_no_uploaded_files_raises_error_with_upload_files_hint() -> None:
    with patch(f"{MODULE}.AuthenticationClientLive"), patch(f"{MODULE}.BulkIngestClient") as client_cls:
        client_cls.return_value.trigger_ingest_process.side_effect = NoIngestFileFoundError("No files for 0001.")
        with pytest.raises(NoFilesUploadedForIngestError, match=r"No files for 0001\..*'upload-files'"):
            ingest_files(CREDS, "0001")


HEADER = "original,error_code,message,correlation_id\n"


@pytest.fixture
def client() -> Iterator[MagicMock]:
    with (
        patch(f"{MODULE}.AuthenticationClientLive"),
        patch(f"{MODULE}.BulkIngestClient") as client_cls,
        patch(f"{MODULE}.sleep"),
        patch(f"{MODULE}.get_green_bouncy_ball_spinner"),
    ):
        client_cls.return_value.retrieve_mapping_generator.return_value = iter(["original,derivative\n"])
        yield cast(MagicMock, client_cls.return_value)


def test_failed_files_are_saved_and_printed(
    client: MagicMock, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    text = HEADER + 'a.jpg,decode_failed,Cannot decode,id-1\nb.tif,,"Bad, very\nbad",\n'
    client.retrieve_failed_files_csv.return_value = text
    assert ingest_files(CREDS, "0001")
    assert (tmp_path / "failed-0001.csv").read_text(encoding="utf-8") == text
    out = capsys.readouterr().out
    assert "2 file(s) failed on the server. Saved the list to 'failed-0001.csv'." in out
    assert "- a.jpg (error ID id-1, code decode_failed): Cannot decode" in out
    assert "- b.tif: Bad, very bad" in out


def test_earlier_failed_file_is_renamed(client: MagicMock, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "failed-0001.csv").write_text("old", encoding="utf-8")
    text = HEADER + "a.jpg,c,m,id\n"
    client.retrieve_failed_files_csv.return_value = text
    assert ingest_files(CREDS, "0001")
    assert (tmp_path / "failed-0001-1.csv").read_text(encoding="utf-8") == "old"
    assert (tmp_path / "failed-0001.csv").read_text(encoding="utf-8") == text


@pytest.mark.parametrize("server_answer", [HEADER, None, "original,derivative\na,b\n"])
def test_earlier_failed_file_is_renamed_if_no_list_is_written(
    server_answer: str | None, client: MagicMock, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "failed-0001.csv").write_text("old", encoding="utf-8")
    client.retrieve_failed_files_csv.return_value = server_answer
    assert ingest_files(CREDS, "0001")
    assert (tmp_path / "failed-0001-1.csv").read_text(encoding="utf-8") == "old"
    assert not (tmp_path / "failed-0001.csv").exists()


def test_header_only_writes_no_file(
    client: MagicMock, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    client.retrieve_failed_files_csv.return_value = HEADER
    assert ingest_files(CREDS, "0001")
    assert not (tmp_path / "failed-0001.csv").exists()
    assert "No file failed on the server." in capsys.readouterr().out


def test_no_list_from_server(
    client: MagicMock, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    client.retrieve_failed_files_csv.return_value = None
    assert ingest_files(CREDS, "0001")
    assert not (tmp_path / "failed-0001.csv").exists()
    assert "The server sent no list of failed files. See the log for details." in capsys.readouterr().out


def test_wrong_header_is_treated_as_no_list(
    client: MagicMock, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    client.retrieve_failed_files_csv.return_value = "original,derivative\na,b\n"
    with patch(f"{MODULE}.logger") as mock_logger:
        assert ingest_files(CREDS, "0001")
    mock_logger.warning.assert_called_once()
    assert not (tmp_path / "failed-0001.csv").exists()
    assert "The server sent no list of failed files." in capsys.readouterr().out


def test_terminal_shows_at_most_50_failed_files(
    client: MagicMock, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    client.retrieve_failed_files_csv.return_value = HEADER + "".join(f"f{i}.jpg,c,m,id{i}\n" for i in range(51))
    assert ingest_files(CREDS, "0001")
    out = capsys.readouterr().out
    assert out.count("\n- f") == 50
    assert "- f50.jpg" not in out
    assert "... and 1 more, see 'failed-0001.csv'" in out
