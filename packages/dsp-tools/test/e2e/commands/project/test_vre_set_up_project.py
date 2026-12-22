"""
The e2e test of the set-up of a project with the operations of `dsp-vre`.
It is in dsp-tools, because the testcontainers set-up is here. The e2e set-up of `dsp-vre` is an open decision.
"""

from dataclasses import dataclass
from dataclasses import replace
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
    keywords=["e2e"],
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

    project: vre_results.Report[
        vre_results.Created | vre_results.Written, vre_results.AlreadyExists | vre_project.ProjectProblem
    ]
    legal_settings: vre_results.Report[vre_results.Written, vre_project.ProjectProblem]
    permission_settings: vre_results.SummaryResult
    controlled_vocabulary: vre_results.SummaryResult
    group: vre_results.Report[vre_results.Created | vre_results.Existing, vre_permissions.GroupProblem]
    user: vre_results.Report[vre_results.Created, vre_results.AlreadyExists | vre_permissions.UserProblem]
    membership: vre_results.Report[vre_results.Written | vre_results.Existing, vre_permissions.MembershipProblem]
    data_model: vre_results.SummaryResult


@pytest.fixture(scope="module")
def session(creds: ServerCredentials) -> vre_session.Session:
    return vre_session.connect(server=creds.server, email=creds.user, password=creds.password).expect()


@pytest.fixture(scope="module")
def set_up(session: vre_session.Session) -> SetUp:
    return SetUp(
        project=vre_project.create_project(session, PROJECT).expect(),
        legal_settings=vre_project.set_legal_settings(session, SHORTCODE, LEGAL_SETTINGS).expect(),
        permission_settings=vre_permissions.set_permission_settings(
            session, shortcode=SHORTCODE, settings=PERMISSION_SETTINGS
        ),
        controlled_vocabulary=vre_controlled_vocabularies.add_controlled_vocabulary(
            session, shortcode=SHORTCODE, controlled_vocabularies=COLOURS
        ),
        group=vre_permissions.create_or_skip_groups(session, SHORTCODE, [EDITORS]).expect(),
        user=vre_permissions.create_users(session, [USER]).expect(),
        membership=vre_permissions.add_or_skip_memberships(session, SHORTCODE, [MEMBERSHIP]).expect(),
        data_model=vre_data_model.add_data_model(
            session,
            shortcode=SHORTCODE,
            data_models=DATA_MODELS_INPUT,
            classes=CLASSES_INPUT,
            properties=PROPERTIES_INPUT,
        ),
    )


def _created(result: vre_results.SummaryResult) -> list[object]:
    assert isinstance(result, vre_results.SummarySuccess), result
    return [item.context for item in result.created]


def test_each_operation_creates_its_items(set_up: SetUp) -> None:
    assert [x.context for x in set_up.project.succeeded] == [vre_results.ProjectContext(shortcode=SHORTCODE)]
    # the server enables other licenses for a new project, thus the operation also disables licenses
    assert {x.context for x in set_up.legal_settings.succeeded} >= set(_legal_steps(SHORTCODE))
    assert _created(set_up.permission_settings) == [vre_results.PermissionSettingsContext(shortcode=SHORTCODE)]
    assert _created(set_up.controlled_vocabulary) == [
        vre_results.ControlledVocabularyContext(controlled_vocabulary="colours")
    ]
    assert [(type(x), x.context) for x in set_up.group.succeeded] == [
        (vre_results.Created, vre_results.GroupContext(group="editors"))
    ]
    assert [x.context for x in set_up.user.succeeded] == [vre_results.UserContext(username="vre-e2e-user")]
    assert set_up.membership.succeeded == (vre_results.Written(context=MEMBERSHIP_CONTEXT),)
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
    groups = requests.get(f"{session.server}/admin/groups", headers=_headers(session), timeout=10).json()["groups"]
    assert [x["name"] for x in groups if x["project"]["id"] == iri] == ["editors"]
    assert _members(session) == {USER.username}


def _headers(session: vre_session.Session) -> dict[str, str]:
    return {"Authorization": f"Bearer {session.authentication.get_token()}"}


def _members(session: vre_session.Session, kind: str = "members") -> set[str]:
    """The usernames of the members, or of the project admins with the kind `admin-members`. Needs a system admin."""
    url = f"{session.server}/admin/projects/shortcode/{SHORTCODE}/{kind}"
    return {x["username"] for x in requests.get(url, headers=_headers(session), timeout=10).json()["members"]}


