from dataclasses import dataclass
from unittest.mock import Mock

import pytest

from dsp_vre._create import operation
from dsp_vre._create import writes
from dsp_vre._create.models.create_problems import CollectedProblems
from dsp_vre._create.models.create_problems import UploadProblem
from dsp_vre._create.models.parsed_ontology import ParsedClass
from dsp_vre._create.models.parsed_ontology import ParsedProperty
from dsp_vre._create.models.server_project_info import CreatedIriCollection
from dsp_vre._create.models.server_project_info import ListNameToIriLookup
from dsp_vre._create.models.server_project_info import ProjectIriLookup
from dsp_vre._create.models.server_project_info import ProjectOnServer
from dsp_vre.clients.exceptions import DspApiRequestError
from dsp_vre.data_model import cardinalities
from dsp_vre.data_model import classes
from dsp_vre.data_model import data_models
from dsp_vre.data_model import properties
from dsp_vre.models.complete_input import ExistingItems
from dsp_vre.models.contexts import DataModelContext
from dsp_vre.models.problem_types import RejectedByServer
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.results import CreatedItem
from dsp_vre.models.results import Failure
from dsp_vre.models.results import ItemDone
from dsp_vre.models.results import PartialSuccess
from dsp_vre.models.results import ProgressEvent
from dsp_vre.models.results import ProgressStep
from dsp_vre.models.results import SkippedItem
from dsp_vre.models.results import StepStarted
from dsp_vre.models.results import Success
from dsp_vre.models.session import Session
from dsp_vre.models.texts import Label
from dsp_vre.names import names
from dsp_vre.permissions.models.visibility import Visibility

PROJECT_IRI = "http://rdfh.ch/projects/0854"
BIBLIO_IRI = "http://0.0.0.0:3333/ontology/0854/biblio/v2"
SESSION = Session(server="http://0.0.0.0:3333", authentication=Mock())
BIBLIO = names("biblio")
LABEL = Label(en="Label")
BIBLIO_MODEL = data_models.data_model(BIBLIO, label="Bibliography")
BOOK = classes.plain(BIBLIO.cls("Book"), label=LABEL, cardinalities=[cardinalities.one(BIBLIO.prop("title"))])
NOVEL = classes.plain(BIBLIO.cls("Novel"), label=LABEL, cardinalities=[cardinalities.one(BIBLIO.prop("title"))])
TITLE = properties.text_one_line(BIBLIO.prop("title"), label=LABEL)
SUBTITLE = properties.text_one_line(BIBLIO.prop("subtitle"), label=LABEL)


@dataclass(frozen=True)
class Server:
    read_project: Mock
    create_new_ontologies: Mock
    create_all_classes: Mock
    create_all_properties: Mock
    add_all_cardinalities: Mock
    create_overrules: Mock


def _created_classes(
    parsed: list[ParsedClass], _lookup: object, created: CreatedIriCollection, *_: object
) -> tuple[CreatedIriCollection, None]:
    created.created_classes.update(x.name for x in parsed)
    return created, None


def _created_properties(
    parsed: list[ParsedProperty], _lookup: object, created: CreatedIriCollection, *_: object
) -> tuple[CreatedIriCollection, None]:
    created.created_properties.update(x.name for x in parsed)
    return created, None


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch) -> Server:
    mocks = Server(
        read_project=Mock(return_value=ProjectOnServer(project_iri=PROJECT_IRI, existing=ExistingItems())),
        create_new_ontologies=Mock(return_value=(ProjectIriLookup(PROJECT_IRI, {"biblio": BIBLIO_IRI}), None)),
        create_all_classes=Mock(side_effect=_created_classes),
        create_all_properties=Mock(side_effect=_created_properties),
        add_all_cardinalities=Mock(return_value=None),
        create_overrules=Mock(return_value=True),
    )
    monkeypatch.setattr(operation, "read_project_on_server", mocks.read_project)
    for name in ["create_new_ontologies", "create_all_classes", "create_all_properties", "add_all_cardinalities"]:
        monkeypatch.setattr(writes, name, getattr(mocks, name))
    monkeypatch.setattr(writes, "create_overrules", mocks.create_overrules)
    monkeypatch.setattr(writes, "get_existing_lists_on_server", Mock(return_value=ListNameToIriLookup({})))
    for client in ["OntologyCreateClientLive", "PermissionsClientLive"]:
        monkeypatch.setattr(writes, client, Mock())
    return mocks


def test_add_data_model_creates_the_items_in_their_order(server: Server) -> None:
    result = data_models.add_data_model(
        SESSION, shortcode="0854", data_models=BIBLIO_MODEL, classes=[BOOK], properties=[TITLE]
    )
    assert result == Success(
        created=(
            CreatedItem(context=DataModelContext(data_model="biblio"), iri=BIBLIO_IRI),
            CreatedItem(context=BIBLIO.cls("Book"), iri=f"{BIBLIO_IRI}#Book"),
            CreatedItem(context=BIBLIO.prop("title"), iri=f"{BIBLIO_IRI}#title"),
        )
    )
    server.create_overrules.assert_not_called()


