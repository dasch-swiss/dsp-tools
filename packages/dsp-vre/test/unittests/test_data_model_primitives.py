"""The primitives of the data model, and the requests of the operation that only validates."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from dataclasses import replace
from typing import TYPE_CHECKING
from typing import Any
from urllib.parse import quote

import pytest
from rdflib import OWL
from rdflib import RDFS
from rdflib import XSD
from rdflib import Graph
from rdflib import Literal
from rdflib import Namespace
from rdflib import URIRef

from dsp_vre import vre_data_model
from dsp_vre._constants import KNORA_API
from dsp_vre._constants import KNOWN_USER
from dsp_vre._constants import PROJECT_ADMIN
from dsp_vre._constants import PROJECT_MEMBER
from dsp_vre._constants import SALSAH_GUI
from dsp_vre._constants import UNKNOWN_USER
from dsp_vre._controlled_vocabularies.models.handles import ControlledVocabularyHandle
from dsp_vre._core.models.login import Login
from dsp_vre._data_model.models.definitions import CardinalityDefinition
from dsp_vre._data_model.models.definitions import ClassDefinition
from dsp_vre._data_model.models.definitions import PropertyDefinition
from dsp_vre._data_model.models.on_server import DataModelsOnServer
from dsp_vre._data_model.models.on_server import DataModelVersion
from dsp_vre._data_model.models.on_server import InDataModel
from dsp_vre._data_model.models.visibility import VisibilityDefinition
from dsp_vre._data_model.models.visibility import VisibilityTarget
from dsp_vre._data_model.primitives.cardinalities import add_cardinality
from dsp_vre._data_model.primitives.classes import create_class
from dsp_vre._data_model.primitives.data_models import create_data_model
from dsp_vre._data_model.primitives.data_models import read_data_models
from dsp_vre._data_model.primitives.properties import create_property
from dsp_vre._data_model.primitives.visibilities import add_visibility
from dsp_vre._data_model.primitives.visibilities import read_visibilities
from dsp_vre._models.complete_input import ExistingItems
from dsp_vre._project.models.handle import ProjectHandle
from dsp_vre.vre_data_model import names
from dsp_vre.vre_data_model import validate_data_model
from dsp_vre.vre_permissions import FileVisibility
from dsp_vre.vre_permissions import Visibility
from dsp_vre.vre_results import AlreadyExists
from dsp_vre.vre_results import Conflict
from dsp_vre.vre_results import ControlledVocabularyContext
from dsp_vre.vre_results import Created
from dsp_vre.vre_results import DataModelContext
from dsp_vre.vre_results import Failure
from dsp_vre.vre_results import MalformedAnswerError
from dsp_vre.vre_results import MissingRight
from dsp_vre.vre_results import NotFound
from dsp_vre.vre_results import PermissionSettingsContext
from dsp_vre.vre_results import ProjectContext
from dsp_vre.vre_results import Rejected
from dsp_vre.vre_results import RequiredRole
from dsp_vre.vre_results import ServerError
from dsp_vre.vre_results import Success
from dsp_vre.vre_results import UnexpectedStatusError
from dsp_vre.vre_results import VisibilityMismatch
from dsp_vre.vre_results import Written
from dsp_vre.vre_session import Session
from dsp_vre.vre_texts import comment
from dsp_vre.vre_texts import label

if TYPE_CHECKING:
    from requests_mock import Mocker

    from dsp_vre.vre_results import Problem
    from dsp_vre.vre_results import Result

SERVER = "http://localhost:3333"
SESSION = Session(server=SERVER, authentication=Login(server=SERVER, email="e", password="p", token="t"))
SHORTCODE = "0854"
PROJECT_IRI = "http://rdfh.ch/projects/0854"
BIBLIO_IRI = f"{SERVER}/ontology/0854/biblio/v2"
ATLAS_IRI = f"{SERVER}/ontology/0854/atlas/v2"
BIBLIO_RDF = Namespace(f"{BIBLIO_IRI}#")

PROJECT_URL = f"{SERVER}/admin/projects/shortcode/0854"
DATA_MODELS_URL = f"{SERVER}/v2/ontologies"
METADATA_URL = f"{SERVER}/v2/ontologies/metadata"
CLASSES_URL = f"{SERVER}/v2/ontologies/classes"
PROPERTIES_URL = f"{SERVER}/v2/ontologies/properties"
CARDINALITIES_URL = f"{SERVER}/v2/ontologies/cardinalities"
LISTS_URL = f"{SERVER}/admin/lists?projectShortcode=0854"
PERMISSIONS_URL = f"{SERVER}/admin/permissions/doap"
READ_PERMISSIONS_URL = f"{PERMISSIONS_URL}/{quote(PROJECT_IRI, safe='')}"

STALE = "Ontology http://localhost:3333/ontology/0854/biblio/v2 has been modified by another user, please reload it."
INVALID = "The label is not valid."

BIBLIO, ATLAS = names("biblio"), names("atlas")
BIBLIO_CONTEXT = DataModelContext(data_model="biblio")
PROJECT = ProjectContext(shortcode=SHORTCODE)
HANDLE = ProjectHandle(server=SERVER, shortcode=SHORTCODE, iri=PROJECT_IRI)

BOOK, PAGE, NOVEL = BIBLIO.cls("Book"), BIBLIO.cls("Page"), BIBLIO.cls("Novel")
TITLE, NOTE = BIBLIO.prop("title"), BIBLIO.prop("note")
LABEL = label(en="Label")
BIBLIO_MODEL = vre_data_model.data_model(BIBLIO, label="Bibliography", comment="Books")


def _version(date: str, data_model: str = "biblio") -> DataModelVersion:
    literal = Literal(date, datatype=XSD.dateTimeStamp)
    return DataModelVersion(server=SERVER, shortcode=SHORTCODE, data_model=data_model, last_modification_date=literal)


FIRST, SECOND, THIRD = "2026-01-01T00:00:00Z", "2026-01-02T00:00:00Z", "2026-01-03T00:00:00Z"
V1, V2, V3 = _version(FIRST), _version(SECOND), _version(THIRD)

PREFIXES = f"""
@prefix owl: <{OWL}> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix salsah-gui: <http://api.knora.org/ontology/salsah-gui/v2#> .
@prefix knora-api: <{KNORA_API}> .
@prefix biblio: <{BIBLIO_IRI}#> .
@prefix atlas: <{ATLAS_IRI}#> .
"""
BIBLIO_TURTLE = f"""{PREFIXES}
<{BIBLIO_IRI}> a owl:Ontology ; knora-api:lastModificationDate "{SECOND}"^^xsd:dateTimeStamp .
biblio:Book a owl:Class ; rdfs:subClassOf knora-api:Resource,
    [ a owl:Restriction ; owl:onProperty biblio:title ; salsah-gui:guiOrder 4 ],
    [ a owl:Restriction ; owl:onProperty biblio:note ],
    [ a owl:Restriction ; owl:onProperty knora-api:hasPermissions ; knora-api:isInherited true ] .
