import json
import logging
from pathlib import Path
from typing import Any

import pytest

from dsp_tools.commands.create.exceptions import ProjectJsonSchemaValidationError
from dsp_tools.commands.create.models.parsed_project import ParsedList
from dsp_tools.commands.create.models.parsed_project import ParsedListNode
from dsp_tools.commands.create.models.parsed_project import ParsedNodeInfo
from dsp_tools.commands.create.project_validate import _check_for_duplicates_in_list_section
from dsp_tools.commands.create.project_validate import _flatten_all_lists
from dsp_tools.commands.create.project_validate import _validate_with_json_schema


class TestValidateWithJsonSchema:
    def test_invalid_project_logs_and_raises(self, caplog: pytest.LogCaptureFixture) -> None:
        with caplog.at_level(logging.ERROR):
            with pytest.raises(ProjectJsonSchemaValidationError):
                _validate_with_json_schema({})
        assert len(caplog.records) == 1

    def test_hide_data_on_test_true_is_valid(self) -> None:
        _validate_with_json_schema(_minimal_project_with(hide_data_on_test=True))

    def test_hide_data_on_test_string_is_invalid(self) -> None:
        with pytest.raises(ProjectJsonSchemaValidationError, match="hide_data_on_test"):
            _validate_with_json_schema(_minimal_project_with(hide_data_on_test="true"))

    def test_overrule_in_public_project_is_valid(self) -> None:
        project = _minimal_project_with(
            default_permissions="public", default_permissions_overrule={"limited_view": "all"}
        )
        _validate_with_json_schema(project)

    def test_overrule_in_private_project_is_invalid(self) -> None:
        project = _minimal_project_with(
            default_permissions="private", default_permissions_overrule={"limited_view": "all"}
        )
        with pytest.raises(ProjectJsonSchemaValidationError, match="Private permissions cannot be overruled"):
            _validate_with_json_schema(project)

    @pytest.mark.parametrize("longname", ["abc", "a" * 256, "Dasch Land"])
    def test_valid_longname(self, longname: str) -> None:
        _validate_with_json_schema(_minimal_project_with(longname=longname))

    @pytest.mark.parametrize("longname", ["ab", "a" * 257, "Dasch\nLand"])
    def test_invalid_longname(self, longname: str) -> None:
        with pytest.raises(ProjectJsonSchemaValidationError, match="longname"):
            _validate_with_json_schema(_minimal_project_with(longname=longname))

    @pytest.mark.parametrize("shortname", ["abc", "Bi-Z_1", "a" * 20])
    def test_valid_shortname(self, shortname: str) -> None:
        _validate_with_json_schema(_minimal_project_with(shortname=shortname))

    @pytest.mark.parametrize("shortname", ["ab", "a" * 21, "a.b.c", "_abc", "-abc", "1abc", "dasch land"])
    def test_invalid_shortname(self, shortname: str) -> None:
        with pytest.raises(ProjectJsonSchemaValidationError, match="shortname"):
            _validate_with_json_schema(_minimal_project_with(shortname=shortname))


def _minimal_project_with(**project_keys: Any) -> dict[str, Any]:
    project_definition: dict[str, Any] = json.loads(
        Path("testdata/json-project/minimal-project-4124.json").read_text(encoding="utf-8")
    )
    project_definition["project"].update(project_keys)
    return project_definition


@pytest.fixture
def two_nested_lists_ok() -> list[ParsedList]:
    return [
        ParsedList(
            list_info=ParsedNodeInfo(name="list1", labels={"en": "List 1"}, comments=None),
            children=[
                ParsedListNode(
                    node_info=ParsedNodeInfo(name="node1", labels={"en": "Node 1"}, comments=None),
                    children=[
                        ParsedListNode(
                            node_info=ParsedNodeInfo(name="node1-1", labels={"en": "node1-1"}, comments=None),
                            children=[
                                ParsedListNode(
                                    node_info=ParsedNodeInfo(
                                        name="node1-1-1", labels={"en": "node1-1-1"}, comments=None
                                    ),
                                    children=[
                                        ParsedListNode(
                                            node_info=ParsedNodeInfo(
                                                name="node1-1-1-1", labels={"en": "node1-1-1-1"}, comments=None
                                            ),
                                            children=[],
                                        )
                                    ],
                                ),
                            ],
                        )
                    ],
                ),
            ],
        ),
        ParsedList(
            list_info=ParsedNodeInfo(name="list2", labels={"en": "List 2"}, comments=None),
            children=[
                ParsedListNode(
                    node_info=ParsedNodeInfo(name="node2-1", labels={"en": "Node 2-1"}, comments=None), children=[]
                ),
                ParsedListNode(
                    node_info=ParsedNodeInfo(name="node2-2", labels={"en": "Node 2-2"}, comments=None),
                    children=[
                        ParsedListNode(
                            node_info=ParsedNodeInfo(name="node2-2-1", labels={"en": "Node 2-2-1"}, comments=None),
                            children=[],
                        )
                    ],
                ),
            ],
        ),
    ]


