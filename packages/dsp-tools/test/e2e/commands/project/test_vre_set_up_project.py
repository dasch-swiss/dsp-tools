"""
The e2e test of the set-up of a project with the operations of `dsp-vre`.
It is in dsp-tools, because the testcontainers set-up is here. The e2e set-up of `dsp-vre` is an open decision.
"""

from dataclasses import dataclass
from dataclasses import replace
from typing import Any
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
from dsp_vre._data_model.models.definitions import ClassDefinition
from dsp_vre._data_model.primitives.classes import create_class
from dsp_vre._data_model.primitives.data_models import read_data_models
from dsp_vre._data_model.primitives.visibilities import read_visibilities
from dsp_vre._models.complete_input import ExistingItems
from dsp_vre._project.primitives import read_project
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
    visibility=vre_permissions.Visibility.PUBLIC, restricted_view=vre_permissions.restricted_percent(percent=50)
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
BUILT_IN = vre_data_model.names("knora-api")
CARDINALITIES = [
    vre_results.CardinalityContext(class_name=BIBLIO.cls(cls), property_name=prop)
    for cls, prop in [
        ("Book", BIBLIO.prop("title")),
        ("Book", BIBLIO.prop("hasColour")),
        ("Book", BIBLIO.prop("hasAuthor")),
        ("Page", BIBLIO.prop("title")),
        ("Page", BUILT_IN.prop("isPartOf")),
        ("Page", BUILT_IN.prop("seqnum")),
        ("Plate", BIBLIO.prop("isPlateOf")),
        ("Plate", BIBLIO.prop("plateNumber")),
    ]
] + [vre_results.CardinalityContext(class_name=PERSONS.cls("Person"), property_name=PERSONS.prop("name"))]
VISIBILITIES = [
    vre_results.VisibilityContext(item=PERSONS.prop("name")),
    vre_results.VisibilityContext(item=BIBLIO.cls("Letter")),
    vre_results.FileVisibilityContext(class_name=BIBLIO.cls("Letter")),
    vre_results.FileVisibilityContext(class_name=BIBLIO.cls("Page")),
]


@dataclass(frozen=True)
class SetUp:
    """The result of each operation of the set-up, in their order."""

    project: vre_results.Report[
        vre_results.Created | vre_results.Written, vre_results.AlreadyExists | vre_project.ProjectProblem
    ]
    legal_settings: vre_results.Report[vre_results.Written, vre_project.ProjectProblem]
    permission_settings: vre_results.Report[vre_results.Written, vre_permissions.PermissionSettingsProblem]
    controlled_vocabulary: vre_results.Report[
        vre_results.Created | vre_results.Existing, vre_controlled_vocabularies.ControlledVocabularyProblem
    ]
    group: vre_results.Report[vre_results.Created | vre_results.Existing, vre_permissions.GroupProblem]
    user: vre_results.Report[vre_results.Created, vre_results.AlreadyExists | vre_permissions.UserProblem]
    membership: vre_results.Report[vre_results.Written | vre_results.Existing, vre_permissions.MembershipProblem]
    data_model: vre_results.Report[
        vre_results.Created | vre_results.Written | vre_results.Existing, vre_data_model.DataModelProblem
    ]


@pytest.fixture(scope="module")
def session(creds: ServerCredentials) -> vre_session.Session:
    return vre_session.connect(server=creds.server, email=creds.user, password=creds.password).expect()


@pytest.fixture(scope="module")
def set_up(session: vre_session.Session) -> SetUp:
    return SetUp(
        project=vre_project.create_project(session, PROJECT).expect(),
        legal_settings=vre_project.set_legal_settings(session, SHORTCODE, LEGAL_SETTINGS).expect(),
        permission_settings=vre_permissions.set_permission_settings(session, SHORTCODE, PERMISSION_SETTINGS).expect(),
        controlled_vocabulary=vre_controlled_vocabularies.create_or_skip_controlled_vocabularies(
            session, SHORTCODE, [COLOURS]
        ).expect(),
        group=vre_permissions.create_or_skip_groups(session, SHORTCODE, [EDITORS]).expect(),
        user=vre_permissions.create_users(session, [USER]).expect(),
        membership=vre_permissions.add_or_skip_memberships(session, SHORTCODE, [MEMBERSHIP]).expect(),
        data_model=vre_data_model.create_or_skip_data_model(
            session, SHORTCODE, data_models=DATA_MODELS_INPUT, classes=CLASSES_INPUT, properties=PROPERTIES_INPUT
        ).expect(),
    )


def _items_on_server(session: vre_session.Session, shortcode: str = SHORTCODE) -> ExistingItems:
    return read_data_models(session, shortcode).expect().items


