"""
The e2e test of the set-up of a project with the operations of `dsp-vre`.
It is in dsp-tools, because the testcontainers set-up is here. The e2e set-up of `dsp-vre` is an open decision.
"""

from dataclasses import dataclass
from urllib.parse import quote_plus

import pytest
import requests

from dsp_tools.cli.args import ServerCredentials
from dsp_vre._create.existing import read_controlled_vocabularies
from dsp_vre._create.existing import read_data_models
from dsp_vre._create.existing import read_groups
from dsp_vre._create.existing import read_project_iri
from dsp_vre.clients.permissions_client_live import PermissionsClientLive
from dsp_vre.controlled_vocabularies import controlled_vocabularies
from dsp_vre.controlled_vocabularies.operations import add_controlled_vocabulary
from dsp_vre.data_model import cardinalities
from dsp_vre.data_model import classes
from dsp_vre.data_model import compound_objects
from dsp_vre.data_model import data_models
from dsp_vre.data_model import properties
from dsp_vre.data_model.models.classes import ResourceClass
from dsp_vre.data_model.models.properties import Property
from dsp_vre.data_model.operations import add_data_model
from dsp_vre.models.contexts import ControlledVocabularyContext
from dsp_vre.models.contexts import DataModelContext
from dsp_vre.models.contexts import GroupContext
from dsp_vre.models.contexts import LegalSetting
from dsp_vre.models.contexts import LegalSettingsContext
from dsp_vre.models.contexts import MembershipContext
from dsp_vre.models.contexts import PermissionSettingsContext
from dsp_vre.models.contexts import ProjectContext
from dsp_vre.models.contexts import UserContext
from dsp_vre.models.problem_types import AlreadyExists
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.refs import ControlledVocabularyRef
from dsp_vre.models.results import Failure
from dsp_vre.models.results import Result
from dsp_vre.models.results import SkippedItem
from dsp_vre.models.results import Success
from dsp_vre.models.session import Connected
from dsp_vre.models.session import Session
from dsp_vre.models.texts import Comment
from dsp_vre.models.texts import Description
from dsp_vre.models.texts import Label
from dsp_vre.names import names
from dsp_vre.permissions import groups
from dsp_vre.permissions import memberships
from dsp_vre.permissions import project_permissions
from dsp_vre.permissions import restricted_view
from dsp_vre.permissions import users
from dsp_vre.permissions.models.rights import Operation
from dsp_vre.permissions.models.users import ProjectRole
from dsp_vre.permissions.models.users import User
from dsp_vre.permissions.models.visibility import FileVisibility
from dsp_vre.permissions.models.visibility import Visibility
from dsp_vre.permissions.operations import add_group
from dsp_vre.permissions.operations import add_membership
from dsp_vre.permissions.operations import add_user
from dsp_vre.permissions.operations import allowed_operations
from dsp_vre.permissions.operations import set_permission_settings
from dsp_vre.project import legal
from dsp_vre.project import projects
from dsp_vre.project.models.legal_settings import License
from dsp_vre.project.operations import create_project
from dsp_vre.project.operations import set_legal_settings
from dsp_vre.session import connect

SHORTCODE = "4126"
BIBLIO = names("biblio")
PERSONS = names("persons")

