from pathlib import Path

import pytest
from lxml import etree

from dsp_tools.commands.ingest_xmlupload.create_resources.apply_ingest_id import get_failed_files_from_file
from dsp_tools.commands.ingest_xmlupload.create_resources.apply_ingest_id import replace_filepath_with_internal_filename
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


class TestReplaceBitstreamPaths:
    def test_all_good(self) -> None:
        xml = """
        <knora>
            <resource label="Fluffy Image" restype=":Image2D" id="Fluffy1" permissions="public">
                <bitstream permissions="public">images/Fluffy.jpg</bitstream>
            </resource>
        </knora>
        """
        root = etree.ElementTree(etree.fromstring(xml)).getroot()
        reference_dict = {"images/Fluffy.jpg": "fluffy_id"}
        res_root, ingest_info = replace_filepath_with_internal_filename(root, reference_dict, [], SHORTCODE)
        assert not ingest_info.mediafiles_no_id
        assert not ingest_info.unused_mediafiles
        res_bitstream = res_root[0][0]
        assert res_bitstream.text == "fluffy_id"
        assert res_bitstream.attrib["permissions"] == "public"
        assert res_bitstream.tag == "bitstream"

    def test_extra_paths(self) -> None:
        xml = """
        <knora>
            <resource label="Fluffy Image" restype=":Image2D" id="Fluffy1" permissions="public">
                <bitstream permissions="public">images/Fluffy.jpg</bitstream>
            </resource>
        </knora>
        """
        root = etree.ElementTree(etree.fromstring(xml)).getroot()
        reference_dict = {"images/Fluffy.jpg": "fluffy_id", "extra_media": "extra_id"}
        res_root, ingest_info = replace_filepath_with_internal_filename(root, reference_dict, [], SHORTCODE)
        assert not ingest_info.mediafiles_no_id
        assert ingest_info.unused_mediafiles == ["extra_media"]
        res_bitstream = res_root[0][0]
        assert res_bitstream.text == "fluffy_id"
        assert res_bitstream.attrib["permissions"] == "public"
        assert res_bitstream.tag == "bitstream"

    def test_missing_paths(self) -> None:
        xml = """
        <knora>
            <resource label="Fluffy Image" restype=":Image2D" id="Fluffy1" permissions="public">
                <bitstream permissions="public">images/Fluffy.jpg</bitstream>
            </resource>
        </knora>
        """
        root = etree.ElementTree(etree.fromstring(xml)).getroot()
        reference_dict = {"extra_media": "extra_id"}
        res_root, ingest_info = replace_filepath_with_internal_filename(root, reference_dict, [], SHORTCODE)
        assert ingest_info.mediafiles_no_id == [("Fluffy1", "images/Fluffy.jpg")]
        assert ingest_info.unused_mediafiles == ["extra_media"]
        res_bitstream = res_root[0][0]
        assert res_bitstream.text == "images/Fluffy.jpg"
        assert res_bitstream.attrib["permissions"] == "public"
        assert res_bitstream.tag == "bitstream"

    def test_absolute_path(self) -> None:
        """
        Ingest strips the leading slash of absolute paths,
        so that the mapping contains the path without leading slash.
        """
        path_in_xml = "/Volumes/images/Fluffy.jpg"
        path_in_mapping = "Volumes/images/Fluffy.jpg"
        xml = f"""
        <knora>
            <resource label="label" restype=":restype" id="id"><bitstream>{path_in_xml}</bitstream></resource>
        </knora>
        """
        root = etree.ElementTree(etree.fromstring(xml)).getroot()
        reference_dict = {path_in_mapping: "fluffy_id"}
        res_root, ingest_info = replace_filepath_with_internal_filename(root, reference_dict, [], SHORTCODE)
        assert not ingest_info.mediafiles_no_id
        assert not ingest_info.unused_mediafiles
        res_bitstream = res_root[0][0]
        assert res_bitstream.text == "fluffy_id"
        assert res_bitstream.tag == "bitstream"

    def test_placeholder_is_ignored(self) -> None:
        xml = """
        <knora>
            <resource label="label" restype=":Image2D" id="placeholder_res">
                <bitstream>
                    <placeholder-file type="StillImageRepresentation"/>
                </bitstream>
            </resource>
        </knora>
        """
        root = etree.ElementTree(etree.fromstring(xml)).getroot()
        res_root, ingest_info = replace_filepath_with_internal_filename(root, {}, [], SHORTCODE)
        assert not ingest_info.mediafiles_no_id
        assert not ingest_info.unused_mediafiles
        placeholder = res_root[0][0][0]
        assert placeholder.tag == "placeholder-file"
        assert placeholder.attrib["type"] == "StillImageRepresentation"

    def test_failed_on_server(self) -> None:
        xml = """
        <knora>
            <resource label="label" restype=":Image" id="failed_res"><bitstream>img/broken.tif</bitstream></resource>
            <resource label="label" restype=":Image" id="missing_res"><bitstream>img/missing.tif</bitstream></resource>
        </knora>
        """
        root = etree.ElementTree(etree.fromstring(xml)).getroot()
        failed = _failed_file("img/broken.tif")
        _, ingest_info = replace_filepath_with_internal_filename(root, {}, [failed], SHORTCODE)
        assert ingest_info.mediafiles_failed == [("failed_res", failed)]
        assert ingest_info.mediafiles_no_id == [("missing_res", "img/missing.tif")]

    def test_failed_on_server_absolute_path(self) -> None:
        xml = """
        <knora>
            <resource label="label" restype=":Image" id="failed_res"><bitstream>/Vol/broken.tif</bitstream></resource>
        </knora>
        """
        root = etree.ElementTree(etree.fromstring(xml)).getroot()
        failed = _failed_file("Vol/broken.tif")
        _, ingest_info = replace_filepath_with_internal_filename(root, {}, [failed], SHORTCODE)
        assert ingest_info.mediafiles_failed == [("failed_res", failed)]
        assert not ingest_info.mediafiles_no_id

    def test_mapping_wins_over_failed_files(self) -> None:
        xml = """
        <knora>
            <resource label="label" restype=":Image" id="res"><bitstream>img/retried.tif</bitstream></resource>
        </knora>
        """
        root = etree.ElementTree(etree.fromstring(xml)).getroot()
        failed = _failed_file("img/retried.tif")
        res_root, ingest_info = replace_filepath_with_internal_filename(
            root, {"img/retried.tif": "retried_id"}, [failed], SHORTCODE
        )
        assert res_root[0][0].text == "retried_id"
        assert not ingest_info.mediafiles_failed
        assert not ingest_info.mediafiles_no_id

    def test_failed_files_csv_was_read(self) -> None:
        root = etree.fromstring("<knora/>")
        _, ingest_info = replace_filepath_with_internal_filename(root, {}, [], SHORTCODE)
        assert ingest_info.failed_files_csv_was_read

    def test_failed_files_csv_was_not_read(self) -> None:
        root = etree.fromstring("<knora/>")
        _, ingest_info = replace_filepath_with_internal_filename(root, {}, None, SHORTCODE)
        assert not ingest_info.failed_files_csv_was_read


class TestGetFailedFilesFromFile:
    def test_no_file(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        assert get_failed_files_from_file(SHORTCODE) is None

    def test_file(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        Path(f"failed-{SHORTCODE}.csv").write_text(
            "original,error_code,message,correlation_id\nimages/broken.tif,decode_failed,Cannot decode,abc\n",
            encoding="utf-8",
        )
        assert get_failed_files_from_file(SHORTCODE) == [_failed_file("images/broken.tif")]

    def test_malformed_file(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        Path(f"failed-{SHORTCODE}.csv").write_text("unexpected,header\n", encoding="utf-8")
        assert get_failed_files_from_file(SHORTCODE) is None


if __name__ == "__main__":
    pytest.main([__file__])
