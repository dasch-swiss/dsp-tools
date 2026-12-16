"""
The e2e test of the set-up of a project with the operations of `dsp-vre`.
It is in dsp-tools, because the testcontainers set-up is here. The e2e set-up of `dsp-vre` is an open decision.
"""

from dataclasses import dataclass
from urllib.parse import quote_plus

import pytest
import requests

from dsp_tools.cli.args import ServerCredentials
from dsp_vre import vre_controlled_vocabularies
from dsp_vre import vre_data_model
from dsp_vre import vre_permissions
from dsp_vre import vre_project
from dsp_vre import vre_results
from dsp_vre import vre_session
from dsp_vre import vre_texts
from dsp_vre._create.existing import read_controlled_vocabularies
from dsp_vre._create.existing import read_data_models
from dsp_vre._create.existing import read_groups
from dsp_vre._create.existing import read_project_iri
from dsp_vre.clients.permissions_client_live import PermissionsClientLive

SHORTCODE = "4126"
BIBLIO = vre_data_model.names("biblio")
PERSONS = vre_data_model.names("persons")

PROJECT = vre_project.project(
    shortcode=SHORTCODE,
    shortname="vre-e2e",
    longname="The e2e project of dsp-vre",
    description=vre_texts.Description(en="The server requires a description."),
)
LEGAL_SETTINGS = vre_project.legal_settings(
    enabled_media_licenses=[vre_project.License.CC_BY_4_0, vre_project.License.BORIS],
    data_license=vre_project.License.CC_BY_4_0,
    data_copyright_holder="DaSCH",
)
PERMISSION_SETTINGS = vre_permissions.permission_settings(
    restricted_view=vre_permissions.restricted_percent(percent=50)
)
COLOURS = vre_controlled_vocabularies.controlled_vocabulary(
    name="colours",
    label=vre_texts.Label(en="Colours"),
    comment=vre_texts.Comment(en="The colours"),
    nodes=[
        vre_controlled_vocabularies.node(name="red", label=vre_texts.Label(en="Red")),
        vre_controlled_vocabularies.node(name="blue", label=vre_texts.Label(en="Blue")),
    ],
)
EDITORS = vre_permissions.group(
    name="editors", description=vre_texts.Description(en="The server requires a description.")
)
USER = vre_permissions.user(
    username="vre-e2e-user", email="vre-e2e-user@example.com", given_name="Vre", family_name="User", password="test1234"
)
USER_ACCOUNT = vre_permissions.user_account(username="vre-e2e-user", email="vre-e2e-user@example.com")
MEMBERSHIP = vre_permissions.membership(user=USER_ACCOUNT, role=vre_permissions.ProjectRole.WRITE)
DATA_MODELS_INPUT = [
    vre_data_model.data_model(BIBLIO, label="Bibliography"),
    vre_data_model.data_model(PERSONS, label="Persons"),
]
PROPERTIES_INPUT: list[vre_data_model.Property] = [
    vre_data_model.text_one_line_property(BIBLIO.prop("title"), label=vre_texts.Label(en="Title")),
    vre_data_model.controlled_vocabulary_property(
        BIBLIO.prop("hasColour"),
        label=vre_texts.Label(en="Colour"),
        controlled_vocabulary=vre_data_model.ControlledVocabularyRef(name="colours"),
    ),
    vre_data_model.link_property(
        BIBLIO.prop("hasAuthor"), label=vre_texts.Label(en="Author"), target_restriction=PERSONS.cls("Person")
    ),
    vre_data_model.text_one_line_property(
        PERSONS.prop("name"), label=vre_texts.Label(en="Name"), visibility=vre_permissions.Visibility.PRIVATE
    ),
]
CLASSES_INPUT: list[vre_data_model.ResourceClass] = [
    vre_data_model.plain_class(
        PERSONS.cls("Person"),
        label=vre_texts.Label(en="Person"),
        cardinalities=[vre_data_model.one_cardinality(PERSONS.prop("name"))],
    ),
    vre_data_model.plain_class(
        BIBLIO.cls("Book"),
        label=vre_texts.Label(en="Book"),
        cardinalities=[
            vre_data_model.one_cardinality(BIBLIO.prop("title")),
            vre_data_model.zero_or_one_cardinality(BIBLIO.prop("hasColour")),
            vre_data_model.zero_or_more_cardinality(BIBLIO.prop("hasAuthor")),
        ],
    ),
    vre_data_model.image_class(
        BIBLIO.cls("Page"),
        label=vre_texts.Label(en="Page"),
        cardinalities=[vre_data_model.zero_or_one_cardinality(BIBLIO.prop("title"))],
        file_visibility=vre_permissions.FileVisibility.LIMITED_VIEW,
        part_of=vre_data_model.part_of(target=BIBLIO.cls("Book")),
    ),
    vre_data_model.image_class(
        BIBLIO.cls("Letter"), label=vre_texts.Label(en="Letter"), visibility=vre_permissions.Visibility.PRIVATE
    ),
    vre_data_model.image_class(
        BIBLIO.cls("Plate"),
        label=vre_texts.Label(en="Plate"),
        part_of=vre_data_model.part_of(
            target=BIBLIO.cls("Book"),
            is_part_of=vre_data_model.is_part_of_property(
                BIBLIO.prop("isPlateOf"), label=vre_texts.Label(en="Plate of")
            ),
            seqnum=vre_data_model.seqnum_property(
                BIBLIO.prop("plateNumber"),
                label=vre_texts.Label(en="Plate number"),
                comment=vre_texts.Comment(en="The position of the plate in the book"),
            ),
        ),
    ),
]
NOVEL = vre_data_model.plain_class(
    BIBLIO.cls("Novel"),
    label=vre_texts.Label(en="Novel"),
    project_super_classes=[BIBLIO.cls("Book")],
    cardinalities=[vre_data_model.one_cardinality(BIBLIO.prop("title"))],
)
MEMBERSHIP_CONTEXT = vre_results.MembershipContext(shortcode=SHORTCODE, username="vre-e2e-user")
DATA_MODELS = [vre_results.DataModelContext(data_model="biblio"), vre_results.DataModelContext(data_model="persons")]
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

    project: vre_results.Result[vre_results.CreateProjectProblem]
    legal_settings: vre_results.Result[vre_results.SetLegalSettingsProblem]
    permission_settings: vre_results.Result[vre_results.SetPermissionSettingsProblem]
    controlled_vocabulary: vre_results.Result[vre_results.AddControlledVocabularyProblem]
    group: vre_results.Result[vre_results.AddGroupProblem]
    user: vre_results.Result[vre_results.AddUserProblem]
    membership: vre_results.Result[vre_results.AddMembershipProblem]
    data_model: vre_results.Result[vre_results.AddDataModelProblem]


