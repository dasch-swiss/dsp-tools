from collections.abc import Callable
from typing import Any

import pytest

from dsp_vre._create import to_parsed
from dsp_vre._create.models.parsed_ontology import Cardinality
from dsp_vre._create.models.parsed_ontology import GuiElement
from dsp_vre._create.models.parsed_ontology import KnoraObjectType
from dsp_vre._create.models.parsed_ontology import ParsedClass
from dsp_vre._create.models.parsed_ontology import ParsedClassCardinalities
from dsp_vre._create.models.parsed_ontology import ParsedProperty
from dsp_vre._create.models.parsed_ontology import ParsedPropertyCardinality
from dsp_vre._create.models.parsed_project import DefaultPermissions
from dsp_vre._create.models.parsed_project import GlobalLimitedViewPermission
from dsp_vre._create.models.parsed_project import LimitedViewClasses
from dsp_vre._create.models.parsed_project import ParsedGroup
from dsp_vre._create.models.parsed_project import ParsedGroupDescription
from dsp_vre._create.models.parsed_project import ParsedList
from dsp_vre._create.models.parsed_project import ParsedListNode
from dsp_vre._create.models.parsed_project import ParsedNodeInfo
from dsp_vre._create.models.parsed_project import ParsedProjectMetadata
from dsp_vre._create.models.parsed_project import ParsedUser
from dsp_vre._create.models.parsed_project import ParsedUserMemberShipInfo
from dsp_vre.controlled_vocabularies import controlled_vocabularies
from dsp_vre.data_model import cardinalities
from dsp_vre.data_model import classes
from dsp_vre.data_model import data_models
from dsp_vre.data_model import properties
from dsp_vre.data_model.models.classes import ImageClass
from dsp_vre.data_model.models.classes import PartOf
from dsp_vre.data_model.models.classes import ResourceClass
from dsp_vre.data_model.models.properties import Property
from dsp_vre.models.refs import ControlledVocabularyRef
from dsp_vre.models.refs import ExternalIri
from dsp_vre.models.texts import Comments
from dsp_vre.models.texts import Descriptions
from dsp_vre.models.texts import Labels
from dsp_vre.models.texts import Language
from dsp_vre.names import names
from dsp_vre.permissions import groups
from dsp_vre.permissions import memberships
from dsp_vre.permissions import project_permissions
from dsp_vre.permissions import users
from dsp_vre.permissions.models.users import ProjectRole
from dsp_vre.permissions.models.visibility import FileVisibility
from dsp_vre.permissions.models.visibility import Visibility
from dsp_vre.project import legal
from dsp_vre.project import projects
from dsp_vre.project.models.legal_settings import License

SERVER = "https://api.dasch.swiss"
KNORA = "http://api.knora.org/ontology/knora-api/v2#"
BIBLIO_IRI = "http://api.dasch.swiss/ontology/0854/biblio/v2"
BIBLIO = names("biblio")
LABELS = Labels(en="Label", de="Bezeichnung")
IRIS = to_parsed.ProjectIris(server=SERVER, shortcode="0854")


def test_iris_of_a_class_and_a_property() -> None:
    assert IRIS.data_model("biblio") == BIBLIO_IRI
    assert IRIS.name(BIBLIO.cls("Book")) == f"{BIBLIO_IRI}#Book"
    assert IRIS.name(BIBLIO.prop("title")) == f"{BIBLIO_IRI}#title"


def test_project_metadata_with_legal_settings() -> None:
    project = projects.project(
        shortcode="0854",
        shortname="daschland",
        longname="Daschland",
        descriptions=Descriptions(en="A project"),
        keywords=["art"],
    )
    settings = legal.settings(
        enabled_licenses=[License.CC_BY_4_0, License.CC_0_1_0],
        data_license=License.CC_BY_4_0,
        data_copyright_holder="University of Basel",
        default_data_authorship=["Hilma af Klint"],
    )
    assert to_parsed.project_metadata(project, settings) == ParsedProjectMetadata(
        shortcode="0854",
        shortname="daschland",
        longname="Daschland",
        descriptions={"en": "A project"},
        keywords=["art"],
        enabled_licenses=["http://rdfh.ch/licenses/cc-by-4.0", "http://rdfh.ch/licenses/cc-0-1.0"],
        data_license="http://rdfh.ch/licenses/cc-by-4.0",
        data_copyright_holder="University of Basel",
        default_data_authorship=["Hilma af Klint"],
    )


