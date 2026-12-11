from dataclasses import dataclass
from unittest.mock import Mock

import pytest

from dsp_vre._create import pipeline
from dsp_vre._create import writes
from dsp_vre._create.models.create_problems import CollectedProblems
from dsp_vre._create.models.create_problems import UploadProblem
from dsp_vre._create.models.parsed_ontology import ParsedClass
from dsp_vre._create.models.parsed_ontology import ParsedProperty
from dsp_vre._create.models.server_project_info import CreatedIriCollection
from dsp_vre._create.models.server_project_info import GroupNameToIriLookup
from dsp_vre._create.models.server_project_info import ListNameToIriLookup
from dsp_vre._create.models.server_project_info import ProjectCreated
from dsp_vre._create.models.server_project_info import ProjectIriLookup
from dsp_vre._create.models.server_project_info import ProjectOnServer
from dsp_vre.clients.exceptions import BadCredentialsError
from dsp_vre.clients.exceptions import DspApiRequestError
from dsp_vre.data_model import cardinalities
from dsp_vre.data_model import classes
from dsp_vre.data_model import data_models
from dsp_vre.data_model import properties
from dsp_vre.models.complete_input import ExistingItems
from dsp_vre.models.contexts import DataModelContext
from dsp_vre.models.contexts import MembershipContext
from dsp_vre.models.contexts import PermissionSettingsContext
from dsp_vre.models.contexts import ProjectContext
from dsp_vre.models.contexts import ServerContext
from dsp_vre.models.contexts import UserContext
from dsp_vre.models.problem_types import AlreadyExists
from dsp_vre.models.problem_types import RejectedByServer
from dsp_vre.models.problem_types import ServerUnreachable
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
from dsp_vre.models.texts import Description
from dsp_vre.models.texts import Label
from dsp_vre.names import names
from dsp_vre.permissions import memberships
from dsp_vre.permissions import users
from dsp_vre.permissions.models.users import ProjectRole
from dsp_vre.permissions.models.users import UserAccount
from dsp_vre.project import projects
from dsp_vre.set_up import add_to_project
from dsp_vre.set_up import set_up_project

SERVER = "http://0.0.0.0:3333"
PROJECT_IRI = "http://rdfh.ch/projects/0854"
BIBLIO_IRI = "http://0.0.0.0:3333/ontology/0854/biblio/v2"
PERSONS_IRI = "http://0.0.0.0:3333/ontology/0854/persons/v2"
SESSION = Session(server=SERVER, authentication=Mock())
PROJECT = projects.project(
    shortcode="0854", shortname="daschland", longname="Daschland", description=Description(en="A project")
)
BIBLIO = names("biblio")
LABEL = Label(en="Label")

BIBLIO_MODEL = data_models.data_model(BIBLIO, label="Bibliography")
BOOK = classes.plain(BIBLIO.cls("Book"), label=LABEL, cardinalities=[cardinalities.one(BIBLIO.prop("title"))])
TITLE = properties.text_one_line(BIBLIO.prop("title"), label=LABEL)
PERSON = classes.plain(names("persons").cls("Person"), label=LABEL)
NOVEL = classes.plain(BIBLIO.cls("Novel"), label=LABEL, cardinalities=[cardinalities.one(BIBLIO.prop("title"))])
SUBTITLE = properties.text_one_line(BIBLIO.prop("subtitle"), label=LABEL)