def _license_iri(slug: str) -> str:
    return f"http://rdfh.ch/licenses/{slug}"


LEGAL_SETTINGS_ON_SERVER: dict[str, object] = {
    "enabledLicenses": {_license_iri("cc-by-4.0"), _license_iri("boris")},
    "dataLicense": _license_iri("cc-by-4.0"),
    "dataCopyrightHolder": "DaSCH",
    "defaultDataAuthorship": [],
}


def _legal_settings_on_server(session: vre_session.Session, shortcode: str) -> dict[str, object]:
    project = requests.get(f"{session.server}/admin/projects/shortcode/{shortcode}", timeout=10).json()["project"]
    return {x: project[x] for x in LEGAL_SETTINGS_ON_SERVER} | {"enabledLicenses": set(project["enabledLicenses"])}


def test_the_legal_settings_are_on_the_server(set_up: SetUp, session: vre_session.Session) -> None:  # noqa: ARG001  # the fixture writes the items
    assert _legal_settings_on_server(session, SHORTCODE) == LEGAL_SETTINGS_ON_SERVER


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


def _legal(
    shortcode: str, setting: vre_results.LegalSetting, media_license: vre_project.License | None = None
) -> vre_results.LegalSettingsContext:
    return vre_results.LegalSettingsContext(shortcode=shortcode, setting=setting, media_license=media_license)


def _legal_steps(shortcode: str) -> list[vre_results.LegalSettingsContext]:
    """The steps of `LEGAL_SETTINGS`, without the licenses that the operation disables."""
    return [
        _legal(shortcode, vre_results.LegalSetting.ENABLED_MEDIA_LICENSE, vre_project.License.CC_BY_4_0),
        _legal(shortcode, vre_results.LegalSetting.ENABLED_MEDIA_LICENSE, vre_project.License.BORIS),
        _legal(shortcode, vre_results.LegalSetting.ALLOWED_COPYRIGHT_HOLDER),
        _legal(shortcode, vre_results.LegalSetting.DATA_SETTINGS),
    ]


def _other_project(shortcode: str, shortname: str) -> vre_project.Project:
    return replace(PROJECT, shortcode=shortcode, shortname=shortname)


OTHER_SETTINGS = vre_project.legal_settings(
    enabled_media_licenses=[vre_project.License.CC_0_1_0],
    data_license=vre_project.License.CC_BY_SA_4_0,
    data_copyright_holder="Basel",
    default_data_authorship=["Ada"],
)


def test_a_new_project_enables_only_the_licenses_of_the_input(session: vre_session.Session) -> None:
    project = _other_project("4127", "vre-e2e-new")
    done = vre_project.create_project(session, project, LEGAL_SETTINGS).expect().succeeded
    assert [x.context for x in done] == [project.as_context(), *_legal_steps("4127")]
    assert _legal_settings_on_server(session, "4127") == LEGAL_SETTINGS_ON_SERVER


@pytest.mark.usefixtures("set_up")
def test_create_project_does_not_change_a_project_that_exists(session: vre_session.Session) -> None:
    before = _legal_settings_on_server(session, SHORTCODE)
    report = vre_project.create_project(session, PROJECT, OTHER_SETTINGS).expect_report()
    exists, *settings = report.failed
    iri = read_project_iri(session, SHORTCODE)
    assert exists == vre_results.AlreadyExists(context=PROJECT.as_context(), iri=str(iri))
    assert len(settings) == 3
    assert all(isinstance(x, vre_results.NotAttempted) for x in settings)
    assert report.succeeded == ()
    assert _legal_settings_on_server(session, SHORTCODE) == before


def test_create_or_skip_project_does_not_change_a_project_that_exists(session: vre_session.Session) -> None:
    project = _other_project("4128", "vre-e2e-skip")
    created, *settings = vre_project.create_or_skip_project(session, project, LEGAL_SETTINGS).expect().succeeded
    assert isinstance(created, vre_results.Created)
    assert [x.context for x in settings] == _legal_steps("4128")
    other_name = replace(project, longname="Another name")
    skipped = vre_project.create_or_skip_project(session, other_name, OTHER_SETTINGS).expect().succeeded
    assert skipped == (vre_results.Existing(context=project.as_context(), iri=created.iri),)
    assert _legal_settings_on_server(session, "4128") == LEGAL_SETTINGS_ON_SERVER