@pytest.fixture(scope="module")
def session(creds: ServerCredentials) -> vre_session.Session:
    connected = vre_session.connect(server=creds.server, email=creds.user, password=creds.password)
    assert isinstance(connected, vre_session.Connected)
    return connected.session


@pytest.fixture(scope="module")
def set_up(session: vre_session.Session) -> SetUp:
    return SetUp(
        project=vre_project.create_project(session, project=PROJECT),
        legal_settings=vre_project.set_legal_settings(session, shortcode=SHORTCODE, settings=LEGAL_SETTINGS),
        permission_settings=vre_permissions.set_permission_settings(
            session, shortcode=SHORTCODE, settings=PERMISSION_SETTINGS
        ),
        controlled_vocabulary=vre_controlled_vocabularies.add_controlled_vocabulary(
            session, shortcode=SHORTCODE, controlled_vocabularies=COLOURS
        ),
        group=vre_permissions.add_group(session, shortcode=SHORTCODE, groups=EDITORS),
        user=vre_permissions.add_user(session, users=USER),
        membership=vre_permissions.add_membership(session, shortcode=SHORTCODE, memberships=MEMBERSHIP),
        data_model=vre_data_model.add_data_model(
            session,
            shortcode=SHORTCODE,
            data_models=DATA_MODELS_INPUT,
            classes=CLASSES_INPUT,
            properties=PROPERTIES_INPUT,
        ),
    )


def _created(result: vre_results.Result[vre_results.ProblemType]) -> list[object]:
    assert isinstance(result, vre_results.Success), result
    return [item.context for item in result.created]


def test_each_operation_creates_its_items(set_up: SetUp) -> None:
    assert _created(set_up.project) == [vre_results.ProjectContext(shortcode=SHORTCODE)]
    assert isinstance(set_up.legal_settings, vre_results.Success), set_up.legal_settings
    assert set_up.legal_settings.created == ()
    assert _created(set_up.permission_settings) == [vre_results.PermissionSettingsContext(shortcode=SHORTCODE)]
    assert _created(set_up.controlled_vocabulary) == [
        vre_results.ControlledVocabularyContext(controlled_vocabulary="colours")
    ]
    assert _created(set_up.group) == [vre_results.GroupContext(group="editors")]
    assert _created(set_up.user) == [vre_results.UserContext(username="vre-e2e-user")]
    assert _created(set_up.membership) == [MEMBERSHIP_CONTEXT]
    assert _created(set_up.data_model) == [*DATA_MODELS, *CLASSES, *PROPERTIES]


