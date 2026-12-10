"""
The e2e test of `set_up_project()` and `add_to_project()` of `dsp-vre`.
It is in dsp-tools, because the testcontainers set-up is here. The e2e set-up of `dsp-vre` is an open decision.
"""

from urllib.parse import quote_plus

import pytest
import requests

from dsp_tools.cli.args import ServerCredentials
from dsp_vre._create.existing import read_project_on_server
from dsp_vre.clients.permissions_client_live import PermissionsClientLive
from dsp_vre.controlled_vocabularies import controlled_vocabularies
from dsp_vre.data_model import cardinalities
from dsp_vre.data_model import classes
from dsp_vre.data_model import data_models
from dsp_vre.data_model import properties
from dsp_vre.models.contexts import ControlledVocabularyContext
from dsp_vre.models.contexts import DataModelContext
from dsp_vre.models.contexts import GroupContext
from dsp_vre.models.contexts import LegalSettingsContext
from dsp_vre.models.contexts import MembershipContext
from dsp_vre.models.contexts import PermissionSettingsContext
from dsp_vre.models.contexts import ProjectContext
from dsp_vre.models.contexts import UserContext
from dsp_vre.models.refs import ControlledVocabularyRef
from dsp_vre.models.results import SkippedItem
from dsp_vre.models.results import Success
from dsp_vre.models.session import Connected
from dsp_vre.models.session import Session
from dsp_vre.models.texts import Comments
from dsp_vre.models.texts import Descriptions
from dsp_vre.models.texts import Labels
from dsp_vre.names import names
from dsp_vre.permissions import groups
from dsp_vre.permissions import memberships
from dsp_vre.permissions import users
from dsp_vre.permissions.models.users import ProjectRole
from dsp_vre.permissions.models.users import User
from dsp_vre.permissions.models.visibility import FileVisibility
from dsp_vre.permissions.models.visibility import Visibility
from dsp_vre.project import legal
from dsp_vre.project import projects
from dsp_vre.project.models.legal_settings import License
from dsp_vre.session import connect
from dsp_vre.set_up import add_to_project
from dsp_vre.set_up import set_up_project

SHORTCODE = "4126"
BIBLIO = names("biblio")
PERSONS = names("persons")