def test_project_metadata_without_legal_settings() -> None:
    project = projects.project(
        shortcode="0854", shortname="daschland", longname="Daschland", descriptions=Descriptions(en="A project")
    )
    result = to_parsed.project_metadata(project, None)
    assert (result.enabled_licenses, result.data_license, result.default_data_authorship) == ([], None, [])


@pytest.mark.parametrize("license_", list(License))
def test_each_license_has_an_iri(license_: License) -> None:
    assert to_parsed.license_iri(license_).startswith("http://rdfh.ch/licenses/")


def test_users_groups_and_memberships() -> None:
    user = users.user(
        username="jdoe", email="j@example.com", given_name="J", family_name="Doe", password="pw", language=Language.DE
    )
    group = groups.group(name="editors", descriptions=Descriptions(en="Editors"))
    admin = memberships.membership(username="jdoe", role=ProjectRole.ADMIN, groups=["editors"])
    writer = memberships.membership(username="jroe", role=ProjectRole.WRITE)
    assert to_parsed.users([user]) == [
        ParsedUser(username="jdoe", email="j@example.com", given_name="J", family_name="Doe", password="pw", lang="de")
    ]
    assert to_parsed.groups([group]) == [
        ParsedGroup(name="editors", descriptions=[ParsedGroupDescription(lang="en", text="Editors")])
    ]
    assert to_parsed.memberships([admin, writer]) == [
        ParsedUserMemberShipInfo(username="jdoe", is_admin=True, groups=["editors"]),
        ParsedUserMemberShipInfo(username="jroe", is_admin=False, groups=[]),
    ]


def test_controlled_vocabulary_with_nodes() -> None:
    vocabulary = controlled_vocabularies.controlled_vocabulary(
        name="colours",
        labels=Labels(en="Colours"),
        comments=Comments(en="All colours"),
        nodes=[
            controlled_vocabularies.node(
                name="warm",
                labels=Labels(en="Warm"),
                nodes=[controlled_vocabularies.node(name="red", labels=Labels(en="Red"))],
            )
        ],
    )
    red = ParsedListNode(node_info=ParsedNodeInfo(name="red", labels={"en": "Red"}, comments=None), children=[])
    warm = ParsedListNode(node_info=ParsedNodeInfo(name="warm", labels={"en": "Warm"}, comments=None), children=[red])
    assert to_parsed.lists([vocabulary]) == [
        ParsedList(
            list_info=ParsedNodeInfo(name="colours", labels={"en": "Colours"}, comments={"en": "All colours"}),
            children=[warm],
        )
    ]


@pytest.mark.parametrize(
    ("factory", "knora_class"),
    [
        (classes.plain, "Resource"),
        (classes.image, "StillImageRepresentation"),
        (classes.video, "MovingImageRepresentation"),
        (classes.audio, "AudioRepresentation"),
        (classes.document, "DocumentRepresentation"),
        (classes.text, "TextRepresentation"),
        (classes.compressed_archive, "ArchiveRepresentation"),
    ],
)
def test_each_kind_of_class_has_its_knora_super_class(factory: Callable[..., ResourceClass], knora_class: str) -> None:
    cls = factory(data_model="biblio", name="Book", labels=LABELS)
    assert to_parsed.parsed_class(cls, IRIS).supers == [f"{KNORA}{knora_class}"]


def test_class_with_project_super_classes_and_external_mappings() -> None:
    cls = classes.plain(
        data_model="biblio",
        name="Novel",
        labels=LABELS,
        comments=Comments(fr="Roman"),
        project_super_classes=[BIBLIO.cls("Book")],
        external_mappings=[ExternalIri(iri="http://www.cidoc-crm.org/cidoc-crm/E22")],
    )
    assert to_parsed.parsed_class(cls, IRIS) == ParsedClass(
        name=f"{BIBLIO_IRI}#Novel",
        labels={"en": "Label", "de": "Bezeichnung"},
        comments={"fr": "Roman"},
        supers=[f"{BIBLIO_IRI}#Book", "http://www.cidoc-crm.org/cidoc-crm/E22"],
        onto_iri=BIBLIO_IRI,
    )