def test_set_legal_settings_replaces_the_settings_of_the_server(session: vre_session.Session) -> None:
    project = _other_project("4150", "vre-e2e-replace")
    vre_project.create_project(session, project, LEGAL_SETTINGS).expect()
    settings = vre_project.set_legal_settings(session, "4150", OTHER_SETTINGS).expect().succeeded
    assert {x.context for x in settings} == {
        _legal("4150", vre_results.LegalSetting.ENABLED_MEDIA_LICENSE, vre_project.License.CC_0_1_0),
        _legal("4150", vre_results.LegalSetting.DISABLED_MEDIA_LICENSE, vre_project.License.CC_BY_4_0),
        _legal("4150", vre_results.LegalSetting.DISABLED_MEDIA_LICENSE, vre_project.License.BORIS),
        _legal("4150", vre_results.LegalSetting.ALLOWED_COPYRIGHT_HOLDER),
        _legal("4150", vre_results.LegalSetting.DATA_SETTINGS),
    }
    assert _legal_settings_on_server(session, "4150") == {
        "enabledLicenses": {_license_iri("cc-0-1.0")},
        "dataLicense": _license_iri("cc-by-sa-4.0"),
        "dataCopyrightHolder": "Basel",
        "defaultDataAuthorship": ["Ada"],
    }


def test_set_legal_settings_keeps_the_omitted_settings(session: vre_session.Session) -> None:
    vre_project.create_project(session, _other_project("4129", "vre-e2e-set"), LEGAL_SETTINGS).expect()
    settings = vre_project.legal_settings(data_copyright_holder="Basel")
    vre_project.set_legal_settings(session, "4129", settings).expect()
    expected = LEGAL_SETTINGS_ON_SERVER | {"dataCopyrightHolder": "Basel"}
    assert _legal_settings_on_server(session, "4129") == expected
    # the server cannot remove an allowed copyright holder
    holders = requests.get(
        f"{session.server}/admin/projects/shortcode/4129/legal-info/copyright-holders",
        headers={"Authorization": f"Bearer {session.authentication.get_token()}"},
        timeout=10,
    ).json()["data"]
    assert {"DaSCH", "Basel"} <= set(holders)


@pytest.mark.usefixtures("set_up")
def test_a_shortname_that_is_in_use_is_rejected(session: vre_session.Session) -> None:
    project = replace(PROJECT, shortcode="4130")
    [rejected] = vre_project.create_project(session, project).expect_report().failed
    assert isinstance(rejected, vre_results.Rejected)
    assert rejected.context == project.as_context()
    assert PROJECT.shortname in rejected.reason


@pytest.mark.usefixtures("set_up")
def test_the_problems_of_a_user_without_rights(session: vre_session.Session) -> None:
    member = vre_session.connect(server=session.server, email=USER.email, password=USER.password).expect()
    project = _other_project("4131", "vre-e2e-right")
    assert vre_project.create_project(member, project).expect_report().failed == (
        vre_results.MissingRight(context=project.as_context(), needs=vre_results.RequiredRole.SYSTEM_ADMIN),
    )
    settings = vre_project.legal_settings(default_data_authorship=["Ada"])
    context = _legal(SHORTCODE, vre_results.LegalSetting.DATA_SETTINGS)
    assert vre_project.set_legal_settings(member, SHORTCODE, settings).expect_report().failed == (
        vre_results.MissingRight(context=context, needs=vre_results.RequiredRole.PROJECT_ADMIN),
    )
    # a project that exists needs no right
    [existing] = vre_project.create_or_skip_project(member, PROJECT, LEGAL_SETTINGS).expect().succeeded
    assert existing == vre_results.Existing(context=PROJECT.as_context(), iri=str(read_project_iri(session, SHORTCODE)))
    not_found = vre_results.NotFound(context=project.as_context())
    assert vre_project.set_legal_settings(member, "4131", settings) == vre_results.Failure(not_found)


def test_the_items_on_the_server_are_skipped(set_up: SetUp, session: vre_session.Session) -> None:
    vocabulary = vre_controlled_vocabularies.add_controlled_vocabulary(
        session, shortcode=SHORTCODE, controlled_vocabularies=COLOURS
    )
    colours = vre_results.ControlledVocabularyContext(controlled_vocabulary="colours")
    assert vocabulary == vre_results.SummarySuccess(skipped=(vre_results.SkippedItem(context=colours),))
    [editors] = set_up.group.succeeded
    groups = vre_permissions.create_or_skip_groups(session, SHORTCODE, [EDITORS]).expect().succeeded
    assert groups == (vre_results.Existing(context=editors.context, iri=editors.iri),)
    members = vre_permissions.add_or_skip_memberships(session, SHORTCODE, [MEMBERSHIP]).expect().succeeded
    assert members == (vre_results.Existing(context=MEMBERSHIP_CONTEXT),)