PROJECT = projects.project(
    shortcode=SHORTCODE,
    shortname="vre-e2e",
    longname="The e2e project of dsp-vre",
    description=Description(en="The server requires a description."),
)
LEGAL_SETTINGS = legal.settings(
    enabled_media_licenses=[License.CC_BY_4_0, License.BORIS],
    data_license=License.CC_BY_4_0,
    data_copyright_holder="DaSCH",
)
PERMISSION_SETTINGS = project_permissions.settings(restricted_view=restricted_view.percent(percent=50))
COLOURS = controlled_vocabularies.controlled_vocabulary(
    name="colours",
    label=Label(en="Colours"),
    comment=Comment(en="The colours"),
    nodes=[
        controlled_vocabularies.node(name="red", label=Label(en="Red")),
        controlled_vocabularies.node(name="blue", label=Label(en="Blue")),
    ],
)
EDITORS = groups.group(name="editors", description=Description(en="The server requires a description."))
USER = users.user(
    username="vre-e2e-user", email="vre-e2e-user@example.com", given_name="Vre", family_name="User", password="test1234"
)
USER_ACCOUNT = users.user_account(username="vre-e2e-user", email="vre-e2e-user@example.com")
MEMBERSHIP = memberships.membership(user=USER_ACCOUNT, role=ProjectRole.WRITE)
DATA_MODELS_INPUT = [
    data_models.data_model(BIBLIO, label="Bibliography"),
    data_models.data_model(PERSONS, label="Persons"),
]
PROPERTIES_INPUT: list[Property] = [
    properties.text_one_line(BIBLIO.prop("title"), label=Label(en="Title")),
    properties.controlled_vocabulary(
        BIBLIO.prop("hasColour"),
        label=Label(en="Colour"),
        controlled_vocabulary=ControlledVocabularyRef(name="colours"),
    ),
    properties.link(BIBLIO.prop("hasAuthor"), label=Label(en="Author"), target_restriction=PERSONS.cls("Person")),
    properties.text_one_line(PERSONS.prop("name"), label=Label(en="Name"), visibility=Visibility.PRIVATE),
]
CLASSES_INPUT: list[ResourceClass] = [
    classes.plain(
        PERSONS.cls("Person"),
        label=Label(en="Person"),
        cardinalities=[cardinalities.one(PERSONS.prop("name"))],
    ),
    classes.plain(
        BIBLIO.cls("Book"),
        label=Label(en="Book"),
        cardinalities=[
            cardinalities.one(BIBLIO.prop("title")),
            cardinalities.zero_or_one(BIBLIO.prop("hasColour")),
            cardinalities.zero_or_more(BIBLIO.prop("hasAuthor")),
        ],
    ),
    classes.image(
        BIBLIO.cls("Page"),
        label=Label(en="Page"),
        cardinalities=[cardinalities.zero_or_one(BIBLIO.prop("title"))],
        file_visibility=FileVisibility.LIMITED_VIEW,
        part_of=compound_objects.part_of(target=BIBLIO.cls("Book")),
    ),
    classes.image(BIBLIO.cls("Letter"), label=Label(en="Letter"), visibility=Visibility.PRIVATE),
    classes.image(
        BIBLIO.cls("Plate"),
        label=Label(en="Plate"),
        part_of=compound_objects.part_of(
            target=BIBLIO.cls("Book"),
            is_part_of=compound_objects.is_part_of(BIBLIO.prop("isPlateOf"), label=Label(en="Plate of")),
            seqnum=compound_objects.seqnum(
                BIBLIO.prop("plateNumber"),
                label=Label(en="Plate number"),
                comment=Comment(en="The position of the plate in the book"),
            ),
        ),
    ),
]
NOVEL = classes.plain(
    BIBLIO.cls("Novel"),
    label=Label(en="Novel"),
    project_super_classes=[BIBLIO.cls("Book")],
    cardinalities=[cardinalities.one(BIBLIO.prop("title"))],
)
MEMBERSHIP_CONTEXT = MembershipContext(shortcode=SHORTCODE, username="vre-e2e-user")
DATA_MODELS = [DataModelContext(data_model="biblio"), DataModelContext(data_model="persons")]
CLASSES = [PERSONS.cls("Person"), BIBLIO.cls("Book"), BIBLIO.cls("Page"), BIBLIO.cls("Letter"), BIBLIO.cls("Plate")]
PROPERTIES = [
    BIBLIO.prop("title"),
    BIBLIO.prop("hasColour"),
    BIBLIO.prop("hasAuthor"),
    PERSONS.prop("name"),
    BIBLIO.prop("isPlateOf"),
    BIBLIO.prop("plateNumber"),
]


@dataclass(frozen=True)
class SetUp:
    """The result of each operation of the set-up, in their order."""

    project: Result
    legal_settings: Result
    permission_settings: Result
    controlled_vocabulary: Result
    group: Result
    user: Result
    membership: Result
    data_model: Result


@pytest.fixture(scope="module")
def session(creds: ServerCredentials) -> Session:
    connected = connect(server=creds.server, email=creds.user, password=creds.password)
    assert isinstance(connected, Connected)
    return connected.session


@pytest.fixture(scope="module")
def set_up(session: Session) -> SetUp:
    return SetUp(
        project=create_project(session, project=PROJECT),
        legal_settings=set_legal_settings(session, shortcode=SHORTCODE, settings=LEGAL_SETTINGS),
        permission_settings=set_permission_settings(session, shortcode=SHORTCODE, settings=PERMISSION_SETTINGS),
        controlled_vocabulary=add_controlled_vocabulary(session, shortcode=SHORTCODE, controlled_vocabularies=COLOURS),
        group=add_group(session, shortcode=SHORTCODE, groups=EDITORS),
        user=add_user(session, users=USER),
        membership=add_membership(session, shortcode=SHORTCODE, memberships=MEMBERSHIP),
        data_model=add_data_model(
            session,
            shortcode=SHORTCODE,
            data_models=DATA_MODELS_INPUT,
            classes=CLASSES_INPUT,
            properties=PROPERTIES_INPUT,
        ),
    )


def _created(result: Result) -> list[object]:
    assert isinstance(result, Success), result
    return [item.context for item in result.created]