def test_each_operation_creates_its_items(set_up: SetUp) -> None:
    assert [x.context for x in set_up.project.succeeded] == [vre_results.ProjectContext(shortcode=SHORTCODE)]
    # the server enables other licenses for a new project, thus the operation also disables licenses
    assert {x.context for x in set_up.legal_settings.succeeded} >= set(_legal_steps(SHORTCODE))
    # the server gives a new project an admin visibility
    assert set_up.permission_settings.succeeded == tuple(
        vre_results.Written(context=_permission(SHORTCODE, x)) for x in vre_results.PermissionSetting
    )
    assert [(type(x), x.context) for x in set_up.controlled_vocabulary.succeeded] == [
        (vre_results.Created, COLOURS.as_context()),
        *((vre_results.Created, x.as_context()) for x in COLOURS.nodes),
    ]
    assert [(type(x), x.context) for x in set_up.group.succeeded] == [
        (vre_results.Created, vre_results.GroupContext(group="editors"))
    ]
    assert [x.context for x in set_up.user.succeeded] == [vre_results.UserContext(username="vre-e2e-user")]
    assert set_up.membership.succeeded == (vre_results.Written(context=MEMBERSHIP_CONTEXT),)
    data_model = set_up.data_model.succeeded
    created = [x.context for x in data_model if isinstance(x, vre_results.Created)]
    written = [x.context for x in data_model if isinstance(x, vre_results.Written)]
    assert sorted(map(str, created)) == sorted(map(str, [*DATA_MODELS, *CLASSES, *PROPERTIES]))
    assert sorted(map(str, written)) == sorted(map(str, [*CARDINALITIES, *VISIBILITIES]))
    assert len(data_model) == len(created) + len(written)


def test_the_items_are_on_the_server(set_up: SetUp, session: vre_session.Session) -> None:  # noqa: ARG001  # the fixture writes the items
    iri = read_project(session, SHORTCODE).expect().iri
    existing = _items_on_server(session)
    assert existing.data_models == {"biblio", "persons"}
    assert existing.plain_classes == {PERSONS.cls("Person"), BIBLIO.cls("Book")}
    assert existing.classes_with_file == {BIBLIO.cls("Page"), BIBLIO.cls("Letter"), BIBLIO.cls("Plate")}
    assert existing.properties >= set(PROPERTIES)
    assert _vocabulary_on_server(session, SHORTCODE, "colours") == {"red": {}, "blue": {}}
    groups = requests.get(f"{session.server}/admin/groups", headers=_headers(session), timeout=10).json()["groups"]
    assert [x["name"] for x in groups if x["project"]["id"] == iri] == ["editors"]
    assert _members(session) == {USER.username}


def _vocabulary_on_server(session: vre_session.Session, shortcode: str, name: str) -> dict[str, Any]:
    """The names of the nodes in the order of the server. The value of each name holds its sub-nodes."""

    def names(nodes: list[dict[str, Any]]) -> dict[str, Any]:
        return {x["name"]: names(x["children"]) for x in nodes}

    url = f"{session.server}/admin/lists"
    vocabularies = requests.get(url, params={"projectShortcode": shortcode}, timeout=10).json()["lists"]
    [iri] = [x["id"] for x in vocabularies if x["name"] == name]
    return names(requests.get(f"{url}/{quote_plus(iri)}", timeout=10).json()["list"]["children"])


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


def _doaps(session: vre_session.Session, shortcode: str = SHORTCODE) -> list[dict[str, Any]]:
    iri = read_project(session, shortcode).expect().iri
    client = PermissionsClientLive(server=session.server, auth=session.authentication, project_iri=iri)
    doaps = client.get_project_doaps()
    assert isinstance(doaps, list)
    return doaps


def test_a_private_class_with_a_file_hides_the_file(set_up: SetUp, session: vre_session.Session) -> None:  # noqa: ARG001  # the fixture writes the items
    # the server gives the internal IRIs
    letter = [x for x in _doaps(session) if x.get("forResourceClass", "").endswith("/biblio#Letter")]
    file_value = "http://www.knora.org/ontology/knora-base#hasStillImageFileValue"
    assert {x.get("forProperty") for x in letter} == {None, file_value}


def _cardinalities(session: vre_session.Session, cls: str, shortcode: str = SHORTCODE) -> dict[str, int]:
    """The cardinalities of a class of biblio on the server in their display order: the property, then the number."""
    onto = quote_plus(f"{session.server}/ontology/{shortcode}/biblio/v2")
    graph = requests.get(f"{session.server}/v2/ontologies/allentities/{onto}", timeout=10).json()["@graph"]
    supers = next(x for x in graph if x["@id"] == f"biblio:{cls}")["rdfs:subClassOf"]
    cardinalities = sorted(
        (x for x in supers if "owl:cardinality" in x), key=lambda x: x.get("salsah-gui:guiOrder", -1)
    )
    return {x["owl:onProperty"]["@id"]: x["owl:cardinality"] for x in cardinalities}


def test_part_of_adds_the_cardinalities_of_its_properties(set_up: SetUp, session: vre_session.Session) -> None:  # noqa: ARG001  # the fixture writes the items
    page = _cardinalities(session, "Page")
    assert (page["knora-api:isPartOf"], page["knora-api:seqnum"]) == (1, 1)
    plate = _cardinalities(session, "Plate")
    assert (plate["biblio:isPlateOf"], plate["biblio:plateNumber"]) == (1, 1)