@pytest.mark.usefixtures("set_up")
def test_add_data_model_adds_a_class_and_skips_the_items_that_exist(session: vre_session.Session) -> None:
    result = vre_data_model.add_data_model(
        session,
        shortcode=SHORTCODE,
        data_models=DATA_MODELS_INPUT,
        classes=[*CLASSES_INPUT, NOVEL],
        properties=PROPERTIES_INPUT,
    )
    assert isinstance(result, vre_results.SummarySuccess), result
    assert [item.context for item in result.created] == [BIBLIO.cls("Novel")]
    assert [item.context for item in result.skipped] == [*DATA_MODELS, *CLASSES, *PROPERTIES]
    assert BIBLIO.cls("Novel") in read_data_models(session, SHORTCODE).plain_classes


@pytest.mark.usefixtures("set_up")
def test_add_data_model_dry_run_writes_nothing(session: vre_session.Session) -> None:
    thesis = vre_data_model.plain_class(BIBLIO.cls("Thesis"), label=vre_texts.Label(en="Thesis"))
    result = vre_data_model.add_data_model(session, shortcode=SHORTCODE, classes=[thesis], dry_run=True)
    assert result == vre_results.SummarySuccess()
    assert BIBLIO.cls("Thesis") not in read_data_models(session, SHORTCODE).plain_classes


def _user(username: str, email: str) -> vre_permissions.User:
    return vre_permissions.user(
        username=username, email=email, given_name="Other", family_name="User", password="test1234"
    )


def _membership(user: vre_permissions.User) -> vre_permissions.ProjectMembership:
    account = vre_permissions.user_account(username=user.username, email=user.email)
    return vre_permissions.membership(user=account, role=vre_permissions.ProjectRole.WRITE)


def test_a_user_that_exists(set_up: SetUp, session: vre_session.Session) -> None:
    [user] = set_up.user.succeeded
    assert vre_permissions.create_users(session, [USER]).expect_report().failed == (
        vre_results.AlreadyExists(context=user.context, iri=user.iri),
    )
    existing = (vre_results.Existing(context=user.context, iri=user.iri),)
    assert vre_permissions.create_or_skip_users(session, [USER]).expect().succeeded == existing
    assert (
        vre_permissions.create_or_ensure_users(session, [replace(USER, given_name="X")]).expect().succeeded == existing
    )


@pytest.mark.usefixtures("set_up")
@pytest.mark.parametrize("changed", ["username", "email"])
def test_another_person_has_the_username_or_the_email(session: vre_session.Session, changed: str) -> None:
    other = _user(
        username="vre-e2e-unused" if changed == "username" else USER.username,
        email="vre-e2e-unused@example.com" if changed == "email" else USER.email,
    )
    context = other.as_context()
    [skipped] = vre_permissions.create_or_skip_users(session, [other]).expect().succeeded
    assert isinstance(skipped, vre_results.Existing)
    mismatch = vre_results.UserMismatch(
        context=context, email=other.email, username_exists=changed == "email", email_exists=changed == "username"
    )
    assert vre_permissions.create_or_ensure_users(session, [other]).expect_report().failed == (mismatch,)


def test_create_the_missing_users_and_add_all_to_the_project(session: vre_session.Session) -> None:
    # needs its own persons, because the test proves who becomes a member
    known, new = (_user(f"vre-e2e-{x}", f"vre-e2e-{x}@example.com") for x in ("known", "new"))
    person = _user("vre-e2e-common", "vre-e2e-person@example.com")
    same_username = _user("vre-e2e-common", "vre-e2e-another-person@example.com")
    vre_permissions.create_users(session, [known, person]).expect()
    before = _members(session)

    users = vre_permissions.create_or_ensure_users(session, [known, new, same_username]).expect_report()
    assert [type(x) for x in users.succeeded] == [vre_results.Existing, vre_results.Created]
    mismatch = vre_results.UserMismatch(
        context=person.as_context(), email=same_username.email, username_exists=True, email_exists=False
    )
    assert users.failed == (mismatch,)
    memberships = [_membership(x) for x in (known, new, same_username)]
    members = vre_permissions.add_or_skip_memberships(session, SHORTCODE, memberships).expect_report()
    assert members.succeeded == tuple(
        vre_results.Written(context=vre_results.MembershipContext(shortcode=SHORTCODE, username=x.username))
        for x in (known, new)
    )
    assert members.failed == (mismatch,)
    assert _members(session) == before | {known.username, new.username}