def test_each_operation_creates_its_items(set_up: SetUp) -> None:
    assert _created(set_up.project) == [ProjectContext(shortcode=SHORTCODE)]
    assert isinstance(set_up.legal_settings, Success), set_up.legal_settings
    assert set_up.legal_settings.created == ()
    assert _created(set_up.permission_settings) == [PermissionSettingsContext(shortcode=SHORTCODE)]
    assert _created(set_up.controlled_vocabulary) == [ControlledVocabularyContext(controlled_vocabulary="colours")]
    assert _created(set_up.group) == [GroupContext(group="editors")]
    assert _created(set_up.user) == [UserContext(username="vre-e2e-user")]
    assert _created(set_up.membership) == [MEMBERSHIP_CONTEXT]
    assert _created(set_up.data_model) == [*DATA_MODELS, *CLASSES, *PROPERTIES]


def test_the_items_are_on_the_server(set_up: SetUp, session: Session) -> None:  # noqa: ARG001  # the fixture writes the items
    iri = read_project_iri(session, SHORTCODE)
    assert isinstance(iri, str)
    existing = read_data_models(session, SHORTCODE)
    assert existing.data_models == {"biblio", "persons"}
    assert existing.plain_classes == {PERSONS.cls("Person"), BIBLIO.cls("Book")}
    assert existing.classes_with_file == {BIBLIO.cls("Page"), BIBLIO.cls("Letter"), BIBLIO.cls("Plate")}
    assert existing.properties >= set(PROPERTIES)
    vocabularies = read_controlled_vocabularies(session, SHORTCODE)
    assert vocabularies.controlled_vocabularies == {"colours"}
    assert vocabularies.node_names >= {"red", "blue"}
    assert read_groups(session, iri).groups == {"editors"}


def test_the_legal_settings_are_on_the_server(set_up: SetUp, session: Session) -> None:  # noqa: ARG001  # the fixture writes the items
    project = requests.get(f"{session.server}/admin/projects/shortcode/{SHORTCODE}", timeout=10).json()["project"]
    assert (project["dataLicense"], project["dataCopyrightHolder"]) == ("http://rdfh.ch/licenses/cc-by-4.0", "DaSCH")


def _doaps(session: Session) -> list[dict[str, str]]:
    iri = read_project_iri(session, SHORTCODE)
    assert isinstance(iri, str)
    client = PermissionsClientLive(server=session.server, auth=session.authentication, project_iri=iri)
    doaps = client.get_project_doaps()
    assert isinstance(doaps, list)
    return doaps


def test_a_private_class_with_a_file_hides_the_file(set_up: SetUp, session: Session) -> None:  # noqa: ARG001  # the fixture writes the items
    # the server gives the internal IRIs
    letter = [x for x in _doaps(session) if x.get("forResourceClass", "").endswith("/biblio#Letter")]
    file_value = "http://www.knora.org/ontology/knora-base#hasStillImageFileValue"
    assert {x.get("forProperty") for x in letter} == {None, file_value}


def _cardinalities(session: Session, cls: str) -> dict[str, int]:
    """The cardinalities of a class of biblio on the server: the property, then the number."""
    onto = quote_plus(f"{session.server}/ontology/{SHORTCODE}/biblio/v2")
    graph = requests.get(f"{session.server}/v2/ontologies/allentities/{onto}", timeout=10).json()["@graph"]
    supers = next(x for x in graph if x["@id"] == f"biblio:{cls}")["rdfs:subClassOf"]
    return {x["owl:onProperty"]["@id"]: x["owl:cardinality"] for x in supers if "owl:cardinality" in x}


def test_part_of_adds_the_cardinalities_of_its_properties(set_up: SetUp, session: Session) -> None:  # noqa: ARG001  # the fixture writes the items
    page = _cardinalities(session, "Page")
    assert (page["knora-api:isPartOf"], page["knora-api:seqnum"]) == (1, 1)
    plate = _cardinalities(session, "Plate")
    assert (plate["biblio:isPlateOf"], plate["biblio:plateNumber"]) == (1, 1)


@pytest.mark.usefixtures("set_up")
def test_the_project_cannot_be_created_again(session: Session) -> None:
    assert create_project(session, project=PROJECT) == Failure(
        problems=(ProblemDetails(detail=AlreadyExists(), context=ProjectContext(shortcode=SHORTCODE)),)
    )


def _legal(setting: LegalSetting, media_license: License | None = None) -> SkippedItem:
    return SkippedItem(context=LegalSettingsContext(shortcode=SHORTCODE, setting=setting, media_license=media_license))


@pytest.mark.usefixtures("set_up")
def test_the_legal_settings_on_the_server_are_skipped(session: Session) -> None:
    result = set_legal_settings(session, shortcode=SHORTCODE, settings=LEGAL_SETTINGS)
    assert result == Success(
        skipped=(
            _legal(LegalSetting.ENABLED_MEDIA_LICENSE, License.CC_BY_4_0),
            _legal(LegalSetting.ENABLED_MEDIA_LICENSE, License.BORIS),
            _legal(LegalSetting.DATA_LICENSE),
            _legal(LegalSetting.DATA_COPYRIGHT_HOLDER),
        )
    )


