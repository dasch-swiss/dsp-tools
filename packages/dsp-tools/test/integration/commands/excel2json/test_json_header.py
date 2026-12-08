import json
from pathlib import Path

import pytest
import regex

from dsp_tools.commands.excel2json.exceptions import InvalidFileFormatError
from dsp_tools.commands.excel2json.json_header import get_json_header
from dsp_tools.commands.excel2json.models.json_header import EmptyJsonHeader
from dsp_tools.commands.excel2json.models.json_header import FilledJsonHeader
from dsp_tools.commands.excel2json.models.json_header import JsonHeader
from dsp_tools.error.custom_warnings import DspToolsFutureWarning


@pytest.fixture
def filled_json_header() -> JsonHeader:
    test_path = Path("testdata/excel2json/excel2json_files/json_header.xlsx")
    return get_json_header(test_path, ["test-name"])


def test_get_json_header_no_file() -> None:
    test_path = Path("testdata/excel2json/old_excel2json_files")
    result = get_json_header(test_path, ["test-name"])
    assert isinstance(result, EmptyJsonHeader)
    assert result.ontology_comments == {}


def test_is_filled_header(filled_json_header: JsonHeader) -> None:
    assert isinstance(filled_json_header, FilledJsonHeader)


def test_ontology_comments(filled_json_header: JsonHeader) -> None:
    assert filled_json_header.ontology_comments == {"test-name": "Data model for test-name"}


def test_serialised_header(filled_json_header: JsonHeader) -> None:
    serialised_header = filled_json_header.to_dict()
    with open("testdata/excel2json/expected_json_header.json", encoding="utf-8") as f:
        expected = json.load(f)
    assert expected == serialised_header


def test_to_dict_json_header_invalid_missing_sheet() -> None:
    test_path = Path("testdata/invalid-testdata/excel2json/json_header_missing_sheet.xlsx")
    expected = regex.escape(
        "The Excel file 'json_header.xlsx' contains the following problems:\n\n"
        "The following sheet(s) are mandatory and may not be empty:\n"
        "    - keywords\n"
        "    - ontologies"
    )
    with pytest.warns(
        DspToolsFutureWarning,
        match=regex.escape("The json_header.xlsx file does not have a sheet containing the enabled licenses"),
    ):
        with pytest.raises(InvalidFileFormatError, match=expected):
            get_json_header(test_path, ["onto"])


def test_to_dict_json_header_invalid_empty_sheet() -> None:
    test_path = Path("testdata/invalid-testdata/excel2json/json_header_empty_sheet.xlsx")
    expected = regex.escape(
        "The Excel file 'json_header.xlsx' contains the following problems:\n\n"
        "The sheet 'description' has the following problems:\n\n"
        "At least one value is required in the columns: "
        "description_de, description_en, description_fr, description_it, description_rm\n"
        "Row 2 does not contain any values in those columns."
    )
    with pytest.warns(
        DspToolsFutureWarning,
        match=regex.escape("The json_header.xlsx file does not have a sheet containing the enabled licenses"),
    ):
        with pytest.raises(InvalidFileFormatError, match=expected):
            get_json_header(test_path, ["onto"])


if __name__ == "__main__":
    pytest.main([__file__])