def test_the_items_are_on_the_server(set_up: SetUp, session: vre_session.Session) -> None:  # noqa: ARG001  # the fixture writes the items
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


def test_the_legal_settings_are_on_the_server(set_up: SetUp, session: vre_session.Session) -> None:  # noqa: ARG001  # the fixture writes the items
    project = requests.get(f"{session.server}/admin/projects/shortcode/{SHORTCODE}", timeout=10).json()["project"]
    assert (project["dataLicense"], project["dataCopyrightHolder"]) == ("http://rdfh.ch/licenses/cc-by-4.0", "DaSCH")


def _doaps(session: vre_session.Session) -> list[dict[str, str]]:
    iri = read_project_iri(session, SHORTCODE)
    assert isinstance(iri, str)
    client = PermissionsClientLive(server=session.server, auth=session.authentication, project_iri=iri)
    doaps = client.get_project_doaps()
    assert isinstance(doaps, list)
    return doaps


def test_a_private_class_with_a_file_hides_the_file(set_up: SetUp, session: vre_session.Session) -> None:  # noqa: ARG001  # the fixture writes the items
    # the server gives the internal IRIs
    letter = [x for x in _doaps(session) if x.get("forResourceClass", "").endswith("/biblio#Letter")]
    file_value = "http://www.knora.org/ontology/knora-base#hasStillImageFileValue"
    assert {x.get("forProperty") for x in letter} == {None, file_value}


def _cardinalities(session: vre_session.Session, cls: str) -> dict[str, int]:
    """The cardinalities of a class of biblio on the server: the property, then the number."""
    onto = quote_plus(f"{session.server}/ontology/{SHORTCODE}/biblio/v2")
    graph = requests.get(f"{session.server}/v2/ontologies/allentities/{onto}", timeout=10).json()["@graph"]
    supers = next(x for x in graph if x["@id"] == f"biblio:{cls}")["rdfs:subClassOf"]
    return {x["owl:onProperty"]["@id"]: x["owl:cardinality"] for x in supers if "owl:cardinality" in x}


def test_part_of_adds_the_cardinalities_of_its_properties(set_up: SetUp, session: vre_session.Session) -> None:  # noqa: ARG001  # the fixture writes the items
    page = _cardinalities(session, "Page")
    assert (page["knora-api:isPartOf"], page["knora-api:seqnum"]) == (1, 1)
    plate = _cardinalities(session, "Plate")
    assert (plate["biblio:isPlateOf"], plate["biblio:plateNumber"]) == (1, 1)


@pytest.mark.usefixtures("set_up")
def test_the_project_cannot_be_created_again(session: vre_session.Session) -> None:
    assert vre_project.create_project(session, project=PROJECT) == vre_results.Failure(
        problems=(
            vre_results.ProblemDetails(
                detail=vre_results.AlreadyExists(), context=vre_results.ProjectContext(shortcode=SHORTCODE)
            ),
        )
    )


def _legal(
    setting: vre_results.LegalSetting, media_license: vre_project.License | None = None
) -> vre_results.SkippedItem:
    return vre_results.SkippedItem(
        context=vre_results.LegalSettingsContext(shortcode=SHORTCODE, setting=setting, media_license=media_license)
    )


@pytest.mark.usefixtures("set_up")
def test_the_legal_settings_on_the_server_are_skipped(session: vre_session.Session) -> None:
    result = vre_project.set_legal_settings(session, shortcode=SHORTCODE, settings=LEGAL_SETTINGS)
    assert result == vre_results.Success(
        skipped=(
            _legal(vre_results.LegalSetting.ENABLED_MEDIA_LICENSE, vre_project.License.CC_BY_4_0),
            _legal(vre_results.LegalSetting.ENABLED_MEDIA_LICENSE, vre_project.License.BORIS),
            _legal(vre_results.LegalSetting.DATA_LICENSE),
            _legal(vre_results.LegalSetting.DATA_COPYRIGHT_HOLDER),
        )
    )


@pytest.mark.usefixtures("set_up")
def test_the_items_on_the_server_are_skipped(session: vre_session.Session) -> None:
    vocabulary = vre_controlled_vocabularies.add_controlled_vocabulary(
        session, shortcode=SHORTCODE, controlled_vocabularies=COLOURS
    )
    colours = vre_results.ControlledVocabularyContext(controlled_vocabulary="colours")
    assert vocabulary == vre_results.Success(skipped=(vre_results.SkippedItem(context=colours),))
    group = vre_permissions.add_group(session, shortcode=SHORTCODE, groups=EDITORS)
    assert group == vre_results.Success(
        skipped=(vre_results.SkippedItem(context=vre_results.GroupContext(group="editors")),)
    )
    user = vre_permissions.add_user(session, users=USER)
    assert user == vre_results.Success(
        skipped=(vre_results.SkippedItem(context=vre_results.UserContext(username="vre-e2e-user")),)
    )
    membership = vre_permissions.add_membership(session, shortcode=SHORTCODE, memberships=MEMBERSHIP)
    assert membership == vre_results.Success(skipped=(vre_results.SkippedItem(context=MEMBERSHIP_CONTEXT),))