def _legal(
    shortcode: str, setting: vre_results.LegalSetting, media_license: vre_project.License | None = None
) -> vre_results.LegalSettingsContext:
    return vre_results.LegalSettingsContext(shortcode=shortcode, setting=setting, media_license=media_license)


def _permission(shortcode: str, setting: vre_results.PermissionSetting) -> vre_results.PermissionSettingsContext:
    return vre_results.PermissionSettingsContext(shortcode=shortcode, setting=setting)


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
    iri = read_project(session, SHORTCODE).expect().iri
    assert exists == vre_results.AlreadyExists(context=PROJECT.as_context(), iri=iri)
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
    assert existing == vre_results.Existing(
        context=PROJECT.as_context(), iri=read_project(session, SHORTCODE).expect().iri
    )
    not_found = vre_results.NotFound(context=project.as_context())
    assert vre_project.set_legal_settings(member, "4131", settings) == vre_results.Failure(not_found)


def test_the_items_on_the_server_are_skipped(set_up: SetUp, session: vre_session.Session) -> None:
    vocabulary = vre_controlled_vocabularies.create_or_skip_controlled_vocabularies(session, SHORTCODE, [COLOURS])
    assert vocabulary.expect().succeeded == tuple(
        vre_results.Existing(context=x.context, iri=x.iri) for x in set_up.controlled_vocabulary.succeeded
    )
    [editors] = set_up.group.succeeded
    groups = vre_permissions.create_or_skip_groups(session, SHORTCODE, [EDITORS]).expect().succeeded
    assert groups == (vre_results.Existing(context=editors.context, iri=editors.iri),)
    members = vre_permissions.add_or_skip_memberships(session, SHORTCODE, [MEMBERSHIP]).expect().succeeded
    assert members == (vre_results.Existing(context=MEMBERSHIP_CONTEXT),)


def _node(
    name: str, *nodes: vre_controlled_vocabularies.ControlledVocabularyNode
) -> vre_controlled_vocabularies.ControlledVocabularyNode:
    return vre_controlled_vocabularies.node(
        name=name, label=vre_texts.Label(en=name, de=name), comment=vre_texts.Comment(en=name), nodes=nodes
    )


def test_a_controlled_vocabulary_gets_its_missing_nodes(session: vre_session.Session) -> None:
    vre_project.create_project(session, _other_project("4136", "vre-e2e-tree")).expect()
    first = replace(COLOURS, nodes=(_node("warm", _node("red", _node("crimson", _node("ruby")))), _node("cold")))
    created = (
        vre_controlled_vocabularies.create_or_skip_controlled_vocabularies(session, "4136", [first]).expect().succeeded
    )
    assert {type(x) for x in created} == {vre_results.Created}
    assert _vocabulary_on_server(session, "4136", "colours") == {"warm": {"red": {"crimson": {"ruby": {}}}}, "cold": {}}

    second = replace(
        COLOURS,
        nodes=(
            _node("grey"),
            _node("warm", _node("orange", _node("amber")), _node("red", _node("crimson"), _node("scarlet"))),
        ),
    )
    report = (
        vre_controlled_vocabularies.create_or_skip_controlled_vocabularies(session, "4136", [second]).expect().succeeded
    )
    assert [x.context for x in report if isinstance(x, vre_results.Existing)] == [
        COLOURS.as_context(),
        *(vre_results.NodeContext(node=x) for x in ("warm", "red", "crimson")),
    ]
    assert [x.context for x in report if isinstance(x, vre_results.Created)] == [
        vre_results.NodeContext(node=x) for x in ("grey", "orange", "amber", "scarlet")
    ]
    on_server = _vocabulary_on_server(session, "4136", "colours")
    # the comparison of two dictionaries ignores their order, but the order of the siblings is a part of the promise
    assert str(on_server) == str(
        {"grey": {}, "warm": {"orange": {"amber": {}}, "red": {"crimson": {"ruby": {}}, "scarlet": {}}}, "cold": {}}
    )


def test_a_new_node_follows_its_nearest_preceding_sibling(session: vre_session.Session) -> None:
    vre_project.create_project(session, _other_project("4152", "vre-e2e-order")).expect()
    create = vre_controlled_vocabularies.create_or_skip_controlled_vocabularies

    def order(*names: str) -> list[str]:
        """The order of the top-level nodes on the server after a call with these nodes."""
        create(session, "4152", [replace(COLOURS, nodes=tuple(_node(x) for x in names))]).expect_report()
        return list(_vocabulary_on_server(session, "4152", "colours"))

    create(session, "4152", [replace(COLOURS, name="shapes", nodes=(_node("round"),))]).expect()
    assert order("c", "a", "e") == ["c", "a", "e"]
    assert order("c", "b", "a", "d", "e", "f") == ["c", "b", "a", "d", "e", "f"]
    assert order("first", "c", "a", "g") == ["first", "c", "b", "a", "g", "d", "e", "f"]
    # the name `round` is in use at another place, thus the server refuses this node
    assert order("c", "round", "h") == ["first", "c", "h", "b", "a", "g", "d", "e", "f"]
    assert order("i", "j") == ["i", "j", "first", "c", "h", "b", "a", "g", "d", "e", "f"]