def test_cardinalities_keep_the_order_as_gui_order() -> None:
    cls = classes.plain(
        data_model="biblio",
        name="Book",
        labels=LABELS,
        cardinalities=[cardinalities.one(BIBLIO.prop("title")), cardinalities.zero_or_more(BIBLIO.prop("note"))],
    )
    assert to_parsed.class_cardinalities(cls, IRIS) == ParsedClassCardinalities(
        class_iri=f"{BIBLIO_IRI}#Book",
        cards=[
            ParsedPropertyCardinality(propname=f"{BIBLIO_IRI}#title", cardinality=Cardinality.C_1, gui_order=0),
            ParsedPropertyCardinality(propname=f"{BIBLIO_IRI}#note", cardinality=Cardinality.C_0_N, gui_order=1),
        ],
    )


def _prop(factory: Callable[..., Property], **kwargs: Any) -> Property:
    return factory(data_model="biblio", name="p", labels=LABELS, **kwargs)


@pytest.mark.parametrize(
    ("prop", "knora_super", "object_type", "gui_element"),
    [
        (_prop(properties.boolean), "hasValue", KnoraObjectType.BOOLEAN, GuiElement.CHECKBOX),
        (_prop(properties.color), "hasColor", KnoraObjectType.COLOR, GuiElement.COLORPICKER),
        (_prop(properties.comment), "hasComment", KnoraObjectType.TEXT, GuiElement.RICHTEXT),
        (_prop(properties.date), "hasValue", KnoraObjectType.DATE, GuiElement.DATE),
        (_prop(properties.decimal), "hasValue", KnoraObjectType.DECIMAL, GuiElement.SPINBOX),
        (_prop(properties.geolocation), "hasValue", KnoraObjectType.GEOLOCATION, GuiElement.GEOLOCATION),
        (_prop(properties.geoname), "hasValue", KnoraObjectType.GEONAME, GuiElement.GEONAMES),
        (_prop(properties.integer), "hasValue", KnoraObjectType.INT, GuiElement.SPINBOX),
        (
            _prop(properties.region_preview),
            "hasRegionPreview",
            KnoraObjectType.REGION_PREVIEW,
            GuiElement.REGION_PREVIEW,
        ),
        (_prop(properties.text_formatted), "hasValue", KnoraObjectType.TEXT, GuiElement.RICHTEXT),
        (_prop(properties.text_multi_line), "hasValue", KnoraObjectType.TEXT, GuiElement.TEXTAREA),
        (_prop(properties.text_one_line), "hasValue", KnoraObjectType.TEXT, GuiElement.SIMPLETEXT),
        (_prop(properties.time), "hasValue", KnoraObjectType.TIME, GuiElement.TIME_STAMP),
        (_prop(properties.uri), "hasValue", KnoraObjectType.URI, GuiElement.SIMPLETEXT),
        (_prop(properties.link), "hasLinkTo", f"{KNORA}Resource", GuiElement.SEARCHBOX),
        (
            _prop(properties.link, target_restriction=BIBLIO.cls("Person")),
            "hasLinkTo",
            f"{BIBLIO_IRI}#Person",
            GuiElement.SEARCHBOX,
        ),
        (
            _prop(properties.link_to_class_with_file),
            "hasRepresentation",
            f"{KNORA}Representation",
            GuiElement.SEARCHBOX,
        ),
    ],
)
def test_each_kind_of_property(prop: Property, knora_super: str, object_type: str, gui_element: GuiElement) -> None:
    parsed = to_parsed.parsed_property(prop, IRIS)
    assert (parsed.supers, str(parsed.object), parsed.gui_element) == (
        [f"{KNORA}{knora_super}"],
        str(object_type),
        gui_element,
    )


def test_controlled_vocabulary_property_with_subject_and_project_super() -> None:
    prop = properties.controlled_vocabulary(
        data_model="biblio",
        name="hasGenre",
        labels=LABELS,
        controlled_vocabulary=ControlledVocabularyRef(name="genres"),
        subject_class=BIBLIO.cls("Book"),
        project_super_properties=[BIBLIO.prop("hasCategory")],
    )
    assert to_parsed.parsed_property(prop, IRIS) == ParsedProperty(
        name=f"{BIBLIO_IRI}#hasGenre",
        labels={"en": "Label", "de": "Bezeichnung"},
        comments=None,
        supers=[f"{BIBLIO_IRI}#hasCategory"],
        object=KnoraObjectType.LIST,
        subject=f"{BIBLIO_IRI}#Book",
        gui_element=GuiElement.LIST,
        node_name="genres",
        onto_iri=BIBLIO_IRI,
    )


