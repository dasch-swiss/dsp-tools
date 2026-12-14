from unittest.mock import Mock
from unittest.mock import patch

from dsp_vre._create.models.create_problems import UploadProblemType
from dsp_vre._create.models.parsed_project import ParsedList
from dsp_vre._create.models.parsed_project import ParsedListNode
from dsp_vre._create.models.parsed_project import ParsedNodeInfo
from dsp_vre._create.models.server_project_info import ListNameToIriLookup
from dsp_vre._create.server.lists import create_lists
from test.unittests._create.constants import PROJECT_IRI

LIST_IRI = "http://rdfh.ch/lists/9999/colours"


def _make_list(name: str) -> ParsedList:
    return ParsedList(list_info=ParsedNodeInfo(name=name, labels={"en": name}, comments=None), children=[])


@patch("dsp_vre._create.server.lists.ListCreateClientLive")
@patch("dsp_vre._create.server.lists.get_existing_lists_on_server")
def test_returns_the_problem_of_a_list_that_was_not_created(mock_get_existing: Mock, mock_client_class: Mock):
    mock_get_existing.return_value = ListNameToIriLookup({})
    mock_client_class.return_value.create_new_list.return_value = None
    lookup, problems = create_lists([_make_list("colours")], "9999", Mock(), PROJECT_IRI)
    assert problems is not None
    assert problems.problems[0].problematic_object == "colours"
    assert problems.problems[0].problem == UploadProblemType.LIST_COULD_NOT_BE_CREATED
    assert not lookup.check_list_exists("colours")


@patch("dsp_vre._create.server.lists.ListCreateClientLive")
@patch("dsp_vre._create.server.lists.get_existing_lists_on_server")
def test_reports_each_list(mock_get_existing: Mock, mock_client_class: Mock):
    mock_get_existing.return_value = ListNameToIriLookup({})
    mock_client_class.return_value.create_new_list.side_effect = [LIST_IRI, None]
    on_item_done = Mock()
    create_lists([_make_list("colours"), _make_list("shapes")], "9999", Mock(), PROJECT_IRI, on_item_done=on_item_done)
    assert on_item_done.call_count == 2


@patch("dsp_vre._create.server.lists.ListCreateClientLive")
@patch("dsp_vre._create.server.lists.get_existing_lists_on_server")
def test_reports_a_list_that_exists(mock_get_existing: Mock, mock_client_class: Mock):
    mock_get_existing.return_value = ListNameToIriLookup({"colours": LIST_IRI})
    mock_client_class.return_value.create_new_list.return_value = "http://rdfh.ch/lists/9999/shapes"
    on_item_done = Mock()
    create_lists([_make_list("colours"), _make_list("shapes")], "9999", Mock(), PROJECT_IRI, on_item_done=on_item_done)
    assert on_item_done.call_count == 2


@patch("dsp_vre._create.server.lists.get_existing_lists_on_server")
def test_reports_the_lists_when_all_exist(mock_get_existing: Mock):
    mock_get_existing.return_value = ListNameToIriLookup({"colours": LIST_IRI})
    on_item_done = Mock()
    create_lists([_make_list("colours")], "9999", Mock(), PROJECT_IRI, on_item_done=on_item_done)
    assert on_item_done.call_count == 1


@patch("dsp_vre._create.server.lists.ListCreateClientLive")
@patch("dsp_vre._create.server.lists.get_existing_lists_on_server")
def test_returns_the_problem_of_a_node_of_a_created_list(mock_get_existing: Mock, mock_client_class: Mock):
    mock_get_existing.return_value = ListNameToIriLookup({})
    mock_client_class.return_value.create_new_list.return_value = LIST_IRI
    mock_client_class.return_value.add_list_node.return_value = None
    node = ParsedListNode(node_info=ParsedNodeInfo(name="red", labels={"en": "Red"}, comments=None), children=[])
    colours = ParsedList(
        list_info=ParsedNodeInfo(name="colours", labels={"en": "Colours"}, comments=None), children=[node]
    )
    lookup, problems = create_lists([colours], "9999", Mock(), PROJECT_IRI)
    assert lookup.get_iri("colours") == LIST_IRI
    assert problems is not None
    assert problems.problems[0].problematic_object == "red"
    assert problems.problems[0].problem == UploadProblemType.LIST_NODE_COULD_NOT_BE_CREATED