@dataclass(frozen=True)
class Server:
    """The mocks of the server code."""

    read_project: Mock
    create_project: Mock
    create_new_ontologies: Mock
    create_all_classes: Mock
    create_all_properties: Mock
    add_all_cardinalities: Mock
    create_default_permissions: Mock
    create_overrules: Mock
    user_client: Mock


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
        read_project=Mock(return_value=ProjectOnServer(project_iri=None, existing=ExistingItems())),
        create_project=Mock(return_value=ProjectCreated(iri=PROJECT_IRI)),
        create_new_ontologies=Mock(
            return_value=(ProjectIriLookup(PROJECT_IRI, {"biblio": BIBLIO_IRI, "persons": PERSONS_IRI}), None)
        ),
        create_all_classes=Mock(side_effect=_created_classes),
        create_all_properties=Mock(side_effect=_created_properties),
        add_all_cardinalities=Mock(return_value=None),
        create_default_permissions=Mock(return_value=True),
        create_overrules=Mock(return_value=True),
        user_client=Mock(get_all_users=Mock(return_value=[])),
    )
    monkeypatch.setattr(pipeline, "read_project_on_server", mocks.read_project)
    for name in [
        "create_project",
        "create_new_ontologies",
        "create_all_classes",
        "create_all_properties",
        "add_all_cardinalities",
        "create_default_permissions",
        "create_overrules",
    ]:
        monkeypatch.setattr(writes, name, getattr(mocks, name))
    monkeypatch.setattr(writes, "UserClientLive", Mock(return_value=mocks.user_client))
    monkeypatch.setattr(writes, "create_lists", Mock(return_value=(ListNameToIriLookup({}), None)))
    monkeypatch.setattr(writes, "get_existing_group_to_iri_lookup", Mock(return_value=GroupNameToIriLookup({}, "")))
    monkeypatch.setattr(writes, "create_groups", Mock(side_effect=lambda _g, _c, _p, lookup, _d: (lookup, None)))
    for client in ["GroupClientLive", "OntologyCreateClientLive", "PermissionsClientLive"]:
        monkeypatch.setattr(writes, client, Mock())
    return mocks


def test_invalid_input_writes_nothing(server: Server) -> None:
    result = set_up_project(SESSION, project=PROJECT, classes=[classes.plain(BIBLIO.cls("X"), label=Label())])
    assert isinstance(result, Failure)
    server.create_project.assert_not_called()


def test_a_project_that_exists_is_a_failure(server: Server) -> None:
    server.read_project.return_value = ProjectOnServer(project_iri=PROJECT_IRI, existing=ExistingItems())
    result = set_up_project(SESSION, project=PROJECT)
    assert result == Failure(
        problems=(ProblemDetails(detail=AlreadyExists(), context=ProjectContext(shortcode="0854")),)
    )
    server.create_project.assert_not_called()


def test_dry_run_writes_nothing(server: Server) -> None:
    events: list[ProgressEvent] = []
    result = set_up_project(SESSION, project=PROJECT, dry_run=True, on_progress=events.append)
    assert result == Success()
    assert events[0] == StepStarted(step=ProgressStep.VALIDATION, total=1)
    server.create_project.assert_not_called()


def test_set_up_project_reports_the_created_items_in_the_order_of_the_writes(server: Server) -> None:
    result = set_up_project(SESSION, project=PROJECT, data_models=[BIBLIO_MODEL], classes=[BOOK], properties=[TITLE])
    assert result == Success(
        created=(
            CreatedItem(context=ProjectContext(shortcode="0854"), iri=PROJECT_IRI),
            CreatedItem(context=DataModelContext(data_model="biblio"), iri=BIBLIO_IRI),
            CreatedItem(context=BIBLIO.cls("Book"), iri=f"{BIBLIO_IRI}#Book"),
            CreatedItem(context=BIBLIO.prop("title"), iri=f"{BIBLIO_IRI}#title"),
            CreatedItem(context=PermissionSettingsContext(shortcode="0854"), iri=PROJECT_IRI),
        )
    )
    server.create_default_permissions.assert_called_once()
    server.create_overrules.assert_not_called()


@pytest.mark.usefixtures("server")
def test_set_up_project_sends_one_item_for_each_class_with_cardinalities() -> None:
    events: list[ProgressEvent] = []
    set_up_project(
        SESSION,
        project=PROJECT,
        data_models=[BIBLIO_MODEL],
        classes=[BOOK],
        properties=[TITLE],
        on_progress=events.append,
    )
    steps = [x.step for x in events if isinstance(x, StepStarted)]
    assert steps == [
        ProgressStep.VALIDATION,
        ProgressStep.PROJECT,
        ProgressStep.DATA_MODELS,
        ProgressStep.CLASSES,
        ProgressStep.PROPERTIES,
        ProgressStep.CARDINALITIES,
        ProgressStep.PERMISSIONS,
    ]
    assert StepStarted(step=ProgressStep.CARDINALITIES, total=1) in events