def test_a_name_of_the_project_at_another_place_is_rejected(session: vre_session.Session) -> None:
    vre_project.create_project(session, _other_project("4137", "vre-e2e-names")).expect()
    create = vre_controlled_vocabularies.create_or_skip_controlled_vocabularies
    create(session, "4137", [replace(COLOURS, nodes=(_node("warm", _node("red")),))]).expect()
    moved = replace(COLOURS, nodes=(_node("red", _node("crimson")), _node("cold", _node("warm"))))
    shapes = replace(COLOURS, name="red", nodes=(_node("round"),))
    vocabularies = [create(session, "4137", [x]).expect_report() for x in (moved, shapes)]
    rejected = [x for report in vocabularies for x in report.failed if isinstance(x, vre_results.Rejected)]
    assert [x.context for x in rejected] == [
        vre_results.NodeContext(node="red"),
        vre_results.NodeContext(node="warm"),
        shapes.as_context(),
    ]
    assert all("already used" in x.reason for x in rejected)
    assert _vocabulary_on_server(session, "4137", "colours") == {"warm": {"red": {}}, "cold": {}}


@pytest.mark.usefixtures("set_up")
def test_a_caller_without_the_right_writes_no_controlled_vocabulary(session: vre_session.Session) -> None:
    caller = _new_admin(session, "4138")
    create = vre_controlled_vocabularies.create_or_skip_controlled_vocabularies
    needs = vre_results.RequiredRole.PROJECT_ADMIN
    extended = replace(COLOURS, nodes=(*COLOURS.nodes, _node("green", _node("lime"))))
    report = create(caller, SHORTCODE, [extended, replace(COLOURS, name="shapes", nodes=())]).expect_report()
    green, lime = vre_results.NodeContext(node="green"), vre_results.NodeContext(node="lime")
    assert [type(x) for x in report.succeeded] == [vre_results.Existing] * 3
    assert report.failed == (
        vre_results.MissingRight(context=green, needs=needs),
        vre_results.NotAttempted(context=lime, blocked_by=green),
        vre_results.MissingRight(
            context=vre_results.ControlledVocabularyContext(controlled_vocabulary="shapes"), needs=needs
        ),
    )
    no_project = vre_results.NotFound(context=vre_results.ProjectContext(shortcode="4199"))
    assert create(session, "4199", [COLOURS]) == vre_results.Failure(no_project)


@pytest.mark.usefixtures("set_up")
def test_a_second_run_of_the_data_model_adds_only_the_new_class(session: vre_session.Session) -> None:
    done = (
        vre_data_model.create_or_skip_data_model(
            session,
            SHORTCODE,
            data_models=DATA_MODELS_INPUT,
            classes=[*CLASSES_INPUT, NOVEL],
            properties=PROPERTIES_INPUT,
        )
        .expect()
        .succeeded
    )
    title = vre_results.CardinalityContext(class_name=NOVEL.name, property_name=BIBLIO.prop("title"))
    assert [x.context for x in done if not isinstance(x, vre_results.Existing)] == [NOVEL.name, title]
    existing = [x.context for x in done if isinstance(x, vre_results.Existing)]
    expected = [*DATA_MODELS, *CLASSES, *PROPERTIES, *CARDINALITIES, *VISIBILITIES]
    assert sorted(map(str, existing)) == sorted(map(str, expected))
    assert NOVEL.name in _items_on_server(session).plain_classes


def _biblio_project(session: vre_session.Session, shortcode: str) -> None:
    vre_project.create_project(session, _other_project(shortcode, f"vre-e2e-{shortcode}")).expect()
    model = vre_data_model.data_model(BIBLIO, label="Bibliography")
    vre_data_model.create_or_skip_data_model(session, shortcode, data_models=[model]).expect()


def _text(
    name: str, visibility: vre_permissions.Visibility = vre_permissions.Visibility.PUBLIC
) -> vre_data_model.TextOneLineProperty:
    return vre_data_model.text_one_line_property(
        BIBLIO.prop(name), label=vre_texts.Label(en=name), visibility=visibility
    )


def _book(*names: str) -> vre_data_model.PlainClass:
    return vre_data_model.plain_class(
        BIBLIO.cls("Book"),
        label=vre_texts.Label(en="Book"),
        cardinalities=[vre_data_model.one_cardinality(BIBLIO.prop(x)) for x in names],
    )


def test_a_class_that_exists_gets_its_missing_cardinality(session: vre_session.Session) -> None:
    _biblio_project(session, "4139")
    create = vre_data_model.create_or_skip_data_model
    first, second = [_text("title"), _text("note")], [_text("subtitle")]
    create(session, "4139", properties=first, classes=[_book("title", "note")]).expect()
    done = create(session, "4139", properties=second, classes=[_book("subtitle", "title")]).expect().succeeded
    missing, title = (
        vre_results.CardinalityContext(class_name=BIBLIO.cls("Book"), property_name=BIBLIO.prop(x))
        for x in ("subtitle", "title")
    )
    assert {x.context: type(x) for x in done} == {
        BIBLIO.cls("Book"): vre_results.Existing,
        title: vre_results.Existing,
        BIBLIO.prop("subtitle"): vre_results.Created,
        missing: vre_results.Written,
    }
    own = [x for x in _cardinalities(session, "Book", "4139") if x.startswith("biblio:")]
    assert own == ["biblio:title", "biblio:note", "biblio:subtitle"]