@pytest.fixture
def two_flat_lists_one_duplicate() -> list[ParsedList]:
    return [
        ParsedList(
            list_info=ParsedNodeInfo(name="list1", labels={"en": "List 1"}, comments=None),
            children=[
                ParsedListNode(
                    node_info=ParsedNodeInfo(name="node1-1", labels={"en": "Node 1-1"}, comments=None), children=[]
                ),
                ParsedListNode(
                    node_info=ParsedNodeInfo(name="node1-2", labels={"en": "Node 1-2"}, comments=None), children=[]
                ),
            ],
        ),
        ParsedList(
            list_info=ParsedNodeInfo(name="list2", labels={"en": "List 2"}, comments=None),
            children=[
                ParsedListNode(
                    node_info=ParsedNodeInfo(name="node2-1", labels={"en": "Node 2-1"}, comments=None), children=[]
                ),
                ParsedListNode(
                    node_info=ParsedNodeInfo(name="node1-1", labels={"en": "Node 1-1"}, comments=None), children=[]
                ),
            ],
        ),
    ]


@pytest.fixture
def two_nested_lists_two_duplicates() -> list[ParsedList]:
    return [
        ParsedList(
            list_info=ParsedNodeInfo(name="list1", labels={"en": "List 1"}, comments=None),
            children=[
                ParsedListNode(
                    node_info=ParsedNodeInfo(name="node1-1", labels={"en": "Node 1-1"}, comments=None), children=[]
                ),
                ParsedListNode(
                    node_info=ParsedNodeInfo(name="node1-2", labels={"en": "Node 1-2"}, comments=None),
                    children=[
                        ParsedListNode(
                            node_info=ParsedNodeInfo(name="node1-2-1", labels={"en": "Node 1-2-1"}, comments=None),
                            children=[],
                        )
                    ],
                ),
            ],
        ),
        ParsedList(
            list_info=ParsedNodeInfo(name="list2", labels={"en": "List 2"}, comments=None),
            children=[
                ParsedListNode(
                    node_info=ParsedNodeInfo(name="node2-1", labels={"en": "Node 2-1"}, comments=None), children=[]
                ),
                ParsedListNode(
                    node_info=ParsedNodeInfo(name="node1-2-1", labels={"en": "Node 1-2-1"}, comments=None),
                    children=[
                        ParsedListNode(
                            node_info=ParsedNodeInfo(name="node1-2", labels={"en": "Node 1-2"}, comments=None),
                            children=[],
                        )
                    ],
                ),
            ],
        ),
    ]


@pytest.fixture
def two_lists_duplicate_list_names() -> list[ParsedList]:
    return [
        ParsedList(
            list_info=ParsedNodeInfo(name="duplicate_list", labels={"en": "Duplicate List"}, comments=None),
            children=[
                ParsedListNode(
                    node_info=ParsedNodeInfo(name="node1-1", labels={"en": "Node 1-1"}, comments=None), children=[]
                )
            ],
        ),
        ParsedList(
            list_info=ParsedNodeInfo(name="duplicate_list", labels={"en": "Duplicate List"}, comments=None),
            children=[
                ParsedListNode(
                    node_info=ParsedNodeInfo(name="node2-1", labels={"en": "Node 2-1"}, comments=None), children=[]
                )
            ],
        ),
    ]


@pytest.fixture
def list_with_duplicate_list_name_and_node_name() -> list[ParsedList]:
    return [
        ParsedList(
            list_info=ParsedNodeInfo(name="duplicate_list", labels={"en": "Duplicate List"}, comments=None),
            children=[
                ParsedListNode(
                    node_info=ParsedNodeInfo(name="duplicate_node", labels={"en": "Duplicate Node"}, comments=None),
                    children=[],
                )
            ],
        ),
        ParsedList(
            list_info=ParsedNodeInfo(name="duplicate_list", labels={"en": "Duplicate List"}, comments=None),
            children=[
                ParsedListNode(
                    node_info=ParsedNodeInfo(name="duplicate_node", labels={"en": "Duplicate Node"}, comments=None),
                    children=[],
                )
            ],
        ),
    ]


def test_(two_nested_lists_ok):
    result = _flatten_all_lists(two_nested_lists_ok)
    expected = {"node1", "node1-1", "node1-1-1", "node1-1-1-1", "node2-1", "node2-2", "node2-2-1"}
    assert len(result) == len(expected)
    assert set(result) == expected


def test_check_for_duplicates_ok_nested(two_nested_lists_ok):
    result = _check_for_duplicates_in_list_section(two_nested_lists_ok)
    assert result is None


def test_check_for_duplicates_flat_one_duplicate(two_flat_lists_one_duplicate):
    result = _check_for_duplicates_in_list_section(two_flat_lists_one_duplicate)
    assert result is not None
    assert len(result.problems) == 1
    assert "node1-1" in result.problems[0].problematic_object


def test_check_for_duplicates_nested_two_duplicates(two_nested_lists_two_duplicates):
    result = _check_for_duplicates_in_list_section(two_nested_lists_two_duplicates)
    assert result is not None
    assert len(result.problems) == 2
    problematic_objects = {problem.problematic_object for problem in result.problems}
    assert any("node1-2" in obj for obj in problematic_objects)
    assert any("node1-2-1" in obj for obj in problematic_objects)


def test_check_for_duplicates_duplicate_list_names(two_lists_duplicate_list_names):
    result = _check_for_duplicates_in_list_section(two_lists_duplicate_list_names)
    assert result is not None
    assert len(result.problems) == 1
    assert "duplicate_list" in result.problems[0].problematic_object


def test_check_for_duplicates_both_list_and_node_duplicates(
    list_with_duplicate_list_name_and_node_name,
):
    result = _check_for_duplicates_in_list_section(list_with_duplicate_list_name_and_node_name)
    assert result is not None
    assert len(result.problems) == 2
    problematic_objects = {problem.problematic_object for problem in result.problems}
    assert any("duplicate_list" in obj for obj in problematic_objects)
    assert any("duplicate_node" in obj for obj in problematic_objects)