@pytest.mark.usefixtures("set_up")
def test_a_group_name_of_another_project_is_rejected(session: vre_session.Session) -> None:
    vre_project.create_project(session, _other_project("4132", "vre-e2e-group")).expect()
    [rejected] = vre_permissions.create_or_skip_groups(session, "4132", [EDITORS]).expect_report().failed
    assert isinstance(rejected, vre_results.Rejected)
    assert rejected.context == EDITORS.as_context()


@pytest.mark.usefixtures("set_up")
def test_a_caller_without_the_right_writes_no_user_group_or_membership(session: vre_session.Session) -> None:
    person, stranger = _user("vre-e2e-caller", "vre-e2e-caller@example.com"), _user("vre-e2e-no", "vre-e2e-no@b.ch")
    vre_permissions.create_users(session, [person]).expect()
    caller = vre_session.connect(server=session.server, email=person.email, password=person.password).expect()
    needs = vre_results.RequiredRole.PROJECT_ADMIN
    assert vre_permissions.create_or_ensure_users(caller, [stranger]).expect_report().failed == (
        vre_results.MissingRight(context=stranger.as_context(), needs=needs),
    )
    readers = replace(EDITORS, name="vre-e2e-readers")
    assert vre_permissions.create_or_skip_groups(caller, SHORTCODE, [readers]).expect_report().failed == (
        vre_results.MissingRight(context=readers.as_context(), needs=needs),
    )
    member = vre_results.MembershipContext(shortcode=SHORTCODE, username=person.username)
    assert vre_permissions.add_or_skip_memberships(caller, SHORTCODE, [_membership(person)]).expect_report().failed == (
        vre_results.MissingRight(context=member, needs=needs),
    )
    # the server hides the email of the other user from this caller, and the package finds the same user
    [existing] = vre_permissions.create_or_ensure_users(caller, [USER]).expect().succeeded
    assert isinstance(existing, vre_results.Existing)


@pytest.mark.usefixtures("set_up")
def test_a_member_gets_the_missing_admin_role_and_group(session: vre_session.Session) -> None:
    admin = vre_permissions.membership(
        user=USER_ACCOUNT, role=vre_permissions.ProjectRole.ADMIN, groups=["vre-e2e-missing", "editors"]
    )
    parts = (
        vre_results.ProjectAdminContext(shortcode=SHORTCODE, username=USER.username),
        vre_results.GroupMembershipContext(shortcode=SHORTCODE, group="editors", username=USER.username),
    )
    no_group = vre_results.NotFound(context=vre_results.GroupContext(group="vre-e2e-missing"))
    first = vre_permissions.add_or_skip_memberships(session, SHORTCODE, [admin]).expect_report()
    assert first.succeeded == (
        vre_results.Existing(context=MEMBERSHIP_CONTEXT),
        *(vre_results.Written(context=x) for x in parts),
    )
    assert first.failed == (no_group,)
    again = vre_permissions.add_or_skip_memberships(session, SHORTCODE, [admin]).expect_report()
    assert again.succeeded == tuple(vre_results.Existing(context=x) for x in (MEMBERSHIP_CONTEXT, *parts))
    assert _members(session, "admin-members") == {USER.username}

    # a project admin has the right for the legal settings
    admin_session = vre_session.connect(server=session.server, email=USER.email, password=USER.password).expect()
    settings = vre_project.set_legal_settings(admin_session, SHORTCODE, LEGAL_SETTINGS).expect().succeeded
    assert [x.context for x in settings] == _legal_steps(SHORTCODE)

    # a project admin can also create a user and add the user to the project
    user = _user("vre-e2e-by-admin", "vre-e2e-by-admin@example.com")
    vre_permissions.create_users(admin_session, [user]).expect()
    [added] = vre_permissions.add_or_skip_memberships(admin_session, SHORTCODE, [_membership(user)]).expect().succeeded
    assert isinstance(added, vre_results.Written)
    assert user.username in _members(session)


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