PROJECT = projects.project(
    shortcode=SHORTCODE,
    shortname="vre-e2e",
    longname="The e2e project of dsp-vre",
    descriptions=Descriptions(en="The server requires a description."),
)
LEGAL_SETTINGS = legal.settings(
    enabled_media_licenses=[License.CC_BY_4_0, License.CC_0_1_0],
    data_license=License.CC_BY_4_0,
    data_copyright_holder="DaSCH",
)
CLASSES_INPUT = [
    classes.plain(
        data_model="persons",
        name="Person",
        labels=Labels(en="Person"),
        cardinalities=[cardinalities.one(PERSONS.prop("name"))],
    ),
    classes.plain(
        data_model="biblio",
        name="Book",
        labels=Labels(en="Book"),
        cardinalities=[
            cardinalities.one(BIBLIO.prop("title")),
            cardinalities.zero_or_one(BIBLIO.prop("hasColour")),
            cardinalities.zero_or_more(BIBLIO.prop("hasAuthor")),
        ],
    ),
    classes.image(
        data_model="biblio",
        name="Page",
        labels=Labels(en="Page"),
        cardinalities=[cardinalities.zero_or_one(BIBLIO.prop("title"))],
        file_visibility=FileVisibility.LIMITED_VIEW,
        part_of=classes.part_of(target=BIBLIO.cls("Book")),
    ),
    classes.image(data_model="biblio", name="Letter", labels=Labels(en="Letter"), visibility=Visibility.PRIVATE),
    classes.image(
        data_model="biblio",
        name="Plate",
        labels=Labels(en="Plate"),
        part_of=classes.part_of(
            target=BIBLIO.cls("Book"),
            is_part_of=properties.is_part_of(data_model="biblio", name="isPlateOf", labels=Labels(en="Plate of")),
            seqnum=properties.seqnum(
                data_model="biblio",
                name="plateNumber",
                labels=Labels(en="Plate number"),
                comments=Comments(en="The position of the plate in the book"),
            ),
        ),
    ),
]
PARTS = {
    "controlled_vocabularies": [
        controlled_vocabularies.controlled_vocabulary(
            name="colours",
            labels=Labels(en="Colours"),
            comments=Comments(en="The colours"),
            nodes=[
                controlled_vocabularies.node(name="red", labels=Labels(en="Red")),
                controlled_vocabularies.node(name="blue", labels=Labels(en="Blue")),
            ],
        )
    ],
    "data_models": [
        data_models.data_model(name="biblio", label="Bibliography"),
        data_models.data_model(name="persons", label="Persons"),
    ],
    "properties": [
        properties.text_one_line(data_model="biblio", name="title", labels=Labels(en="Title")),
        properties.controlled_vocabulary(
            data_model="biblio",
            name="hasColour",
            labels=Labels(en="Colour"),
            controlled_vocabulary=ControlledVocabularyRef(name="colours"),
        ),
        properties.link(
            data_model="biblio", name="hasAuthor", labels=Labels(en="Author"), target_restriction=PERSONS.cls("Person")
        ),
        properties.text_one_line(
            data_model="persons", name="name", labels=Labels(en="Name"), visibility=Visibility.PRIVATE
        ),
    ],
    "classes": CLASSES_INPUT,
    "groups": [groups.group(name="editors", descriptions=Descriptions(en="The server requires a description."))],
    "users": [
        users.user(
            username="vre-e2e-user",
            email="vre-e2e-user@example.com",
            given_name="Vre",
            family_name="User",
            password="test1234",
        )
    ],
    "memberships": [memberships.membership(username="vre-e2e-user", role=ProjectRole.ADMIN, groups=["editors"])],
}
MEMBERSHIP = MembershipContext(shortcode=SHORTCODE, username="vre-e2e-user")
NOVEL = classes.plain(
    data_model="biblio",
    name="Novel",
    labels=Labels(en="Novel"),
    project_super_classes=[BIBLIO.cls("Book")],
    cardinalities=[cardinalities.one(BIBLIO.prop("title"))],
)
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


@pytest.fixture(scope="module")
def session(creds: ServerCredentials) -> Session:
    connected = connect(server=creds.server, email=creds.user, password=creds.password)
    assert isinstance(connected, Connected)
    return connected.session


@pytest.fixture(scope="module")
def set_up_result(session: Session) -> Success:
    result = set_up_project(session, project=PROJECT, legal_settings=LEGAL_SETTINGS, **PARTS)  # type: ignore[arg-type]
    assert isinstance(result, Success), result
    return result


def test_set_up_project_creates_each_item(set_up_result: Success) -> None:
    contexts = [item.context for item in set_up_result.created]
    assert contexts == [
        ProjectContext(shortcode=SHORTCODE),
        LegalSettingsContext(shortcode=SHORTCODE),
        ControlledVocabularyContext(controlled_vocabulary="colours"),
        GroupContext(group="editors"),
        UserContext(username="vre-e2e-user"),
        MEMBERSHIP,
        *DATA_MODELS,
        *CLASSES,
        *PROPERTIES,
        PermissionSettingsContext(shortcode=SHORTCODE),
    ]
    assert set_up_result.skipped == ()


def test_the_items_are_on_the_server(set_up_result: Success, session: Session) -> None:  # noqa: ARG001  # the fixture writes the items
    on_server = read_project_on_server(session, SHORTCODE)
    assert on_server.project_iri is not None
    existing = on_server.existing
    assert existing.data_models == {"biblio", "persons"}
    assert existing.plain_classes == {PERSONS.cls("Person"), BIBLIO.cls("Book")}
    assert existing.classes_with_file == {BIBLIO.cls("Page"), BIBLIO.cls("Letter"), BIBLIO.cls("Plate")}
    assert existing.properties >= set(PROPERTIES)
    assert existing.controlled_vocabularies == {"colours"}
    assert existing.node_names >= {"red", "blue"}
    assert existing.groups == {"editors"}