@pytest.mark.usefixtures("set_up")
def test_add_data_model_adds_a_class_and_skips_the_items_that_exist(session: vre_session.Session) -> None:
    result = vre_data_model.add_data_model(
        session,
        shortcode=SHORTCODE,
        data_models=DATA_MODELS_INPUT,
        classes=[*CLASSES_INPUT, NOVEL],
        properties=PROPERTIES_INPUT,
    )
    assert isinstance(result, vre_results.Success), result
    assert [item.context for item in result.created] == [BIBLIO.cls("Novel")]
    assert [item.context for item in result.skipped] == [*DATA_MODELS, *CLASSES, *PROPERTIES]
    assert BIBLIO.cls("Novel") in read_data_models(session, SHORTCODE).plain_classes


@pytest.mark.usefixtures("set_up")
def test_add_data_model_dry_run_writes_nothing(session: vre_session.Session) -> None:
    thesis = vre_data_model.plain_class(BIBLIO.cls("Thesis"), label=vre_texts.Label(en="Thesis"))
    result = vre_data_model.add_data_model(session, shortcode=SHORTCODE, classes=[thesis], dry_run=True)
    assert result == vre_results.Success()
    assert BIBLIO.cls("Thesis") not in read_data_models(session, SHORTCODE).plain_classes


def _other_user(username: str) -> vre_permissions.User:
    return vre_permissions.user(
        username=username,
        email="vre-e2e-other@example.com",
        given_name="Other",
        family_name="User",
        password="test1234",
    )


@pytest.mark.usefixtures("set_up")
def test_add_membership_of_a_user_that_is_not_in_the_set_up(session: vre_session.Session) -> None:
    created = vre_permissions.add_user(session, users=_other_user("vre-e2e-other"))
    assert _created(created) == [vre_results.UserContext(username="vre-e2e-other")]
    # the email is on the server, thus the user exists
    same_email = vre_permissions.add_user(session, users=_other_user("vre-e2e-other-2"))
    assert same_email == vre_results.Success(
        skipped=(vre_results.SkippedItem(context=vre_results.UserContext(username="vre-e2e-other-2")),)
    )
    result = vre_permissions.add_membership(
        session,
        shortcode=SHORTCODE,
        memberships=vre_permissions.membership(
            user=vre_permissions.user_account(username="vre-e2e-other", email="vre-e2e-other@example.com"),
            role=vre_permissions.ProjectRole.WRITE,
        ),
    )
    assert _created(result) == [vre_results.MembershipContext(shortcode=SHORTCODE, username="vre-e2e-other")]


@pytest.mark.usefixtures("set_up")
def test_a_member_gets_the_missing_admin_role_and_group(session: vre_session.Session) -> None:
    admin = vre_permissions.membership(user=USER_ACCOUNT, role=vre_permissions.ProjectRole.ADMIN, groups=["editors"])
    result = vre_permissions.add_membership(session, shortcode=SHORTCODE, memberships=admin)
    assert isinstance(result, vre_results.Success), result
    assert [item.context for item in result.updated] == [MEMBERSHIP_CONTEXT]
    again = vre_permissions.add_membership(session, shortcode=SHORTCODE, memberships=admin)
    assert again == vre_results.Success(skipped=(vre_results.SkippedItem(context=MEMBERSHIP_CONTEXT),))


@pytest.mark.usefixtures("set_up")
def test_private_permission_settings_keep_the_overrules(session: vre_session.Session) -> None:
    settings = vre_permissions.permission_settings(visibility=vre_permissions.Visibility.PRIVATE)
    result = vre_permissions.set_permission_settings(session, shortcode=SHORTCODE, settings=settings)
    assert _created(result) == [vre_results.PermissionSettingsContext(shortcode=SHORTCODE)]
    doaps = _doaps(session)
    group_doaps = [x for x in doaps if x.get("forGroup")]
    assert len(group_doaps) == 1
    assert any(x.get("forResourceClass", "").endswith("/biblio#Letter") for x in doaps)


@pytest.mark.usefixtures("set_up")
def test_the_system_admin_can_do_all_operations(session: vre_session.Session) -> None:
    assert vre_permissions.allowed_operations(session, shortcode=SHORTCODE) == frozenset(vre_permissions.Operation)