@pytest.mark.usefixtures("set_up")
def test_the_items_on_the_server_are_skipped(session: Session) -> None:
    vocabulary = add_controlled_vocabulary(session, shortcode=SHORTCODE, controlled_vocabularies=COLOURS)
    colours = ControlledVocabularyContext(controlled_vocabulary="colours")
    assert vocabulary == Success(skipped=(SkippedItem(context=colours),))
    group = add_group(session, shortcode=SHORTCODE, groups=EDITORS)
    assert group == Success(skipped=(SkippedItem(context=GroupContext(group="editors")),))
    user = add_user(session, users=USER)
    assert user == Success(skipped=(SkippedItem(context=UserContext(username="vre-e2e-user")),))
    membership = add_membership(session, shortcode=SHORTCODE, memberships=MEMBERSHIP)
    assert membership == Success(skipped=(SkippedItem(context=MEMBERSHIP_CONTEXT),))


@pytest.mark.usefixtures("set_up")
def test_add_data_model_adds_a_class_and_skips_the_items_that_exist(session: Session) -> None:
    result = add_data_model(
        session,
        shortcode=SHORTCODE,
        data_models=DATA_MODELS_INPUT,
        classes=[*CLASSES_INPUT, NOVEL],
        properties=PROPERTIES_INPUT,
    )
    assert isinstance(result, Success), result
    assert [item.context for item in result.created] == [BIBLIO.cls("Novel")]
    assert [item.context for item in result.skipped] == [*DATA_MODELS, *CLASSES, *PROPERTIES]
    assert BIBLIO.cls("Novel") in read_data_models(session, SHORTCODE).plain_classes


@pytest.mark.usefixtures("set_up")
def test_add_data_model_dry_run_writes_nothing(session: Session) -> None:
    thesis = classes.plain(BIBLIO.cls("Thesis"), label=Label(en="Thesis"))
    result = add_data_model(session, shortcode=SHORTCODE, classes=[thesis], dry_run=True)
    assert result == Success()
    assert BIBLIO.cls("Thesis") not in read_data_models(session, SHORTCODE).plain_classes


def _other_user(username: str) -> User:
    return users.user(
        username=username,
        email="vre-e2e-other@example.com",
        given_name="Other",
        family_name="User",
        password="test1234",
    )


@pytest.mark.usefixtures("set_up")
def test_add_membership_of_a_user_that_is_not_in_the_set_up(session: Session) -> None:
    created = add_user(session, users=_other_user("vre-e2e-other"))
    assert _created(created) == [UserContext(username="vre-e2e-other")]
    # the email is on the server, thus the user exists
    same_email = add_user(session, users=_other_user("vre-e2e-other-2"))
    assert same_email == Success(skipped=(SkippedItem(context=UserContext(username="vre-e2e-other-2")),))
    result = add_membership(
        session,
        shortcode=SHORTCODE,
        memberships=memberships.membership(
            user=users.user_account(username="vre-e2e-other", email="vre-e2e-other@example.com"),
            role=ProjectRole.WRITE,
        ),
    )
    assert _created(result) == [MembershipContext(shortcode=SHORTCODE, username="vre-e2e-other")]


@pytest.mark.usefixtures("set_up")
def test_a_member_gets_the_missing_admin_role_and_group(session: Session) -> None:
    admin = memberships.membership(user=USER_ACCOUNT, role=ProjectRole.ADMIN, groups=["editors"])
    result = add_membership(session, shortcode=SHORTCODE, memberships=admin)
    assert isinstance(result, Success), result
    assert [item.context for item in result.updated] == [MEMBERSHIP_CONTEXT]
    again = add_membership(session, shortcode=SHORTCODE, memberships=admin)
    assert again == Success(skipped=(SkippedItem(context=MEMBERSHIP_CONTEXT),))


@pytest.mark.usefixtures("set_up")
def test_private_permission_settings_keep_the_overrules(session: Session) -> None:
    settings = project_permissions.settings(visibility=Visibility.PRIVATE)
    result = set_permission_settings(session, shortcode=SHORTCODE, settings=settings)
    assert _created(result) == [PermissionSettingsContext(shortcode=SHORTCODE)]
    doaps = _doaps(session)
    group_doaps = [x for x in doaps if x.get("forGroup")]
    assert len(group_doaps) == 1
    assert any(x.get("forResourceClass", "").endswith("/biblio#Letter") for x in doaps)


@pytest.mark.usefixtures("set_up")
def test_the_system_admin_can_do_all_operations(session: Session) -> None:
    assert allowed_operations(session, shortcode=SHORTCODE) == frozenset(Operation)