def test_a_private_class_with_a_file_hides_the_file(set_up_result: Success, session: Session) -> None:  # noqa: ARG001  # the fixture writes the items
    project_iri = read_project_on_server(session, SHORTCODE).project_iri
    assert project_iri is not None
    client = PermissionsClientLive(server=session.server, auth=session.authentication, project_iri=project_iri)
    doaps = client.get_project_doaps()
    assert isinstance(doaps, list)
    # the server gives the internal IRIs
    letter = [x for x in doaps if x.get("forResourceClass", "").endswith("/biblio#Letter")]
    file_value = "http://www.knora.org/ontology/knora-base#hasStillImageFileValue"
    assert {x.get("forProperty") for x in letter} == {None, file_value}


def _cardinalities(session: Session, cls: str) -> dict[str, int]:
    """The cardinalities of a class of biblio on the server: the property, then the number."""
    onto = quote_plus(f"{session.server}/ontology/{SHORTCODE}/biblio/v2")
    graph = requests.get(f"{session.server}/v2/ontologies/allentities/{onto}", timeout=10).json()["@graph"]
    supers = next(x for x in graph if x["@id"] == f"biblio:{cls}")["rdfs:subClassOf"]
    return {x["owl:onProperty"]["@id"]: x["owl:cardinality"] for x in supers if "owl:cardinality" in x}


def test_part_of_adds_the_cardinalities_of_its_properties(set_up_result: Success, session: Session) -> None:  # noqa: ARG001  # the fixture writes the items
    page = _cardinalities(session, "Page")
    assert (page["knora-api:isPartOf"], page["knora-api:seqnum"]) == (1, 1)
    plate = _cardinalities(session, "Plate")
    assert (plate["biblio:isPlateOf"], plate["biblio:plateNumber"]) == (1, 1)


def test_add_to_project_adds_a_class_and_skips_the_items_that_exist(
    set_up_result: Success,  # noqa: ARG001  # the fixture writes the items
    session: Session,
) -> None:
    parts = PARTS | {"classes": [*CLASSES_INPUT, NOVEL]}
    result = add_to_project(session, shortcode=SHORTCODE, legal_settings=LEGAL_SETTINGS, **parts)  # type: ignore[arg-type]
    assert isinstance(result, Success), result
    assert [item.context for item in result.created] == [BIBLIO.cls("Novel")]
    assert [item.context for item in result.skipped] == [
        LegalSettingsContext(shortcode=SHORTCODE),
        ControlledVocabularyContext(controlled_vocabulary="colours"),
        GroupContext(group="editors"),
        UserContext(username="vre-e2e-user"),
        MEMBERSHIP,
        *DATA_MODELS,
        *CLASSES,
        *PROPERTIES,
    ]
    assert BIBLIO.cls("Novel") in read_project_on_server(session, SHORTCODE).existing.plain_classes


def _other_user(username: str) -> User:
    return users.user(
        username=username,
        email="vre-e2e-other@example.com",
        given_name="Other",
        family_name="User",
        password="test1234",
    )


def test_add_membership_of_a_user_that_is_not_in_the_input(
    set_up_result: Success,  # noqa: ARG001  # the fixture writes the project
    session: Session,
) -> None:
    created = users.add_user(session, users=_other_user("vre-e2e-other"))
    assert isinstance(created, Success), created
    assert [item.context for item in created.created] == [UserContext(username="vre-e2e-other")]
    # the email is on the server, thus the user exists
    same_email = users.add_user(session, users=_other_user("vre-e2e-other-2"))
    assert same_email == Success(skipped=(SkippedItem(context=UserContext(username="vre-e2e-other-2")),))
    result = memberships.add_membership(
        session,
        shortcode=SHORTCODE,
        memberships=memberships.membership(username="vre-e2e-other", role=ProjectRole.WRITE),
    )
    assert isinstance(result, Success), result
    assert [item.context for item in result.created] == [
        MembershipContext(shortcode=SHORTCODE, username="vre-e2e-other")
    ]