biblio:Page a owl:Class ; rdfs:subClassOf knora-api:StillImageRepresentation,
    [ a owl:Restriction ; owl:onProperty knora-api:isPartOf ; salsah-gui:guiOrder 0 ] .
biblio:Scan a owl:Class ; rdfs:subClassOf biblio:Page,
    [ a owl:Restriction ; owl:onProperty knora-api:isPartOf ; salsah-gui:guiOrder 0 ; knora-api:isInherited true ] .
biblio:title a owl:ObjectProperty .
biblio:note a owl:DatatypeProperty .
knora-api:Resource a owl:Class .
"""
ATLAS_TURTLE = f"""{PREFIXES}
<{ATLAS_IRI}> a owl:Ontology ; knora-api:lastModificationDate "{FIRST}"^^xsd:dateTimeStamp .
atlas:Map a owl:Class ; rdfs:subClassOf biblio:Scan .
"""


def _json_ld(date: str, iri: str = BIBLIO_IRI) -> dict[str, Any]:
    return {
        "@id": iri,
        "@type": f"{OWL}Ontology",
        f"{KNORA_API}lastModificationDate": {"@type": str(XSD.dateTimeStamp), "@value": date},
    }


def _mock_project(requests_mock: Mocker, *iris: str) -> None:
    requests_mock.get(PROJECT_URL, json={"project": {"id": PROJECT_IRI, "ontologies": list(iris)}})


def _mock_data_models(requests_mock: Mocker, turtle: str = BIBLIO_TURTLE) -> None:
    _mock_project(requests_mock, BIBLIO_IRI, ATLAS_IRI)
    requests_mock.get(BIBLIO_IRI, text=turtle)
    requests_mock.get(ATLAS_IRI, text=ATLAS_TURTLE)


def _requests(requests_mock: Mocker) -> list[tuple[str, str]]:
    return [(x.method, x.url) for x in requests_mock.request_history]


def _sent(requests_mock: Mocker) -> Graph:
    """The RDF graph of the last request."""
    assert requests_mock.last_request is not None
    data_model = requests_mock.last_request.json()
    items = data_model.pop("@graph")
    graph = Graph()
    for part in (data_model, items):
        graph.parse(data=json.dumps(part), format="json-ld")
    return graph


def _sent_date(requests_mock: Mocker) -> str:
    return str(_sent(requests_mock).value(URIRef(BIBLIO_IRI), KNORA_API.lastModificationDate))


def _plain_class(**kwargs: Any) -> ClassDefinition:
    return ClassDefinition.from_class(vre_data_model.plain_class(NOVEL, label=LABEL, **kwargs))


def _text_property(name: str = "subtitle", **kwargs: Any) -> PropertyDefinition:
    return PropertyDefinition.from_property(
        vre_data_model.text_one_line_property(BIBLIO.prop(name), label=LABEL, **kwargs)
    )


def _cardinality(class_name: vre_data_model.ClassName, name: vre_data_model.PropertyName) -> CardinalityDefinition:
    return CardinalityDefinition.from_cardinality(vre_data_model.one_cardinality(name), class_name=class_name)


class TestReadDataModels:
    def test_the_items_the_versions_and_the_own_positions(self, requests_mock: Mocker) -> None:
        _mock_data_models(requests_mock)
        assert read_data_models(SESSION, SHORTCODE) == Success(
            DataModelsOnServer(
                project=HANDLE,
                items=ExistingItems(
                    data_models=frozenset({"biblio", "atlas"}),
                    plain_classes=frozenset({BOOK}),
                    classes_with_file=frozenset({PAGE, BIBLIO.cls("Scan"), ATLAS.cls("Map")}),
                    properties=frozenset({TITLE, NOTE}),
                ),
                versions={"biblio": V2, "atlas": _version(FIRST, "atlas")},
                positions={
                    BOOK: {TITLE: 4, NOTE: -1},
                    PAGE: {names("knora-api").prop("isPartOf"): 0},
                    BIBLIO.cls("Scan"): {},
                    ATLAS.cls("Map"): {},
                },
            )
        )
        assert [x.headers["Accept"] for x in requests_mock.request_history[1:]] == ["text/turtle"] * 2

    def test_the_position_after_the_last_property(self, requests_mock: Mocker) -> None:
        _mock_data_models(requests_mock)
        on_server = read_data_models(SESSION, SHORTCODE).expect()
        assert [on_server.next_position(x) for x in (BOOK, PAGE, BIBLIO.cls("Scan"), NOVEL)] == [5, 1, 0, 0]

    def test_a_project_without_data_models(self, requests_mock: Mocker) -> None:
        _mock_project(requests_mock)
        found = read_data_models(SESSION, SHORTCODE).expect()
        assert (found.items, dict(found.versions), dict(found.positions)) == (ExistingItems(), {}, {})

    def test_the_project_does_not_exist(self, requests_mock: Mocker) -> None:
        requests_mock.get(PROJECT_URL, status_code=404)
        assert read_data_models(SESSION, SHORTCODE) == Failure(NotFound(context=PROJECT))

    @pytest.mark.parametrize("answer", ["<html>", BIBLIO_TURTLE.replace("guiOrder 4", 'guiOrder "first"')])
    def test_a_malformed_answer(self, requests_mock: Mocker, answer: str) -> None:
        _mock_data_models(requests_mock, answer)
        with pytest.raises(MalformedAnswerError):
            read_data_models(SESSION, SHORTCODE)


class TestCreateDataModel:
    def test_one_request_with_a_handle(self, requests_mock: Mocker) -> None:
        requests_mock.post(DATA_MODELS_URL, json=_json_ld(FIRST))
        result = create_data_model(SESSION, SHORTCODE, BIBLIO_MODEL, project=HANDLE)
        assert result == Success(InDataModel(done=Created(context=BIBLIO_CONTEXT, iri=BIBLIO_IRI), version=V1))
        assert [x.json() for x in requests_mock.request_history] == [
            {
                f"{KNORA_API}attachedToProject": {"@id": PROJECT_IRI},
                f"{KNORA_API}ontologyName": "biblio",
                "http://www.w3.org/2000/01/rdf-schema#label": "Bibliography",
                "http://www.w3.org/2000/01/rdf-schema#comment": "Books",
            }
        ]

    def test_without_a_handle_it_reads_the_project(self, requests_mock: Mocker) -> None:
        _mock_project(requests_mock)
        requests_mock.post(DATA_MODELS_URL, json=_json_ld(FIRST))
        assert isinstance(create_data_model(SESSION, SHORTCODE, BIBLIO_MODEL), Success)
        assert requests_mock.last_request is not None
        assert requests_mock.last_request.json()[f"{KNORA_API}attachedToProject"] == {"@id": PROJECT_IRI}

    @pytest.mark.parametrize("status", [400, 403])
    def test_it_exists(self, requests_mock: Mocker, status: int) -> None:
        requests_mock.post(DATA_MODELS_URL, status_code=status)
        _mock_data_models(requests_mock)
        result = create_data_model(SESSION, SHORTCODE, BIBLIO_MODEL, project=HANDLE)
        assert result == Failure(AlreadyExists(context=BIBLIO_CONTEXT, iri=BIBLIO_IRI))

    @pytest.mark.parametrize(
        ("status", "problem"),
        [
            (400, Rejected(context=BIBLIO_CONTEXT, reason=INVALID)),
            (404, Rejected(context=BIBLIO_CONTEXT, reason=INVALID)),
            (403, MissingRight(context=BIBLIO_CONTEXT, needs=RequiredRole.PROJECT_ADMIN)),
        ],
    )
    def test_a_refusal(self, requests_mock: Mocker, status: int, problem: Problem) -> None:
        requests_mock.post(DATA_MODELS_URL, status_code=status, json={"message": INVALID})
        _mock_project(requests_mock)
        assert create_data_model(SESSION, SHORTCODE, BIBLIO_MODEL, project=HANDLE) == Failure(problem)


@dataclass(frozen=True)
class Case:
    """A primitive that writes an item into a data model. The item does not exist."""

    url: str
    write: Callable[..., Result[InDataModel[Any], Any]]
    context: Any


CASES = [
    Case(CLASSES_URL, lambda **kwargs: create_class(SESSION, SHORTCODE, _plain_class(), **kwargs), NOVEL),
    Case(
        PROPERTIES_URL,
        lambda **kwargs: create_property(SESSION, SHORTCODE, _text_property(), **kwargs),
        BIBLIO.prop("subtitle"),
    ),
    Case(
        CARDINALITIES_URL,
        lambda **kwargs: add_cardinality(SESSION, SHORTCODE, _cardinality(PAGE, TITLE), position=0, **kwargs),
        _cardinality(PAGE, TITLE).as_context(),
    ),
]


@pytest.mark.parametrize("case", CASES, ids=["class", "property", "cardinality"])
class TestTheVersionOfTheDataModel:
    def test_the_given_version_is_in_the_request_and_the_next_one_in_the_success(
        self, requests_mock: Mocker, case: Case
    ) -> None:
        requests_mock.post(case.url, json=_json_ld(SECOND))
        written = case.write(version=V1).expect()
        assert (written.version, written.done.context) == (V2, case.context)
        assert _requests(requests_mock) == [("POST", case.url)]
        assert _sent_date(requests_mock) == FIRST

    @pytest.mark.parametrize(
        "version", [None, _version(THIRD, "atlas"), replace(V3, shortcode="0001"), replace(V3, server="http://other")]
    )
    def test_without_a_version_of_the_data_model_it_reads_the_version(
        self, requests_mock: Mocker, case: Case, version: DataModelVersion | None
    ) -> None:
        requests_mock.get(METADATA_URL, json={"@graph": [_json_ld(THIRD, ATLAS_IRI), _json_ld(SECOND)]})
        requests_mock.post(case.url, json=_json_ld(THIRD))
        written = case.write(version=version, project=HANDLE).expect()
        assert (written.version, written.done.context) == (V3, case.context)
        assert _requests(requests_mock) == [("GET", METADATA_URL), ("POST", case.url)]
        assert requests_mock.request_history[0].headers["X-Knora-Accept-Project"] == PROJECT_IRI
        assert _sent_date(requests_mock) == SECOND

    def test_without_a_handle_it_reads_the_project(self, requests_mock: Mocker, case: Case) -> None:
        requests_mock.get(PROJECT_URL, status_code=404)
        assert case.write() == Failure(NotFound(context=PROJECT))
        assert _requests(requests_mock) == [("GET", PROJECT_URL)]

    def test_the_data_model_does_not_exist(self, requests_mock: Mocker, case: Case) -> None:
        requests_mock.get(METADATA_URL, json={"@graph": [_json_ld(THIRD, ATLAS_IRI)]})
        assert case.write(project=HANDLE) == Failure(NotFound(context=BIBLIO_CONTEXT))
        assert ("POST", case.url) not in _requests(requests_mock)

    @pytest.mark.parametrize("status", [400, 404])
    def test_the_data_model_disappeared(self, requests_mock: Mocker, case: Case, status: int) -> None:
        requests_mock.post(case.url, status_code=status)
        _mock_project(requests_mock)
        assert case.write(version=V1) == Failure(NotFound(context=BIBLIO_CONTEXT))

    def test_another_client_changed_the_data_model(self, requests_mock: Mocker, case: Case) -> None:
        requests_mock.post(case.url, status_code=400, json={"message": STALE})
        _mock_data_models(requests_mock)
        assert case.write(version=V1) == Failure(Conflict(context=case.context))
        assert _requests(requests_mock).count(("POST", case.url)) == 1

    @pytest.mark.parametrize("status", [400, 404])
    def test_the_server_rejects_the_item(self, requests_mock: Mocker, case: Case, status: int) -> None:
        requests_mock.post(case.url, status_code=status, json={"message": INVALID})
        _mock_data_models(requests_mock)
        assert case.write(version=V1) == Failure(Rejected(context=case.context, reason=INVALID))

    def test_the_text_of_an_old_version_with_another_status(self, requests_mock: Mocker, case: Case) -> None:
        requests_mock.post(case.url, status_code=403, json={"message": STALE})
        _mock_data_models(requests_mock)
        problem = MissingRight(context=case.context, needs=RequiredRole.PROJECT_ADMIN)
        assert case.write(version=V1) == Failure(problem)

    def test_the_user_has_no_right(self, requests_mock: Mocker, case: Case) -> None:
        requests_mock.post(case.url, status_code=403)
        _mock_data_models(requests_mock)
        assert case.write(version=V1) == Failure(MissingRight(context=case.context, needs=RequiredRole.PROJECT_ADMIN))

    @pytest.mark.parametrize("status", [400, 403, 404])
    def test_the_project_does_not_exist(self, requests_mock: Mocker, case: Case, status: int) -> None:
        requests_mock.post(case.url, status_code=status)
        requests_mock.get(PROJECT_URL, status_code=404)
        assert case.write(version=V1) == Failure(NotFound(context=PROJECT))

    @pytest.mark.parametrize("answer", [{"text": "<html>"}, {"json": {}}, {"json": _json_ld(FIRST, ATLAS_IRI)}])
    def test_an_answer_without_a_version(self, requests_mock: Mocker, case: Case, answer: dict[str, Any]) -> None:
        requests_mock.post(case.url, **answer)
        with pytest.raises(MalformedAnswerError):
            case.write(version=V1)
        assert _requests(requests_mock) == [("POST", case.url)]

    def test_an_unknown_status(self, requests_mock: Mocker, case: Case) -> None:
        requests_mock.post(case.url, status_code=409)
        with pytest.raises(UnexpectedStatusError):
            case.write(version=V1)
        assert _requests(requests_mock) == [("POST", case.url)]

    def test_a_server_error_is_a_defect(self, requests_mock: Mocker, case: Case) -> None:
        requests_mock.post(case.url, status_code=500)
        with pytest.raises(ServerError):
            case.write(version=V1)
        assert _requests(requests_mock) == [("POST", case.url)]


class TestCreateClass:
    def test_the_request(self, requests_mock: Mocker) -> None:
        requests_mock.post(CLASSES_URL, json=_json_ld(SECOND))
        result = create_class(SESSION, SHORTCODE, _plain_class(project_super_classes=[BOOK]), version=V1)
        created = Created(context=NOVEL, iri=f"{BIBLIO_IRI}#Novel")
        assert result == Success(InDataModel(done=created, version=V2))
        assert (BIBLIO_RDF.Novel, RDFS.subClassOf, BIBLIO_RDF.Book) in _sent(requests_mock)

    @pytest.mark.parametrize("message", ["The class exists.", STALE])
    def test_it_exists(self, requests_mock: Mocker, message: str) -> None:
        requests_mock.post(CLASSES_URL, status_code=400, json={"message": message})
        _mock_data_models(requests_mock)
        book = ClassDefinition.from_class(vre_data_model.plain_class(BOOK, label=LABEL))
        result = create_class(SESSION, SHORTCODE, book, version=V1)
        assert result == Failure(AlreadyExists(context=BOOK, iri=f"{BIBLIO_IRI}#Book"))

    def test_a_super_class_is_missing(self, requests_mock: Mocker) -> None:
        requests_mock.post(CLASSES_URL, status_code=400)
        _mock_data_models(requests_mock)
        definition = _plain_class(project_super_classes=[BOOK, BIBLIO.cls("Work")])
        result = create_class(SESSION, SHORTCODE, definition, version=V1)
        assert result == Failure(NotFound(context=BIBLIO.cls("Work")))

    def test_a_server_error_for_a_missing_item_of_another_data_model(self, requests_mock: Mocker) -> None:
        requests_mock.post(CLASSES_URL, status_code=500)
        _mock_data_models(requests_mock)
        missing = names("music").cls("Song")
        result = create_class(SESSION, SHORTCODE, _plain_class(project_super_classes=[missing]), version=V1)
        assert result == Failure(NotFound(context=missing))

    def test_a_server_error_with_an_item_of_another_data_model_that_exists(self, requests_mock: Mocker) -> None:
        requests_mock.post(CLASSES_URL, status_code=500)
        _mock_data_models(requests_mock)
        with pytest.raises(ServerError):
            create_class(SESSION, SHORTCODE, _plain_class(project_super_classes=[ATLAS.cls("Map")]), version=V1)

    def test_a_server_error_for_a_class_that_exists(self, requests_mock: Mocker) -> None:
        requests_mock.post(CLASSES_URL, status_code=500)
        _mock_data_models(requests_mock)
        book = ClassDefinition.from_class(
            vre_data_model.plain_class(BOOK, label=LABEL, project_super_classes=[ATLAS.cls("Map")])
        )
        with pytest.raises(ServerError):
            create_class(SESSION, SHORTCODE, book, version=V1)


class TestCreateProperty:
    GENRE = PropertyDefinition.from_property(
        vre_data_model.controlled_vocabulary_property(
            BIBLIO.prop("genre"),
            label=LABEL,
            controlled_vocabulary=vre_data_model.controlled_vocabulary_ref(name="genres"),
        )
    )

    def test_the_request(self, requests_mock: Mocker) -> None:
        requests_mock.post(PROPERTIES_URL, json=_json_ld(SECOND))
        definition = _text_property(subject_class=BOOK, comment=comment(en="Below the title"))
        result = create_property(SESSION, SHORTCODE, definition, version=V1)
        created = Created(context=BIBLIO.prop("subtitle"), iri=f"{BIBLIO_IRI}#subtitle")
        assert result == Success(InDataModel(done=created, version=V2))
        sent = _sent(requests_mock)
        assert (BIBLIO_RDF.subtitle, KNORA_API.subjectType, BIBLIO_RDF.Book) in sent
        assert (BIBLIO_RDF.subtitle, KNORA_API.objectType, KNORA_API.TextValue) in sent
        assert (BIBLIO_RDF.subtitle, RDFS.comment, Literal("Below the title", lang="en")) in sent

    @pytest.mark.parametrize(
        ("changes", "reads"),
        [({}, 0), ({"name": "other"}, 1), ({"shortcode": "0001"}, 1), ({"server": "http://other"}, 1)],
    )
    def test_a_property_of_a_controlled_vocabulary(
        self, requests_mock: Mocker, changes: dict[str, str], reads: int
    ) -> None:
        requests_mock.post(PROPERTIES_URL, json=_json_ld(SECOND))
        requests_mock.get(LISTS_URL, json={"lists": [{"id": "http://rdfh.ch/lists/genres", "name": "genres"}]})
        handle = replace(
            ControlledVocabularyHandle(
                server=SERVER, shortcode=SHORTCODE, name="genres", iri="http://rdfh.ch/lists/genres"
            ),
            **changes,
        )
        assert isinstance(create_property(SESSION, SHORTCODE, self.GENRE, version=V1, vocabulary=handle), Success)
        assert _requests(requests_mock) == [*[("GET", LISTS_URL)] * reads, ("POST", PROPERTIES_URL)]
        gui_attribute = Literal("hlist=<http://rdfh.ch/lists/genres>")
        assert (BIBLIO_RDF.genre, SALSAH_GUI.guiAttribute, gui_attribute) in _sent(requests_mock)

    def test_a_missing_vocabulary_is_found_before_the_write(self, requests_mock: Mocker) -> None:
        requests_mock.get(LISTS_URL, json={"lists": []})
        result = create_property(SESSION, SHORTCODE, self.GENRE, version=V1)
        assert result == Failure(NotFound(context=ControlledVocabularyContext(controlled_vocabulary="genres")))

    def test_it_exists(self, requests_mock: Mocker) -> None:
        requests_mock.post(PROPERTIES_URL, status_code=400)
        _mock_data_models(requests_mock)
        result = create_property(SESSION, SHORTCODE, _text_property("title"), version=V1)
        assert result == Failure(AlreadyExists(context=TITLE, iri=f"{BIBLIO_IRI}#title"))

    @pytest.mark.parametrize(
        ("definition", "missing"),
        [
            (_text_property(subject_class=NOVEL), NOVEL),
            (_text_property(project_super_properties=[BIBLIO.prop("text")]), BIBLIO.prop("text")),
            (
                PropertyDefinition.from_property(
                    vre_data_model.link_property(BIBLIO.prop("link"), label=LABEL, target_restriction=NOVEL)
                ),
                NOVEL,
            ),
            (
                PropertyDefinition.from_property(
                    vre_data_model.link_to_class_with_file_property(
                        BIBLIO.prop("link"), label=LABEL, target_restriction=NOVEL
                    )
                ),
                NOVEL,
            ),
            (
                PropertyDefinition.from_part_property(
                    vre_data_model.is_part_of_property(BIBLIO.prop("partOfNovel"), label=LABEL), target=NOVEL
                ),
                NOVEL,
            ),
        ],
    )
    def test_an_item_that_the_property_refers_to_is_missing(
        self, requests_mock: Mocker, definition: PropertyDefinition, missing: Any
    ) -> None:
        requests_mock.post(PROPERTIES_URL, status_code=400)
        _mock_data_models(requests_mock)
        assert create_property(SESSION, SHORTCODE, definition, version=V1) == Failure(NotFound(context=missing))


class TestAddCardinality:
    @pytest.mark.parametrize(("position", "sent"), [(2, 2), (None, 5)])
    def test_the_request(self, requests_mock: Mocker, position: int | None, sent: int) -> None:
        requests_mock.post(CARDINALITIES_URL, json=_json_ld(SECOND))
        _mock_data_models(requests_mock)
        definition = _cardinality(BOOK, BIBLIO.prop("subtitle"))
        result = add_cardinality(SESSION, SHORTCODE, definition, position=position, version=V1)
        assert result == Success(InDataModel(done=Written(context=definition.as_context()), version=V2))
        graph = _sent(requests_mock)
        restriction = graph.value(BIBLIO_RDF.Book, RDFS.subClassOf)
        assert graph.value(restriction, OWL.onProperty) == BIBLIO_RDF.subtitle
        assert graph.value(restriction, SALSAH_GUI.guiOrder) == Literal(sent)

    def test_the_class_has_the_property(self, requests_mock: Mocker) -> None:
        requests_mock.post(CARDINALITIES_URL, status_code=400)
        _mock_data_models(requests_mock)
        definition = _cardinality(BOOK, TITLE)
        result = add_cardinality(SESSION, SHORTCODE, definition, position=0, version=V1)
        assert result == Failure(AlreadyExists(context=definition.as_context()))

    @pytest.mark.parametrize(
        ("class_name", "property_name", "missing"),
        [(NOVEL, TITLE, NOVEL), (BOOK, BIBLIO.prop("subtitle"), BIBLIO.prop("subtitle"))],
    )
    def test_the_class_or_the_property_is_missing(
        self,
        requests_mock: Mocker,
        class_name: vre_data_model.ClassName,
        property_name: vre_data_model.PropertyName,
        missing: Any,
    ) -> None:
        requests_mock.post(CARDINALITIES_URL, status_code=404)
        _mock_data_models(requests_mock)
        definition = _cardinality(class_name, property_name)
        result = add_cardinality(SESSION, SHORTCODE, definition, position=0, version=V1)
        assert result == Failure(NotFound(context=missing))

    def test_an_inherited_or_built_in_property_does_not_count(self, requests_mock: Mocker) -> None:
        requests_mock.post(CARDINALITIES_URL, status_code=400, json={"message": INVALID})
        _mock_data_models(requests_mock)
        definition = _cardinality(BIBLIO.cls("Scan"), names("knora-api").prop("isPartOf"))
        result = add_cardinality(SESSION, SHORTCODE, definition, position=0, version=V1)
        assert result == Failure(Rejected(context=definition.as_context(), reason=INVALID))


PRIVATE = [("CR", PROJECT_ADMIN), ("D", PROJECT_MEMBER)]
LIMITED_VIEW = [*PRIVATE, ("RV", KNOWN_USER), ("RV", UNKNOWN_USER)]
INTERNAL = "http://www.knora.org/ontology/0854/biblio#"
IMAGE_FILE = "hasStillImageFileValue"


def _has_permissions(grants: list[tuple[str, str]]) -> list[dict[str, Any]]:
    return [{"name": name, "additionalInformation": group, "permissionCode": None} for name, group in grants]


def _permission(
    grants: list[tuple[str, str]], for_class: str | None = None, for_property: str | None = None
) -> dict[str, Any]:
    return {
        "iri": "permission-iri",
        "forProject": PROJECT_IRI,
        "forGroup": None,
        "forResourceClass": for_class,
        "forProperty": for_property,
        "hasPermissions": _has_permissions(grants),
    }


def _mock_permissions(requests_mock: Mocker, *permissions: dict[str, Any]) -> None:
    of_project = _permission(PRIVATE) | {"forGroup": PROJECT_MEMBER}
    requests_mock.get(READ_PERMISSIONS_URL, json={"default_object_access_permissions": [of_project, *permissions]})


def _image_class(**kwargs: Any) -> vre_data_model.ImageClass:
    return vre_data_model.image_class(PAGE, label=LABEL, **kwargs)


def _files_of(cls: vre_data_model.ImageClass) -> VisibilityDefinition:
    files = VisibilityDefinition.from_files(cls)
    assert files is not None
    return files


PRIVATE_PAGE = VisibilityDefinition.from_class(_image_class(visibility=Visibility.PRIVATE))
PRIVATE_TITLE = VisibilityDefinition.from_property(
    vre_data_model.text_one_line_property(TITLE, label=LABEL, visibility=Visibility.PRIVATE)
)
PRIVATE_FILES = _files_of(_image_class(visibility=Visibility.PRIVATE))
LIMITED_FILES = _files_of(_image_class(file_visibility=FileVisibility.LIMITED_VIEW))


class TestVisibilities:
    @pytest.mark.parametrize(
        ("definition", "for_class", "for_property", "grants"),
        [
            (PRIVATE_PAGE, f"{BIBLIO_IRI}#Page", None, PRIVATE),
            (PRIVATE_TITLE, None, f"{BIBLIO_IRI}#title", PRIVATE),
            (PRIVATE_FILES, f"{BIBLIO_IRI}#Page", f"{KNORA_API}{IMAGE_FILE}", PRIVATE),
            (LIMITED_FILES, f"{BIBLIO_IRI}#Page", f"{KNORA_API}{IMAGE_FILE}", LIMITED_VIEW),
        ],
        ids=["class", "property", "private files", "limited view"],
    )
    def test_the_request(
        self,
        requests_mock: Mocker,
        definition: VisibilityDefinition,
        for_class: str | None,
        for_property: str | None,
        grants: list[tuple[str, str]],
    ) -> None:
        requests_mock.post(PERMISSIONS_URL, json={})
        result = add_visibility(SESSION, SHORTCODE, definition, project=HANDLE)
        assert result == Success(Written(context=definition.as_context()))
        assert [x.json() for x in requests_mock.request_history] == [
            {
                "forProject": PROJECT_IRI,
                "forResourceClass": for_class,
                "forProperty": for_property,
                "hasPermissions": _has_permissions(grants),
            }
        ]

    @pytest.mark.parametrize(
        ("factory", "file_value"),
        [
            (vre_data_model.audio_class, "hasAudioFileValue"),
            (vre_data_model.compressed_archive_class, "hasArchiveFileValue"),
            (vre_data_model.document_class, "hasDocumentFileValue"),
            (vre_data_model.image_class, IMAGE_FILE),
            (vre_data_model.text_class, "hasTextFileValue"),
            (vre_data_model.video_class, "hasMovingImageFileValue"),
        ],
    )
    def test_the_files_of_each_kind_of_class(self, factory: Callable[..., Any], file_value: str) -> None:
        files = VisibilityDefinition.from_files(factory(PAGE, label=LABEL, visibility=Visibility.PRIVATE))
        assert files is not None
        assert files.target.property_name == names("knora-api").prop(file_value)
        assert (files.visibility, files.is_public) == (FileVisibility.PRIVATE, False)

    def test_a_plain_class_has_no_files(self) -> None:
        plain = vre_data_model.plain_class(BOOK, label=LABEL, visibility=Visibility.PRIVATE)
        assert VisibilityDefinition.from_files(plain) is None

    def test_the_targets_and_grants_on_the_server(self, requests_mock: Mocker) -> None:
        file_value = f"http://www.knora.org/ontology/knora-base#{IMAGE_FILE}"
        _mock_permissions(
            requests_mock,
            _permission(PRIVATE, for_class=f"{INTERNAL}Page"),
            _permission(LIMITED_VIEW, for_class=f"{INTERNAL}Page", for_property=file_value),
            _permission(PRIVATE, for_property=f"{INTERNAL}title"),
            _permission(LIMITED_VIEW, for_class=f"{INTERNAL}Page", for_property="urn:unknown"),
        )
        assert read_visibilities(SESSION, SHORTCODE, project=HANDLE) == Success(
            {
                VisibilityTarget(class_name=PAGE): frozenset(PRIVATE),
                LIMITED_FILES.target: frozenset(LIMITED_VIEW),
                VisibilityTarget(property_name=TITLE): frozenset(PRIVATE),
            }
        )

    def test_without_a_handle_it_reads_the_project(self, requests_mock: Mocker) -> None:
        requests_mock.get(PROJECT_URL, status_code=404)
        expected = Failure(NotFound(context=PROJECT))
        assert add_visibility(SESSION, SHORTCODE, PRIVATE_PAGE) == expected
        assert read_visibilities(SESSION, SHORTCODE) == expected
        assert _requests(requests_mock) == [("GET", PROJECT_URL)] * 2

    def test_a_user_without_a_right_cannot_read(self, requests_mock: Mocker) -> None:
        requests_mock.get(READ_PERMISSIONS_URL, status_code=403)
        context = PermissionSettingsContext(shortcode=SHORTCODE)
        problem = MissingRight(context=context, needs=RequiredRole.PROJECT_ADMIN)
        assert read_visibilities(SESSION, SHORTCODE, project=HANDLE) == Failure(problem)

    @pytest.mark.parametrize(
        ("grants", "problem"),
        [
            (PRIVATE[::-1], AlreadyExists(context=PRIVATE_PAGE.as_context())),
            (LIMITED_VIEW, VisibilityMismatch(context=PRIVATE_PAGE.as_context())),
            ([("CR", PROJECT_ADMIN), ("D", KNOWN_USER)], VisibilityMismatch(context=PRIVATE_PAGE.as_context())),
        ],
    )
    def test_the_target_has_a_visibility(
        self, requests_mock: Mocker, grants: list[tuple[str, str]], problem: Problem
    ) -> None:
        requests_mock.post(PERMISSIONS_URL, status_code=400)
        _mock_project(requests_mock)
        _mock_permissions(requests_mock, _permission(grants, for_class=f"{INTERNAL}Page"))
        assert add_visibility(SESSION, SHORTCODE, PRIVATE_PAGE, project=HANDLE) == Failure(problem)

    @pytest.mark.parametrize(
        ("status", "problem"),
        [
            (400, Rejected(context=PRIVATE_TITLE.as_context(), reason=INVALID)),
            (403, MissingRight(context=PRIVATE_TITLE.as_context(), needs=RequiredRole.PROJECT_ADMIN)),
        ],
    )
    def test_a_refusal(self, requests_mock: Mocker, status: int, problem: Problem) -> None:
        requests_mock.post(PERMISSIONS_URL, status_code=status, json={"message": INVALID})
        requests_mock.get(READ_PERMISSIONS_URL, status_code=403)
        _mock_data_models(requests_mock)
        assert add_visibility(SESSION, SHORTCODE, PRIVATE_TITLE, project=HANDLE) == Failure(problem)

    def test_the_item_is_missing(self, requests_mock: Mocker) -> None:
        requests_mock.post(PERMISSIONS_URL, status_code=400)
        _mock_permissions(requests_mock)
        _mock_project(requests_mock)
        assert add_visibility(SESSION, SHORTCODE, PRIVATE_TITLE, project=HANDLE) == Failure(NotFound(context=TITLE))


@pytest.mark.parametrize("status", [200, 403])
@pytest.mark.parametrize("iris", [(), (BIBLIO_IRI, ATLAS_IRI)])
def test_the_validation_sends_only_get_requests(requests_mock: Mocker, iris: tuple[str, ...], status: int) -> None:
    """The server has an answer only for the reads."""
    _mock_data_models(requests_mock)
    _mock_project(requests_mock, *iris)
    requests_mock.get(READ_PERMISSIONS_URL, status_code=status, json={"default_object_access_permissions": []})
    requests_mock.get(LISTS_URL, json={"lists": [{"id": "iri", "name": "genres"}]})
    genre = vre_data_model.controlled_vocabulary_property(
        BIBLIO.prop("genre"), label=LABEL, controlled_vocabulary=vre_data_model.controlled_vocabulary_ref(name="genres")
    )
    novel = vre_data_model.plain_class(
        NOVEL,
        label=LABEL,
        cardinalities=[vre_data_model.one_cardinality(genre.name)],
        visibility=Visibility.PRIVATE,
    )
    result = validate_data_model(SESSION, SHORTCODE, data_models=[BIBLIO_MODEL], properties=[genre], classes=[novel])
    assert isinstance(result, Success)
    preview = result.value
    assert {NOVEL, genre.name} <= set(preview.missing)
    assert (BIBLIO_CONTEXT in preview.existing) == bool(iris)
    assert [type(x) for x in preview.problems] == ([] if status == 200 else [MissingRight])
    assert _requests(requests_mock) == [("GET", x) for x in (PROJECT_URL, *iris, LISTS_URL, READ_PERMISSIONS_URL)]