def test_the_visibility_of_items_that_exist(session: vre_session.Session) -> None:
    _biblio_project(session, "413A")
    create = vre_data_model.create_or_skip_data_model
    diary, letter = (
        vre_data_model.image_class(
            BIBLIO.cls(name), label=vre_texts.Label(en=name), visibility=vre_permissions.Visibility.PRIVATE
        )
        for name in ("Diary", "Letter")
    )
    public_diary, public_letter = (replace(x, visibility=vre_permissions.Visibility.PUBLIC) for x in (diary, letter))
    note = _text("note", vre_permissions.Visibility.PRIVATE)
    create(session, "413A", classes=[diary, public_letter], properties=[note]).expect()
    before = len(_doaps(session, "413A"))

    # the server has the visibility of the diary and of the note, but none of the letter
    report = create(session, "413A", classes=[public_diary, letter], properties=[_text("note")]).expect_report()
    diary_visibility, letter_visibility = (vre_results.VisibilityContext(item=x.name) for x in (diary, letter))
    diary_files, letter_files = (vre_results.FileVisibilityContext(class_name=x.name) for x in (diary, letter))
    assert report.failed == (
        vre_results.VisibilityMismatch(context=diary_visibility),
        vre_results.VisibilityMismatch(context=diary_files),
        vre_results.VisibilityMismatch(context=vre_results.VisibilityContext(item=note.name)),
    )
    assert [x.context for x in report.succeeded if isinstance(x, vre_results.Written)] == [
        letter_visibility,
        letter_files,
    ]
    assert len(_doaps(session, "413A")) == before + 2


def test_a_rejected_property_blocks_only_its_cardinality(session: vre_session.Session) -> None:
    _biblio_project(session, "413B")
    link = vre_data_model.link_property(
        BIBLIO.prop("link"), label=vre_texts.Label(en="Link"), target_restriction=BIBLIO.cls("Book")
    )
    # the values of the super-property are links, and the values of this property are texts
    note = replace(_text("note"), project_super_properties=(link.name,))
    report = vre_data_model.create_or_skip_data_model(
        session, "413B", properties=[link, note, _text("title")], classes=[_book("note", "title")]
    ).expect_report()
    rejected, blocked = report.failed
    assert isinstance(rejected, vre_results.Rejected)
    assert (rejected.context, bool(rejected.reason)) == (note.name, True)
    cardinality = vre_results.CardinalityContext(class_name=BIBLIO.cls("Book"), property_name=note.name)
    assert blocked == vre_results.NotAttempted(context=cardinality, blocked_by=note.name)
    assert _items_on_server(session, "413B").properties == {link.name, BIBLIO.prop("linkValue"), BIBLIO.prop("title")}
    assert "biblio:title" in _cardinalities(session, "Book", "413B")


def test_a_write_with_an_old_version_is_a_conflict(session: vre_session.Session) -> None:
    _biblio_project(session, "413C")
    old = read_data_models(session, "413C").expect().versions["biblio"]
    vre_data_model.create_or_skip_data_model(session, "413C", classes=[_book()]).expect()
    page = ClassDefinition.from_class(replace(_book(), name=BIBLIO.cls("Page")))
    conflict = vre_results.Conflict(context=BIBLIO.cls("Page"))
    assert create_class(session, "413C", page, version=old) == vre_results.Failure(conflict)
    # without a version, the primitive reads the version of the data model
    assert isinstance(create_class(session, "413C", page).expect().done, vre_results.Created)


@pytest.mark.usefixtures("set_up")
def test_a_caller_without_the_right_writes_no_data_model(session: vre_session.Session) -> None:
    caller = _new_admin(session, "413D")
    create = vre_data_model.create_or_skip_data_model
    needs = vre_results.RequiredRole.PROJECT_ADMIN
    atlas = vre_data_model.names("atlas")
    model = vre_data_model.data_model(atlas, label="Atlas")
    diary = vre_data_model.plain_class(
        BIBLIO.cls("Diary"), label=vre_texts.Label(en="Diary"), visibility=vre_permissions.Visibility.PRIVATE
    )
    before = _items_on_server(session)
    report = create(caller, SHORTCODE, data_models=[DATA_MODELS_INPUT[0], model], classes=[diary]).expect_report()
    assert [type(x) for x in report.succeeded] == [vre_results.Existing]
    visibility = vre_results.VisibilityContext(item=diary.name)
    assert set(report.failed) == {
        vre_results.MissingRight(context=vre_results.DataModelContext(data_model="atlas"), needs=needs),
        vre_results.MissingRight(context=diary.name, needs=needs),
        vre_results.NotAttempted(context=visibility, blocked_by=diary.name),
    }
    assert _items_on_server(session) == before
    no_project = vre_results.NotFound(context=vre_results.ProjectContext(shortcode="4199"))
    assert create(session, "4199", data_models=[model]) == vre_results.Failure(no_project)


