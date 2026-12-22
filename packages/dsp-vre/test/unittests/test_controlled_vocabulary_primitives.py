"""The primitives of the controlled vocabularies."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING
from typing import Any
from urllib.parse import quote

import pytest

from dsp_vre._controlled_vocabularies import primitives
from dsp_vre._controlled_vocabularies.models.definitions import ControlledVocabularyDefinition
from dsp_vre._controlled_vocabularies.models.definitions import NodeDefinition
from dsp_vre._controlled_vocabularies.models.handles import ControlledVocabularyHandle
from dsp_vre._controlled_vocabularies.models.handles import NodeHandle
from dsp_vre._controlled_vocabularies.models.handles import NodesOnServer
from dsp_vre._controlled_vocabularies.models.handles import Siblings
from dsp_vre._core.models.login import Login
from dsp_vre._project.models.handle import ProjectHandle
from dsp_vre.vre_controlled_vocabularies import controlled_vocabulary
from dsp_vre.vre_controlled_vocabularies import node
from dsp_vre.vre_results import AlreadyExists
from dsp_vre.vre_results import ControlledVocabularyContext
from dsp_vre.vre_results import Created
from dsp_vre.vre_results import Failure
from dsp_vre.vre_results import MalformedAnswerError
from dsp_vre.vre_results import MissingRight
from dsp_vre.vre_results import NodeContext
from dsp_vre.vre_results import NotFound
from dsp_vre.vre_results import ProjectContext
from dsp_vre.vre_results import Rejected
from dsp_vre.vre_results import RequiredRole
from dsp_vre.vre_results import ServerError
from dsp_vre.vre_results import Success
from dsp_vre.vre_results import UnexpectedStatusError
from dsp_vre.vre_session import Session
from dsp_vre.vre_texts import comment
from dsp_vre.vre_texts import label

if TYPE_CHECKING:
    from requests_mock import Mocker

SERVER = "http://localhost:3333"
SESSION = Session(server=SERVER, authentication=Login(server=SERVER, email="e", password="p", token="t"))
SHORTCODE = "0854"
PROJECT_IRI = "http://rdfh.ch/projects/0854"
COLOURS_IRI = "http://rdfh.ch/lists/0854/colours"

PROJECT_URL = f"{SERVER}/admin/projects/shortcode/0854"
LISTS_URL = f"{SERVER}/admin/lists"
ALL_LISTS_URL = f"{LISTS_URL}?projectShortcode=0854"

COLOURS = ControlledVocabularyDefinition.from_controlled_vocabulary(
    controlled_vocabulary(
        name="colours",
        label=label(en="Colours", de="Farben"),
        comment=comment(en="All colours"),
        nodes=[node(name="warm", label=label(en="Warm"))],
    )
)
WARM = NodeDefinition.from_node(node(name="warm", label=label(en="Warm")), vocabulary_name="colours")
RED = NodeDefinition.from_node(
    node(name="red", label=label(en="Red"), comment=comment(en="As blood")), vocabulary_name="colours", parent="warm"
)

PROJECT = ProjectContext(shortcode=SHORTCODE)
COLOURS_CONTEXT = ControlledVocabularyContext(controlled_vocabulary="colours")
WARM_CONTEXT = NodeContext(node="warm")
RED_CONTEXT = NodeContext(node="red")

PROJECT_HANDLE = ProjectHandle(server=SERVER, shortcode=SHORTCODE, iri=PROJECT_IRI)
COLOURS_HANDLE = ControlledVocabularyHandle(server=SERVER, shortcode=SHORTCODE, name="colours", iri=COLOURS_IRI)


def _node_iri(name: str) -> str:
    return f"http://rdfh.ch/lists/0854/{name}"


def _node_handle(name: str, parent: str | None = None) -> NodeHandle:
    return NodeHandle(
        server=SERVER,
        shortcode=SHORTCODE,
        vocabulary_name="colours",
        parent=parent,
        name=name,
        iri=_node_iri(name),
    )


def _item_url(iri: str) -> str:
    return f"{LISTS_URL}/{quote(iri, safe='')}"


def _node_json(name: str, *children: dict[str, Any]) -> dict[str, Any]:
    return {"id": _node_iri(name), "name": name, "children": list(children)}


def _created_node(name: str) -> dict[str, Any]:
    return {"nodeinfo": {"id": _node_iri(name)}}


def _mock_vocabularies(requests_mock: Mocker, *names: str) -> None:
    """Another vocabulary comes first, and one has no name."""
    lists = [{"id": "other-iri", "name": "other"}, {"id": "without-name"}]
    lists += [{"id": COLOURS_IRI, "name": x} for x in names]
    requests_mock.get(ALL_LISTS_URL, json={"lists": lists})


def _mock_tree(requests_mock: Mocker, *children: dict[str, Any]) -> None:
    _mock_vocabularies(requests_mock, "colours")
    requests_mock.get(_item_url(COLOURS_IRI), json={"list": {"listinfo": {}, "children": list(children)}})


def _requests(requests_mock: Mocker) -> list[tuple[str, str]]:
    return [(x.method, x.url) for x in requests_mock.request_history]


class TestCreateControlledVocabulary:
    def test_one_request_with_a_handle(self, requests_mock: Mocker) -> None:
        requests_mock.post(LISTS_URL, json={"list": {"listinfo": {"id": COLOURS_IRI}, "children": []}})
        result = primitives.create_controlled_vocabulary(SESSION, SHORTCODE, COLOURS, project=PROJECT_HANDLE)
        assert result == Success(Created(context=COLOURS_CONTEXT, iri=COLOURS_IRI))
        assert [x.json() for x in requests_mock.request_history] == [
            {
                "projectIri": PROJECT_IRI,
                "name": "colours",
                "labels": [{"language": "en", "value": "Colours"}, {"language": "de", "value": "Farben"}],
                "comments": [{"language": "en", "value": "All colours"}],
            }
        ]

    def test_it_reads_the_project_without_a_handle(self, requests_mock: Mocker) -> None:
        requests_mock.get(PROJECT_URL, json={"project": {"id": "read-iri"}})
        requests_mock.post(LISTS_URL, json={"list": {"listinfo": {"id": COLOURS_IRI}}})
        assert isinstance(primitives.create_controlled_vocabulary(SESSION, SHORTCODE, COLOURS), Success)
        assert requests_mock.request_history[-1].json()["projectIri"] == "read-iri"

    def test_the_project_does_not_exist(self, requests_mock: Mocker) -> None:
        requests_mock.get(PROJECT_URL, status_code=404)
        result = primitives.create_controlled_vocabulary(SESSION, SHORTCODE, COLOURS)
        assert result == Failure(NotFound(context=PROJECT))
        assert _requests(requests_mock) == [("GET", PROJECT_URL)]

    @pytest.mark.parametrize("status", [400, 403])
    def test_it_exists(self, requests_mock: Mocker, status: int) -> None:
        requests_mock.post(LISTS_URL, status_code=status)
        _mock_vocabularies(requests_mock, "colours")
        result = primitives.create_controlled_vocabulary(SESSION, SHORTCODE, COLOURS, project=PROJECT_HANDLE)
        assert result == Failure(AlreadyExists(context=COLOURS_CONTEXT, iri=COLOURS_IRI))

    def test_the_project_disappeared(self, requests_mock: Mocker) -> None:
        requests_mock.post(LISTS_URL, status_code=403)
        requests_mock.get(ALL_LISTS_URL, status_code=404)
        result = primitives.create_controlled_vocabulary(SESSION, SHORTCODE, COLOURS, project=PROJECT_HANDLE)
        assert result == Failure(NotFound(context=PROJECT))

    def test_the_caller_has_no_right(self, requests_mock: Mocker) -> None:
        requests_mock.post(LISTS_URL, status_code=403)
        _mock_vocabularies(requests_mock)
        result = primitives.create_controlled_vocabulary(SESSION, SHORTCODE, COLOURS, project=PROJECT_HANDLE)
        assert result == Failure(MissingRight(context=COLOURS_CONTEXT, needs=RequiredRole.PROJECT_ADMIN))

    def test_a_node_has_the_name(self, requests_mock: Mocker) -> None:
        requests_mock.post(LISTS_URL, status_code=400, json={"message": "The name is already used."})
        _mock_vocabularies(requests_mock)
        result = primitives.create_controlled_vocabulary(SESSION, SHORTCODE, COLOURS, project=PROJECT_HANDLE)
        assert result == Failure(Rejected(context=COLOURS_CONTEXT, reason="The name is already used."))

    def test_an_answer_without_the_iri_is_a_defect(self, requests_mock: Mocker) -> None:
        requests_mock.post(LISTS_URL, json={"list": {"listinfo": {}}})
        with pytest.raises(MalformedAnswerError, match=r"list\.listinfo\.id"):
            primitives.create_controlled_vocabulary(SESSION, SHORTCODE, COLOURS, project=PROJECT_HANDLE)

    @pytest.mark.parametrize(("status", "error"), [(500, ServerError), (409, UnexpectedStatusError)])
    def test_other_status_codes_are_defects(self, requests_mock: Mocker, status: int, error: type[Exception]) -> None:
        requests_mock.post(LISTS_URL, status_code=status)
        with pytest.raises(error):
            primitives.create_controlled_vocabulary(SESSION, SHORTCODE, COLOURS, project=PROJECT_HANDLE)
        assert _requests(requests_mock) == [("POST", LISTS_URL)]


class TestCreateNode:
    def test_a_top_level_node_without_a_comment(self, requests_mock: Mocker) -> None:
        requests_mock.post(_item_url(COLOURS_IRI), json=_created_node("warm"))
        result = primitives.create_node(SESSION, SHORTCODE, WARM, project=PROJECT_HANDLE, parent=COLOURS_HANDLE)
        assert result == Success(Created(context=WARM_CONTEXT, iri=_node_iri("warm")))
        assert [x.json() for x in requests_mock.request_history] == [
            {
                "parentNodeIri": COLOURS_IRI,
                "projectIri": PROJECT_IRI,
                "name": "warm",
                "labels": [{"language": "en", "value": "Warm"}],
            }
        ]

    def test_a_sub_node_with_a_comment(self, requests_mock: Mocker) -> None:
        requests_mock.post(_item_url(_node_iri("warm")), json=_created_node("red"))
        parent = _node_handle("warm")
        result = primitives.create_node(SESSION, SHORTCODE, RED, project=PROJECT_HANDLE, parent=parent)
        assert result == Success(Created(context=RED_CONTEXT, iri=_node_iri("red")))
        assert [x.json() for x in requests_mock.request_history] == [
            {
                "parentNodeIri": _node_iri("warm"),
                "projectIri": PROJECT_IRI,
                "name": "red",
                "labels": [{"language": "en", "value": "Red"}],
                "comments": [{"language": "en", "value": "As blood"}],
            }
        ]

    @pytest.mark.parametrize("position", [0, 2])
    def test_it_sends_the_position(self, requests_mock: Mocker, position: int) -> None:
        requests_mock.post(_item_url(COLOURS_IRI), json=_created_node("warm"))
        primitives.create_node(
            SESSION, SHORTCODE, WARM, project=PROJECT_HANDLE, parent=COLOURS_HANDLE, position=position
        ).expect()
        assert requests_mock.request_history[0].json()["position"] == position

    @pytest.mark.parametrize(
        "parent",
        [
            None,
            COLOURS_HANDLE,
            replace(_node_handle("warm"), server="http://other"),
            replace(_node_handle("warm"), shortcode="0001"),
            replace(_node_handle("warm"), vocabulary_name="other"),
            _node_handle("cold"),
        ],
    )
    def test_it_searches_the_parent_node(
        self, requests_mock: Mocker, parent: ControlledVocabularyHandle | NodeHandle | None
    ) -> None:
        parent = parent and replace(parent, iri="wrong-iri")
        _mock_tree(requests_mock, _node_json("cold"), _node_json("light", _node_json("warm")))
        requests_mock.post(_item_url(_node_iri("warm")), json=_created_node("red"))
        result = primitives.create_node(SESSION, SHORTCODE, RED, project=PROJECT_HANDLE, parent=parent)
        assert result == Success(Created(context=RED_CONTEXT, iri=_node_iri("red")))

    @pytest.mark.parametrize("parent", [None, replace(COLOURS_HANDLE, name="other", iri="x"), _node_handle("cold")])
    def test_it_searches_the_vocabulary_of_a_top_level_node(
        self, requests_mock: Mocker, parent: ControlledVocabularyHandle | NodeHandle | None
    ) -> None:
        _mock_vocabularies(requests_mock, "colours")
        requests_mock.post(_item_url(COLOURS_IRI), json=_created_node("warm"))
        result = primitives.create_node(SESSION, SHORTCODE, WARM, project=PROJECT_HANDLE, parent=parent)
        assert result == Success(Created(context=WARM_CONTEXT, iri=_node_iri("warm")))

    @pytest.mark.parametrize("definition", [WARM, RED])
    def test_the_vocabulary_does_not_exist(self, requests_mock: Mocker, definition: NodeDefinition) -> None:
        _mock_vocabularies(requests_mock)
        result = primitives.create_node(SESSION, SHORTCODE, definition, project=PROJECT_HANDLE)
        assert result == Failure(NotFound(context=COLOURS_CONTEXT))

    def test_the_parent_node_does_not_exist(self, requests_mock: Mocker) -> None:
        _mock_tree(requests_mock, _node_json("cold"))
        result = primitives.create_node(SESSION, SHORTCODE, RED, project=PROJECT_HANDLE)
        assert result == Failure(NotFound(context=WARM_CONTEXT))

    def test_the_project_does_not_exist(self, requests_mock: Mocker) -> None:
        requests_mock.get(PROJECT_URL, status_code=404)
        result = primitives.create_node(SESSION, SHORTCODE, WARM, parent=COLOURS_HANDLE)
        assert result == Failure(NotFound(context=PROJECT))

    @pytest.mark.parametrize("status", [400, 403])
    def test_it_exists(self, requests_mock: Mocker, status: int) -> None:
        requests_mock.post(_item_url(_node_iri("warm")), status_code=status)
        _mock_tree(requests_mock, _node_json("warm", _node_json("red")))
        parent = _node_handle("warm")
        result = primitives.create_node(SESSION, SHORTCODE, RED, project=PROJECT_HANDLE, parent=parent)
        assert result == Failure(AlreadyExists(context=RED_CONTEXT, iri=_node_iri("red")))

    @pytest.mark.parametrize(
        "tree",
        [
            [_node_json("warm"), _node_json("red")],
            [_node_json("warm"), _node_json("cold", _node_json("red"))],
            [_node_json("warm", _node_json("dark", _node_json("red")))],
            [_node_json("warm")],
            [_node_json("warm"), _node_json("cold", {"id": "x", "name": "warm", "children": [_node_json("red")]})],
        ],
    )
    def test_the_name_is_in_use_at_another_place(self, requests_mock: Mocker, tree: list[dict[str, Any]]) -> None:
        requests_mock.post(_item_url(_node_iri("warm")), status_code=400, json={"message": "The name is used."})
        _mock_tree(requests_mock, *tree)
        parent = _node_handle("warm")
        result = primitives.create_node(SESSION, SHORTCODE, RED, project=PROJECT_HANDLE, parent=parent)
        assert result == Failure(Rejected(context=RED_CONTEXT, reason="The name is used."))

    def test_the_caller_has_no_right(self, requests_mock: Mocker) -> None:
        requests_mock.post(_item_url(COLOURS_IRI), status_code=403)
        _mock_tree(requests_mock)
        result = primitives.create_node(SESSION, SHORTCODE, WARM, project=PROJECT_HANDLE, parent=COLOURS_HANDLE)
        assert result == Failure(MissingRight(context=WARM_CONTEXT, needs=RequiredRole.PROJECT_ADMIN))

    def test_the_parent_disappeared(self, requests_mock: Mocker) -> None:
        requests_mock.post(_item_url(_node_iri("warm")), status_code=400)
        _mock_tree(requests_mock, _node_json("cold"))
        parent = _node_handle("warm")
        result = primitives.create_node(SESSION, SHORTCODE, RED, project=PROJECT_HANDLE, parent=parent)
        assert result == Failure(NotFound(context=WARM_CONTEXT))

    def test_the_vocabulary_disappeared(self, requests_mock: Mocker) -> None:
        requests_mock.post(_item_url(COLOURS_IRI), status_code=400)
        _mock_vocabularies(requests_mock)
        result = primitives.create_node(SESSION, SHORTCODE, WARM, project=PROJECT_HANDLE, parent=COLOURS_HANDLE)
        assert result == Failure(NotFound(context=COLOURS_CONTEXT))

    @pytest.mark.parametrize(("status", "error"), [(500, ServerError), (409, UnexpectedStatusError)])
    def test_other_status_codes_are_defects(self, requests_mock: Mocker, status: int, error: type[Exception]) -> None:
        requests_mock.post(_item_url(COLOURS_IRI), status_code=status)
        with pytest.raises(error):
            primitives.create_node(SESSION, SHORTCODE, WARM, project=PROJECT_HANDLE, parent=COLOURS_HANDLE)


class TestReadControlledVocabulary:
    def test_it_finds_the_name(self, requests_mock: Mocker) -> None:
        _mock_vocabularies(requests_mock, "colours")
        assert primitives.read_controlled_vocabulary(SESSION, SHORTCODE, "colours") == Success(COLOURS_HANDLE)

    @pytest.mark.parametrize("status", [400, 404])
    def test_the_project_does_not_exist(self, requests_mock: Mocker, status: int) -> None:
        requests_mock.get(ALL_LISTS_URL, status_code=status)
        result = primitives.read_controlled_vocabulary(SESSION, SHORTCODE, "colours")
        assert result == Failure(NotFound(context=PROJECT))

    def test_all_vocabularies_that_have_a_name(self, requests_mock: Mocker) -> None:
        json = {"lists": [{"id": COLOURS_IRI, "name": "colours"}, {"id": "http://rdfh.ch/lists/0854/unnamed"}]}
        requests_mock.get(ALL_LISTS_URL, json=json)
        found = primitives.read_controlled_vocabularies(SESSION, SHORTCODE)
        assert found == Success({"colours": COLOURS_HANDLE})


class TestReadNodes:
    def test_all_levels_in_one_request_with_a_handle(self, requests_mock: Mocker) -> None:
        _mock_tree(requests_mock, _node_json("warm", _node_json("red", _node_json("crimson"))), _node_json("cold"))
        result = primitives.read_nodes(SESSION, SHORTCODE, "colours", vocabulary=COLOURS_HANDLE)
        children = {
            COLOURS_IRI: Siblings(nodes=(_node_handle("warm"), _node_handle("cold"))),
            _node_iri("warm"): Siblings(nodes=(_node_handle("red", "warm"),)),
            _node_iri("red"): Siblings(nodes=(_node_handle("crimson", "red"),)),
            _node_iri("crimson"): Siblings(),
            _node_iri("cold"): Siblings(),
        }
        assert result == Success(NodesOnServer(children=children))
        assert _requests(requests_mock) == [("GET", _item_url(COLOURS_IRI))]

    @pytest.mark.parametrize(
        "handle",
        [
            None,
            replace(COLOURS_HANDLE, server="http://other", iri="x"),
            replace(COLOURS_HANDLE, shortcode="0001", iri="x"),
            replace(COLOURS_HANDLE, name="other", iri="x"),
        ],
    )
    def test_it_searches_the_vocabulary(self, requests_mock: Mocker, handle: ControlledVocabularyHandle | None) -> None:
        _mock_tree(requests_mock, _node_json("warm"))
        result = primitives.read_nodes(SESSION, SHORTCODE, "colours", vocabulary=handle)
        assert result.expect().handles == (_node_handle("warm"),)

    def test_a_node_without_a_name_has_no_handle_but_a_position(self, requests_mock: Mocker) -> None:
        without_name = {"id": "x", "children": [_node_json("red")]}
        _mock_tree(requests_mock, without_name, {"id": _node_iri("cold"), "name": "cold"})
        result = primitives.read_nodes(SESSION, SHORTCODE, "colours", vocabulary=COLOURS_HANDLE)
        children = {COLOURS_IRI: Siblings(nodes=(None, _node_handle("cold"))), _node_iri("cold"): Siblings()}
        assert result == Success(NodesOnServer(children=children))

    def test_the_vocabulary_does_not_exist(self, requests_mock: Mocker) -> None:
        requests_mock.get(_item_url(COLOURS_IRI), status_code=404)
        result = primitives.read_nodes(SESSION, SHORTCODE, "colours", vocabulary=COLOURS_HANDLE)
        assert result == Failure(NotFound(context=COLOURS_CONTEXT))