def test_add_data_model_adds_new_items_to_a_data_model_that_exists(server: Server) -> None:
    existing = ExistingItems(
        data_models=frozenset({"biblio"}),
        plain_classes=frozenset({BIBLIO.cls("Book")}),
        properties=frozenset({BIBLIO.prop("title")}),
    )
    server.read_project.return_value = ProjectOnServer(project_iri=PROJECT_IRI, existing=existing)
    events: list[ProgressEvent] = []
    result = data_models.add_data_model(
        SESSION,
        shortcode="0854",
        data_models=[BIBLIO_MODEL],
        classes=[BOOK, NOVEL],
        properties=[TITLE, SUBTITLE],
        on_progress=events.append,
    )
    assert result == Success(
        created=(
            CreatedItem(context=BIBLIO.cls("Novel"), iri=f"{BIBLIO_IRI}#Novel"),
            CreatedItem(context=BIBLIO.prop("subtitle"), iri=f"{BIBLIO_IRI}#subtitle"),
        ),
        skipped=(
            SkippedItem(context=DataModelContext(data_model="biblio")),
            SkippedItem(context=BIBLIO.cls("Book")),
            SkippedItem(context=BIBLIO.prop("title")),
        ),
    )
    assert [x.name for x in server.create_all_classes.call_args.args[0]] == [f"{BIBLIO_IRI}#Novel"]
    assert ItemDone(step=ProgressStep.CARDINALITIES, done=1, total=2) in events


def test_a_class_can_go_into_a_data_model_on_the_server(server: Server) -> None:
    existing = ExistingItems(data_models=frozenset({"biblio"}), properties=frozenset({BIBLIO.prop("title")}))
    server.read_project.return_value = ProjectOnServer(project_iri=PROJECT_IRI, existing=existing)
    result = data_models.add_data_model(SESSION, shortcode="0854", classes=[NOVEL])
    assert result == Success(created=(CreatedItem(context=BIBLIO.cls("Novel"), iri=f"{BIBLIO_IRI}#Novel"),))


def test_a_private_class_gets_its_overrules(server: Server) -> None:
    diary = classes.audio(BIBLIO.cls("Diary"), label=LABEL, visibility=Visibility.PRIVATE)
    result = data_models.add_data_model(SESSION, shortcode="0854", data_models=BIBLIO_MODEL, classes=[diary])
    assert isinstance(result, Success)
    permissions = server.create_overrules.call_args.args[1]
    assert permissions.overrule_private == [f"{BIBLIO_IRI}#Diary"]
    assert f"{BIBLIO_IRI}#Diary" in permissions.private_file_values


def test_a_rejected_data_model_gives_partial_success(server: Server) -> None:
    problems = CollectedProblems("header", [UploadProblem("biblio", "bad request")])
    server.create_new_ontologies.return_value = (ProjectIriLookup(PROJECT_IRI), problems)
    result = data_models.add_data_model(
        SESSION, shortcode="0854", data_models=[BIBLIO_MODEL], classes=[BOOK], properties=[TITLE]
    )
    assert isinstance(result, PartialSuccess)
    assert result.failed == (
        ProblemDetails(detail=RejectedByServer(reason="bad request"), context=DataModelContext(data_model="biblio")),
    )
    server.create_all_classes.assert_not_called()


def test_dry_run_validates_and_writes_nothing(server: Server) -> None:
    result = data_models.add_data_model(SESSION, shortcode="0854", data_models=BIBLIO_MODEL, dry_run=True)
    assert result == Success()
    server.create_new_ontologies.assert_not_called()


def test_dry_run_reports_the_problems(server: Server) -> None:
    result = data_models.add_data_model(SESSION, shortcode="0854", classes=[NOVEL], dry_run=True)
    assert isinstance(result, Failure)
    server.create_new_ontologies.assert_not_called()


def test_an_error_during_the_writes_keeps_the_complete_steps(server: Server) -> None:
    server.create_all_classes.side_effect = DspApiRequestError("lost")
    result = data_models.add_data_model(
        SESSION, shortcode="0854", data_models=BIBLIO_MODEL, classes=[BOOK], properties=[TITLE]
    )
    assert isinstance(result, PartialSuccess)
    assert result.created == (CreatedItem(context=DataModelContext(data_model="biblio"), iri=BIBLIO_IRI),)


@pytest.mark.usefixtures("server")
def test_add_data_model_sends_its_steps() -> None:
    events: list[ProgressEvent] = []
    data_models.add_data_model(
        SESSION,
        shortcode="0854",
        data_models=BIBLIO_MODEL,
        classes=[BOOK],
        properties=[TITLE],
        on_progress=events.append,
    )
    assert [x.step for x in events if isinstance(x, StepStarted)] == [
        ProgressStep.DATA_MODELS,
        ProgressStep.CLASSES,
        ProgressStep.PROPERTIES,
        ProgressStep.CARDINALITIES,
    ]