def test_a_valid_data_model_for_an_empty_project(session: vre_session.Session) -> None:
    shortcode = "413E"
    vre_project.create_project(session, _other_project(shortcode, "vre-e2e-413E")).expect()
    vre_controlled_vocabularies.create_or_skip_controlled_vocabularies(session, shortcode, [COLOURS]).expect()
    before = _state(session, shortcode)
    preview = vre_data_model.validate_data_model(
        session, shortcode, data_models=DATA_MODELS_INPUT, classes=CLASSES_INPUT, properties=PROPERTIES_INPUT
    ).expect()
    assert (preview.existing, preview.problems) == ((), ())
    assert _state(session, shortcode) == before
    done = vre_data_model.create_or_skip_data_model(
        session, shortcode, data_models=DATA_MODELS_INPUT, classes=CLASSES_INPUT, properties=PROPERTIES_INPUT
    ).expect()
    assert tuple(x.context for x in done.succeeded) == preview.missing


def test_a_valid_data_model_for_a_project_with_a_part_of_it(session: vre_session.Session) -> None:
    shortcode = "413F"
    _biblio_project(session, shortcode)
    private_book = replace(_book("title"), visibility=vre_permissions.Visibility.PRIVATE)
    vre_data_model.create_or_skip_data_model(
        session, shortcode, classes=[private_book], properties=[_text("title")]
    ).expect()
    before = _state(session, shortcode)
    items: dict[str, Any] = {"classes": [_book("title", "note")], "properties": [_text("title"), _text("note")]}
    result = vre_data_model.validate_data_model(session, shortcode, **items)
    assert isinstance(result, vre_results.Success)
    preview = result.value
    title, note = (
        vre_results.CardinalityContext(class_name=BIBLIO.cls("Book"), property_name=BIBLIO.prop(x))
        for x in ("title", "note")
    )
    mismatch = vre_results.VisibilityMismatch(context=vre_results.VisibilityContext(item=BIBLIO.cls("Book")))
    assert set(preview.missing) == {BIBLIO.prop("note"), note}
    assert set(preview.existing) == {BIBLIO.cls("Book"), BIBLIO.prop("title"), title}
    assert preview.problems == (mismatch,)
    assert _state(session, shortcode) == before
    report = vre_data_model.create_or_skip_data_model(session, shortcode, **items).expect_report()
    assert report.failed == preview.problems
    assert tuple(x.context for x in report.succeeded if isinstance(x, vre_results.Existing)) == preview.existing
    assert tuple(x.context for x in report.succeeded if not isinstance(x, vre_results.Existing)) == preview.missing


@pytest.mark.usefixtures("set_up")
def test_the_validation_finds_the_problems_before_the_first_write(session: vre_session.Session) -> None:
    before = _state(session)
    colour = vre_data_model.controlled_vocabulary_property(
        BIBLIO.prop("shade"),
        label=vre_texts.Label(en="Shade"),
        controlled_vocabulary=vre_data_model.controlled_vocabulary_ref(name="shades"),
    )
    diary = replace(_book("missing"), name=BIBLIO.cls("Diary"))
    result = vre_data_model.validate_data_model(session, SHORTCODE, classes=[diary], properties=[colour])
    problems = (
        vre_results.ProblemDetails(detail=vre_results.UnresolvedReference(target="biblio:missing"), context=diary.name),
        vre_results.ProblemDetails(detail=vre_results.UnresolvedReference(target="shades"), context=colour.name),
    )
    project = vre_results.ProjectContext(shortcode=SHORTCODE)
    assert result == vre_results.Failure(vre_results.InvalidInput(context=project, problems=problems))
    assert result == vre_data_model.create_or_skip_data_model(session, SHORTCODE, classes=[diary], properties=[colour])
    assert _state(session) == before
    no_project = vre_results.NotFound(context=vre_results.ProjectContext(shortcode="4199"))
    assert vre_data_model.validate_data_model(session, "4199") == vre_results.Failure(no_project)


@pytest.mark.usefixtures("set_up")
def test_a_caller_without_a_right_can_validate(session: vre_session.Session) -> None:
    outsider = _user("vre-e2e-validate", "vre-e2e-validate@example.com")
    vre_permissions.create_users(session, [outsider]).expect()
    caller = vre_session.connect(server=session.server, email=outsider.email, password=outsider.password).expect()
    assert vre_permissions.allowed_operations(caller, SHORTCODE).expect() == frozenset()
    before = _state(session)
    essay = replace(NOVEL, name=BIBLIO.cls("Essay"))
    result = vre_data_model.validate_data_model(caller, SHORTCODE, data_models=DATA_MODELS_INPUT, classes=[essay])
    title = vre_results.CardinalityContext(class_name=essay.name, property_name=BIBLIO.prop("title"))
    missing_right = vre_results.MissingRight(
        context=vre_results.ProjectContext(shortcode=SHORTCODE), needs=vre_results.RequiredRole.PROJECT_ADMIN
    )
    assert result == vre_results.Success(
        vre_data_model.DataModelPreview(
            missing=(essay.name, title), existing=tuple(DATA_MODELS), problems=(missing_right,)
        )
    )
    assert _state(session) == before


