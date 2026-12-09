from unittest.mock import Mock
from unittest.mock import patch

from dsp_tools.commands.create.create_on_server.lists import create_lists
from dsp_tools.commands.create.models.create_problems import UploadProblemType
from dsp_tools.commands.create.models.parsed_project import ParsedList
from dsp_tools.commands.create.models.parsed_project import ParsedListNode
from dsp_tools.commands.create.models.parsed_project import ParsedNodeInfo
from dsp_tools.commands.create.models.server_project_info import ListNameToIriLookup
from test.unittests.commands.create.constants import PROJECT_IRI

LIST_IRI = "http://rdfh.ch/lists/9999/colours"


def _make_list(name: str, children: list[ParsedListNode] | None = None) -> ParsedList:
    return ParsedList(list_info=ParsedNodeInfo(name=name, labels={"en": name}, comments=None), children=children or [])


@patch("dsp_tools.commands.create.create_on_server.lists.ListCreateClientLive")
@patch("dsp_tools.commands.create.create_on_server.lists.get_existing_lists_on_server")
def test_returns_the_problem_of_a_list_that_was_not_created(mock_get_existing: Mock, mock_client_class: Mock) -> None:
    mock_get_existing.return_value = ListNameToIriLookup({})
    mock_client_class.return_value.create_new_list.return_value = None
    lookup, problems = create_lists([_make_list("colours")], "9999", Mock(), PROJECT_IRI)
    assert problems is not None
    assert problems.problems[0].problematic_object == "colours"
    assert problems.problems[0].problem == UploadProblemType.LIST_COULD_NOT_BE_CREATED
    assert not lookup.check_list_exists("colours")


@patch("dsp_tools.commands.create.create_on_server.lists.ListCreateClientLive")
@patch("dsp_tools.commands.create.create_on_server.lists.get_existing_lists_on_server")
def test_returns_the_problem_of_a_node_of_a_created_list(mock_get_existing: Mock, mock_client_class: Mock) -> None:
    mock_get_existing.return_value = ListNameToIriLookup({})
    mock_client_class.return_value.create_new_list.return_value = LIST_IRI
    mock_client_class.return_value.add_list_node.return_value = None
    node = ParsedListNode(node_info=ParsedNodeInfo(name="red", labels={"en": "Red"}, comments=None), children=[])
    lookup, problems = create_lists([_make_list("colours", [node])], "9999", Mock(), PROJECT_IRI)
    assert lookup.get_iri("colours") == LIST_IRI
    assert problems is not None
    assert problems.problems[0].problematic_object == "red"
    assert problems.problems[0].problem == UploadProblemType.LIST_NODE_COULD_NOT_BE_CREATED


@patch("dsp_tools.commands.create.create_on_server.lists.ListCreateClientLive")
@patch("dsp_tools.commands.create.create_on_server.lists.get_existing_lists_on_server")
def test_no_problems_if_all_lists_are_created(mock_get_existing: Mock, mock_client_class: Mock) -> None:
    mock_get_existing.return_value = ListNameToIriLookup({})
    mock_client_class.return_value.create_new_list.return_value = LIST_IRI
    lookup, problems = create_lists([_make_list("colours")], "9999", Mock(), PROJECT_IRI)
    assert problems is None
    assert lookup.get_iri("colours") == LIST_IRI