def test_add_to_project_adds_new_items_to_a_data_model_that_exists(server: Server) -> None:
    existing = ExistingItems(
        data_models=frozenset({"biblio"}),
        plain_classes=frozenset({BIBLIO.cls("Book")}),
        properties=frozenset({BIBLIO.prop("title")}),
    )
    server.read_project.return_value = ProjectOnServer(project_iri=PROJECT_IRI, existing=existing)
    server.create_new_ontologies.return_value = (ProjectIriLookup(PROJECT_IRI, {"biblio": BIBLIO_IRI}), None)
    events: list[ProgressEvent] = []
    result = add_to_project(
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
    assert [x.name for x in server.create_all_properties.call_args.args[0]] == [f"{BIBLIO_IRI}#subtitle"]
    ontologies = server.add_all_cardinalities.call_args.args[0]
    assert [(o.name, [c.class_iri for c in o.cardinalities]) for o in ontologies] == [
        ("biblio", [f"{BIBLIO_IRI}#Novel"])
    ]
    server.create_project.assert_not_called()
    server.create_default_permissions.assert_not_called()
    # the class that exists is done at once, the mock of add_all_cardinalities sends no ItemDone
    assert ItemDone(step=ProgressStep.CARDINALITIES, done=1, total=2) in events


def test_add_to_project_adds_a_class_to_a_data_model_that_is_not_in_the_input(server: Server) -> None:
    existing = ExistingItems(data_models=frozenset({"biblio"}), properties=frozenset({BIBLIO.prop("title")}))
    server.read_project.return_value = ProjectOnServer(project_iri=PROJECT_IRI, existing=existing)
    server.create_new_ontologies.return_value = (ProjectIriLookup(PROJECT_IRI, {"biblio": BIBLIO_IRI}), None)
    result = add_to_project(SESSION, shortcode="0854", classes=[NOVEL])
    assert result == Success(created=(CreatedItem(context=BIBLIO.cls("Novel"), iri=f"{BIBLIO_IRI}#Novel"),))
    server.add_all_cardinalities.assert_called_once()


def test_a_rejected_data_model_gives_partial_success(server: Server) -> None:
    problems = CollectedProblems("header", [UploadProblem("biblio", "The ontology cannot be created. bad request")])
    server.create_new_ontologies.return_value = (ProjectIriLookup(PROJECT_IRI), problems)
    result = set_up_project(SESSION, project=PROJECT, data_models=[BIBLIO_MODEL], classes=[BOOK], properties=[TITLE])
    assert isinstance(result, PartialSuccess)
    assert result.failed == (
        ProblemDetails(
            detail=RejectedByServer(reason="The ontology cannot be created. bad request"),
            context=DataModelContext(data_model="biblio"),
        ),
    )
    server.create_all_classes.assert_not_called()


def test_each_rejected_data_model_gets_its_own_problem(server: Server) -> None:
    persons_model = data_models.data_model(names("persons"), label="Persons")
    problems = CollectedProblems(
        "header", [UploadProblem("persons", "persons rejected"), UploadProblem("biblio", "biblio rejected")]
    )
    server.create_new_ontologies.return_value = (ProjectIriLookup(PROJECT_IRI), problems)
    result = set_up_project(SESSION, project=PROJECT, data_models=[BIBLIO_MODEL, persons_model])
    assert isinstance(result, PartialSuccess)
    assert set(result.failed) == {
        ProblemDetails(
            detail=RejectedByServer(reason="biblio rejected"), context=DataModelContext(data_model="biblio")
        ),
        ProblemDetails(
            detail=RejectedByServer(reason="persons rejected"), context=DataModelContext(data_model="persons")
        ),
    }


def test_add_to_project_skips_the_membership_of_a_member(server: Server) -> None:
    existing = ExistingItems(users=frozenset({UserAccount(username="jdoe", email="jdoe@example.com")}))
    server.read_project.return_value = ProjectOnServer(
        project_iri=PROJECT_IRI, existing=existing, member_usernames=frozenset({"jdoe"})
    )
    events: list[ProgressEvent] = []
    result = add_to_project(
        SESSION,
        shortcode="0854",
        memberships=[
            memberships.membership(
                user=users.user_account(username="jdoe", email="jdoe@example.com"), role=ProjectRole.WRITE
            )
        ],
        on_progress=events.append,
    )
    assert result == Success(skipped=(SkippedItem(context=MembershipContext(shortcode="0854", username="jdoe")),))
    server.user_client.add_user_as_project_member.assert_not_called()
    assert ItemDone(step=ProgressStep.MEMBERSHIPS, done=1, total=1) in events


def test_a_membership_finds_the_user_that_the_run_created(server: Server) -> None:
    jdoe_iri = "http://rdfh.ch/users/jdoe"
    server.user_client.get_all_users.side_effect = [
        [],
        [{"id": jdoe_iri, "username": "jdoe", "email": "jdoe@example.com"}],
    ]
    server.user_client.post_new_user.return_value = jdoe_iri
    server.user_client.add_user_as_project_member.return_value = True
    jdoe = users.user(username="jdoe", email="jdoe@example.com", given_name="J", family_name="Doe", password="pw")
    events: list[ProgressEvent] = []
    result = set_up_project(
        SESSION,
        project=PROJECT,
        users=[jdoe],
        memberships=[
            memberships.membership(
                user=users.user_account(username="jdoe", email="jdoe@example.com"), role=ProjectRole.WRITE
            )
        ],
        on_progress=events.append,
    )
    assert isinstance(result, Success), result
    assert CreatedItem(context=MembershipContext(shortcode="0854", username="jdoe"), iri=jdoe_iri) in result.created
    server.user_client.add_user_as_project_member.assert_called_once_with(jdoe_iri, PROJECT_IRI)
    steps = [x.step for x in events if isinstance(x, StepStarted)]
    assert steps == [
        ProgressStep.VALIDATION,
        ProgressStep.PROJECT,
        ProgressStep.USERS,
        ProgressStep.MEMBERSHIPS,
        ProgressStep.PERMISSIONS,
    ]


def test_the_custom_properties_of_part_of_are_written_with_the_properties(server: Server) -> None:
    position = properties.seqnum(BIBLIO.prop("position"), label=LABEL)
    page = classes.image(
        BIBLIO.cls("Page"),
        label=LABEL,
        part_of=classes.part_of(target=BIBLIO.cls("Book"), seqnum=position),
    )
    events: list[ProgressEvent] = []
    result = set_up_project(
        SESSION,
        project=PROJECT,
        data_models=[BIBLIO_MODEL],
        classes=[BOOK, page],
        properties=[TITLE],
        on_progress=events.append,
    )
    assert isinstance(result, Success), result
    assert StepStarted(step=ProgressStep.PROPERTIES, total=2) in events
    assert BIBLIO.prop("position") in [x.context for x in result.created]
    parsed = server.create_all_properties.call_args.args[0]
    assert [x.name for x in parsed] == [f"{BIBLIO_IRI}#title", f"{BIBLIO_IRI}#position"]


SERVER_CONTEXT = ServerContext(server=SERVER)
JDOE = users.user(username="jdoe", email="jdoe@example.com", given_name="J", family_name="Doe", password="pw")


def test_an_error_before_the_writes_is_a_failure(server: Server) -> None:
    server.read_project.side_effect = BadCredentialsError("You do not have sufficient credentials.")
    result = set_up_project(SESSION, project=PROJECT)
    assert result == Failure(
        problems=(
            ProblemDetails(
                detail=RejectedByServer(reason="You do not have sufficient credentials."), context=SERVER_CONTEXT
            ),
        )
    )
    server.create_project.assert_not_called()


def test_an_error_of_the_project_step_is_a_failure(server: Server) -> None:
    server.create_project.side_effect = DspApiRequestError("lost")
    result = set_up_project(SESSION, project=PROJECT)
    assert result == Failure(problems=(ProblemDetails(detail=ServerUnreachable(), context=SERVER_CONTEXT),))


def test_an_error_during_the_writes_stops_the_run_with_partial_success(server: Server) -> None:
    server.user_client.post_new_user.side_effect = DspApiRequestError("lost")
    result = set_up_project(SESSION, project=PROJECT, users=[JDOE], data_models=[BIBLIO_MODEL])
    assert result == PartialSuccess(
        created=(CreatedItem(context=ProjectContext(shortcode="0854"), iri=PROJECT_IRI),),
        failed=(ProblemDetails(detail=ServerUnreachable(), context=SERVER_CONTEXT),),
    )
    server.create_new_ontologies.assert_not_called()
    assert UserContext(username="jdoe") not in [x.context for x in result.created]