def _state(session: vre_session.Session, shortcode: str = SHORTCODE) -> tuple[object, ...]:
    """The data models with their versions, the cardinalities with their positions, and the visibilities."""
    return read_data_models(session, shortcode).expect(), read_visibilities(session, shortcode).expect()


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


def _group_doaps(session: vre_session.Session, shortcode: str) -> dict[str, set[tuple[str, str]]]:
    """The visibility for each group: the permissions and the groups that have them. The names have no prefix."""

    def name(iri: str) -> str:
        return iri.rpartition("#")[2]

    return {
        name(x["forGroup"]): {(y["name"], name(y["additionalInformation"])) for y in x["hasPermissions"]}
        for x in _doaps(session, shortcode)
        if x.get("forGroup")
    }


PRIVATE_ON_SERVER = {("CR", "ProjectAdmin"), ("D", "ProjectMember")}
PUBLIC_ON_SERVER = PRIVATE_ON_SERVER | {("V", "KnownUser"), ("V", "UnknownUser")}


def _restricted_view(session: vre_session.Session, shortcode: str) -> dict[str, object]:
    url = f"{session.server}/admin/projects/shortcode/{shortcode}/RestrictedViewSettings"
    settings: dict[str, object] = requests.get(url, headers=_headers(session), timeout=10).json()["settings"]
    return settings


@pytest.mark.usefixtures("set_up")
def test_private_permission_settings_keep_the_overrules(session: vre_session.Session) -> None:
    assert _group_doaps(session, SHORTCODE) == {"ProjectMember": PUBLIC_ON_SERVER}
    settings = vre_permissions.permission_settings(visibility=vre_permissions.Visibility.PRIVATE)
    visibility = vre_results.Written(context=_permission(SHORTCODE, vre_results.PermissionSetting.VISIBILITY))
    # the second call finds the same visibility
    for _ in range(2):
        written = vre_permissions.set_permission_settings(session, SHORTCODE, settings).expect().succeeded
        assert written == (visibility,)
        assert _group_doaps(session, SHORTCODE) == {"ProjectMember": PRIVATE_ON_SERVER}
    assert any((x.get("forResourceClass") or "").endswith("/biblio#Letter") for x in _doaps(session))
    assert _restricted_view(session, SHORTCODE)["size"] == "pct:50"


def test_a_private_project_stays_private_after_a_call_for_the_restricted_view(session: vre_session.Session) -> None:
    admin = _new_admin(session, "4151")
    private = vre_permissions.permission_settings(visibility=vre_permissions.Visibility.PRIVATE)
    vre_permissions.set_permission_settings(session, "4151", private).expect()
    # a project admin has the right for this call
    settings = vre_permissions.permission_settings(restricted_view=vre_permissions.restricted_percent(percent=20))
    written = vre_permissions.set_permission_settings(admin, "4151", settings).expect().succeeded
    assert written == (vre_results.Written(context=_permission("4151", vre_results.PermissionSetting.RESTRICTED_VIEW)),)
    assert _restricted_view(session, "4151")["size"] == "pct:20"
    assert _group_doaps(session, "4151") == {"ProjectMember": PRIVATE_ON_SERVER}


def _new_admin(session: vre_session.Session, shortcode: str) -> vre_session.Session:
    """The session of a user that has no other role than project admin of a project of its own."""
    vre_project.create_project(session, _other_project(shortcode, f"vre-e2e-{shortcode}")).expect()
    user = _user(f"vre-e2e-admin-{shortcode}", f"vre-e2e-admin-{shortcode}@example.com")
    vre_permissions.create_users(session, [user]).expect()
    membership = replace(_membership(user), role=vre_permissions.ProjectRole.ADMIN)
    vre_permissions.add_or_skip_memberships(session, shortcode, [membership]).expect()
    return vre_session.connect(server=session.server, email=user.email, password=user.password).expect()


def test_a_project_admin_sets_only_the_restricted_view(session: vre_session.Session) -> None:
    admin = _new_admin(session, "4133")
    before = _group_doaps(session, "4133")
    settings = vre_permissions.permission_settings(
        visibility=vre_permissions.Visibility.PRIVATE, restricted_view=vre_permissions.watermark()
    )
    visibility, admin_visibility, restricted_view = (_permission("4133", x) for x in vre_results.PermissionSetting)
    report = vre_permissions.set_permission_settings(admin, "4133", settings).expect_report()
    assert report.failed == (
        vre_results.MissingRight(context=visibility, needs=vre_results.RequiredRole.SYSTEM_ADMIN),
        vre_results.NotAttempted(context=admin_visibility, blocked_by=visibility),
    )
    assert report.succeeded == (vre_results.Written(context=restricted_view),)
    assert _group_doaps(session, "4133") == before
    assert _restricted_view(session, "4133")["watermark"] is True