def test_ontologies_group_the_items_by_data_model() -> None:
    book = classes.plain(
        data_model="biblio", name="Book", labels=LABELS, cardinalities=[cardinalities.one(BIBLIO.prop("title"))]
    )
    person = classes.plain(data_model="persons", name="Person", labels=LABELS)
    title = properties.text_one_line(data_model="biblio", name="title", labels=LABELS)
    result = to_parsed.ontologies(
        data_models=[
            data_models.data_model(name="biblio", label="Bibliography", comment="Books"),
            data_models.data_model(name="persons", label="Persons"),
        ],
        classes=[book, person],
        properties=[title],
        iris=IRIS,
    )
    assert [(o.name, o.label, o.comment) for o in result] == [
        ("biblio", "Bibliography", "Books"),
        ("persons", "Persons", None),
    ]
    assert [c.name for c in result[0].classes] == [f"{BIBLIO_IRI}#Book"]
    assert [p.name for p in result[0].properties] == [f"{BIBLIO_IRI}#title"]
    assert [c.class_iri for c in result[0].cardinalities] == [f"{BIBLIO_IRI}#Book"]
    assert [c.name for c in result[1].classes] == ["http://api.dasch.swiss/ontology/0854/persons/v2#Person"]


def test_permissions_of_a_public_project() -> None:
    private_class = classes.plain(data_model="biblio", name="Diary", labels=LABELS, visibility=Visibility.PRIVATE)
    photo = classes.image(data_model="biblio", name="Photo", labels=LABELS, file_visibility=FileVisibility.LIMITED_VIEW)
    film = classes.video(data_model="biblio", name="Film", labels=LABELS, file_visibility=FileVisibility.LIMITED_VIEW)
    private_prop = properties.text_one_line(
        data_model="biblio", name="secret", labels=LABELS, visibility=Visibility.PRIVATE
    )
    result = to_parsed.permissions(None, [private_class, photo, film], [private_prop], IRIS)
    assert result.default_permissions == DefaultPermissions.PUBLIC
    assert result.overrule_private == [f"{BIBLIO_IRI}#Diary", f"{BIBLIO_IRI}#secret"]
    assert result.overrule_limited_view == LimitedViewClasses(
        still_image={f"{BIBLIO_IRI}#Photo"}, moving_image={f"{BIBLIO_IRI}#Film"}, audio=set()
    )


def test_permissions_of_a_private_project_without_overrules() -> None:
    settings = project_permissions.settings(visibility=Visibility.PRIVATE)
    result = to_parsed.permissions(settings, [], [], IRIS)
    assert result.default_permissions == DefaultPermissions.PRIVATE
    assert result.overrule_private is None
    assert result.overrule_limited_view == GlobalLimitedViewPermission.NONE


def test_cardinalities_by_data_model_skip_the_classes_without_cardinalities() -> None:
    book = classes.plain(
        data_model="biblio", name="Book", labels=LABELS, cardinalities=[cardinalities.one(BIBLIO.prop("title"))]
    )
    person = classes.plain(
        data_model="persons", name="Person", labels=LABELS, cardinalities=[cardinalities.one(BIBLIO.prop("title"))]
    )
    plain = classes.plain(data_model="biblio", name="Note", labels=LABELS)
    result = to_parsed.cardinalities_by_data_model([book, person, plain], IRIS)
    assert [(o.name, [c.class_iri for c in o.cardinalities]) for o in result] == [
        ("biblio", [f"{BIBLIO_IRI}#Book"]),
        ("persons", ["http://api.dasch.swiss/ontology/0854/persons/v2#Person"]),
    ]


def test_permissions_of_private_classes_with_a_file() -> None:
    private = Visibility.PRIVATE
    items: list[ResourceClass] = [
        classes.image(data_model="biblio", name="Photo", labels=LABELS, visibility=private),
        classes.video(data_model="biblio", name="Film", labels=LABELS, visibility=private),
        classes.audio(data_model="biblio", name="Song", labels=LABELS, visibility=private),
        classes.document(data_model="biblio", name="Scan", labels=LABELS, visibility=private),
        classes.text(data_model="biblio", name="Transcript", labels=LABELS, visibility=private),
        classes.compressed_archive(data_model="biblio", name="Archive", labels=LABELS, visibility=private),
        classes.plain(data_model="biblio", name="Diary", labels=LABELS, visibility=private),
        classes.image(data_model="biblio", name="PublicPhoto", labels=LABELS),
    ]
    result = to_parsed.permissions(None, items, [], IRIS)
    assert result.private_file_values == {
        f"{BIBLIO_IRI}#Photo": f"{KNORA}hasStillImageFileValue",
        f"{BIBLIO_IRI}#Film": f"{KNORA}hasMovingImageFileValue",
        f"{BIBLIO_IRI}#Song": f"{KNORA}hasAudioFileValue",
        f"{BIBLIO_IRI}#Scan": f"{KNORA}hasDocumentFileValue",
        f"{BIBLIO_IRI}#Transcript": f"{KNORA}hasTextFileValue",
        f"{BIBLIO_IRI}#Archive": f"{KNORA}hasArchiveFileValue",
    }


def test_a_private_project_needs_no_file_value_overrules() -> None:
    photo = classes.image(data_model="biblio", name="Photo", labels=LABELS, visibility=Visibility.PRIVATE)
    settings = project_permissions.settings(visibility=Visibility.PRIVATE)
    assert to_parsed.permissions(settings, [photo], [], IRIS).private_file_values == {}


POSITION = properties.seqnum(
    data_model="biblio",
    name="position",
    labels=LABELS,
    external_mappings=[ExternalIri(iri="http://schema.org/position")],
)
IS_PART_OF_BOOK = properties.is_part_of(data_model="biblio", name="isPartOfBook", labels=LABELS)


def _page(part_of: PartOf) -> ImageClass:
    return classes.image(
        data_model="biblio",
        name="Page",
        labels=LABELS,
        cardinalities=[cardinalities.zero_or_one(BIBLIO.prop("title"))],
        part_of=part_of,
    )


class TestPartOf:
    def test_without_custom_properties_the_class_uses_the_ones_of_knora_api(self) -> None:
        page = _page(classes.part_of(target=BIBLIO.cls("Book")))
        assert to_parsed.class_cardinalities(page, IRIS).cards == [
            ParsedPropertyCardinality(propname=f"{BIBLIO_IRI}#title", cardinality=Cardinality.C_0_1, gui_order=0),
            ParsedPropertyCardinality(propname=f"{KNORA}isPartOf", cardinality=Cardinality.C_1, gui_order=1),
            ParsedPropertyCardinality(propname=f"{KNORA}seqnum", cardinality=Cardinality.C_1, gui_order=2),
        ]
        assert to_parsed.part_of_properties([page], IRIS) == []

    def test_custom_properties_give_their_cardinalities(self) -> None:
        page = _page(classes.part_of(target=BIBLIO.cls("Book"), is_part_of=IS_PART_OF_BOOK, seqnum=POSITION))
        assert to_parsed.class_cardinalities(page, IRIS).cards[1:] == [
            ParsedPropertyCardinality(propname=f"{BIBLIO_IRI}#isPartOfBook", cardinality=Cardinality.C_1, gui_order=1),
            ParsedPropertyCardinality(propname=f"{BIBLIO_IRI}#position", cardinality=Cardinality.C_1, gui_order=2),
        ]

    def test_the_custom_properties_are_sub_properties_of_knora_api(self) -> None:
        page = _page(classes.part_of(target=BIBLIO.cls("Book"), is_part_of=IS_PART_OF_BOOK, seqnum=POSITION))
        result = to_parsed.part_of_properties([page], IRIS)
        assert [(x.name, x.supers, str(x.object), x.gui_element, x.subject) for x in result] == [
            (f"{BIBLIO_IRI}#isPartOfBook", [f"{KNORA}isPartOf"], f"{BIBLIO_IRI}#Book", GuiElement.SEARCHBOX, None),
            (
                f"{BIBLIO_IRI}#position",
                [f"{KNORA}seqnum", "http://schema.org/position"],
                str(KnoraObjectType.INT),
                GuiElement.SPINBOX,
                None,
            ),
        ]

    def test_a_class_with_only_part_of_has_cardinalities(self) -> None:
        page = classes.image(
            data_model="biblio", name="Page", labels=LABELS, part_of=classes.part_of(target=BIBLIO.cls("Book"))
        )
        result = to_parsed.cardinalities_by_data_model([page], IRIS)
        assert [c.class_iri for o in result for c in o.cardinalities] == [f"{BIBLIO_IRI}#Page"]