@pytest.mark.usefixtures("set_up")
def test_set_permission_settings_writes_nothing_without_a_right_or_a_project(session: vre_session.Session) -> None:
    admin_of_another_project = _new_admin(session, "4134")
    before = _group_doaps(session, SHORTCODE)
    settings = vre_permissions.permission_settings(restricted_view=vre_permissions.watermark())
    refused = vre_results.MissingRight(
        context=vre_results.PermissionSettingsContext(shortcode=SHORTCODE), needs=vre_results.RequiredRole.PROJECT_ADMIN
    )
    result = vre_permissions.set_permission_settings(admin_of_another_project, SHORTCODE, settings)
    assert result == vre_results.Failure(refused)
    assert _group_doaps(session, SHORTCODE) == before
    assert _restricted_view(session, SHORTCODE)["size"] == "pct:50"
    no_project = vre_results.NotFound(context=vre_results.ProjectContext(shortcode="4199"))
    assert vre_permissions.set_permission_settings(session, "4199", settings) == vre_results.Failure(no_project)


def _has_written_all(result: vre_results.Result[vre_results.Report[Any, Any], Any]) -> bool:
    return isinstance(result, vre_results.Success) and not result.value.failed


def _first_problem(result: vre_results.Result[vre_results.Report[Any, Any], Any]) -> object:
    return result.problem if isinstance(result, vre_results.Failure) else result.value.failed[0]


def _tried_operations(caller: vre_session.Session, shortcode: str, name: str) -> set[vre_permissions.Operation]:
    """
    Call each operation, and return the ones that write. `name` makes the names of the items unique on the server.
    A project admin writes only a part of the permission settings, thus this operation is not in the result.
    """
    operations = vre_permissions.Operation
    new_project = _other_project(shortcode[:2] + "F" + shortcode[3], f"vre-e2e-{name}")
    user = _user(f"vre-e2e-{name}", f"vre-e2e-{name}@example.com")
    vocabulary = replace(COLOURS, name=name, nodes=())
    model = vre_data_model.names(name)
    private_class = vre_data_model.plain_class(
        model.cls("Diary"), label=vre_texts.Label(en="Diary"), visibility=vre_permissions.Visibility.PRIVATE
    )
    reports = {
        operations.CREATE_PROJECT: vre_project.create_project(caller, new_project),
        operations.SET_LEGAL_SETTINGS: vre_project.set_legal_settings(caller, shortcode, LEGAL_SETTINGS),
        operations.SET_PERMISSION_SETTINGS: vre_permissions.set_permission_settings(
            caller, shortcode, PERMISSION_SETTINGS
        ),
        operations.CREATE_USERS: vre_permissions.create_users(caller, [user]),
        operations.CREATE_GROUPS: vre_permissions.create_or_skip_groups(
            caller, shortcode, [replace(EDITORS, name=name)]
        ),
        operations.ADD_MEMBERSHIPS: vre_permissions.add_or_skip_memberships(caller, shortcode, [MEMBERSHIP]),
        operations.CREATE_CONTROLLED_VOCABULARIES: vre_controlled_vocabularies.create_or_skip_controlled_vocabularies(
            caller, shortcode, [vocabulary]
        ),
        operations.CREATE_DATA_MODEL: vre_data_model.create_or_skip_data_model(
            caller, shortcode, data_models=[vre_data_model.data_model(model, label=name)], classes=[private_class]
        ),
    }
    assert reports.keys() == set(operations)
    refused = {x: _first_problem(result) for x, result in reports.items() if not _has_written_all(result)}
    # another problem, for example an invalid name, does not prove that the right is missing
    assert {type(x) for x in refused.values()} <= {vre_results.MissingRight}
    return reports.keys() - refused.keys()


@pytest.mark.usefixtures("set_up")
def test_the_allowed_operations_are_the_ones_that_the_server_accepts(session: vre_session.Session) -> None:
    operations = vre_permissions.Operation
    admin = _new_admin(session, "4135")
    outsider = _user("vre-e2e-out", "vre-e2e-out@example.com")
    vre_permissions.create_users(session, [outsider]).expect()
    without_role = vre_session.connect(server=session.server, email=outsider.email, password=outsider.password).expect()

    allowed = vre_permissions.allowed_operations(admin, "4135").expect()
    assert allowed == set(operations) - {operations.CREATE_PROJECT, operations.SET_PERMISSION_SETTINGS}
    assert _tried_operations(admin, "4135", "try-admin") == allowed

    allowed = vre_permissions.allowed_operations(admin, SHORTCODE).expect()
    assert allowed == {operations.CREATE_USERS}
    assert _tried_operations(admin, SHORTCODE, "try-other") == allowed

    assert vre_permissions.allowed_operations(without_role, "4135").expect() == frozenset()
    assert _tried_operations(without_role, "4135", "try-nobody") == set()

    allowed = vre_permissions.allowed_operations(session, "4135").expect()
    assert allowed == set(operations)
    assert _tried_operations(session, "4135", "try-system") == allowed


def test_the_allowed_operations_without_the_project(session: vre_session.Session) -> None:
    operations = vre_permissions.Operation
    assert vre_permissions.allowed_operations(session, "4199").expect() == {
        operations.CREATE_PROJECT,
        operations.CREATE_USERS,
    }
