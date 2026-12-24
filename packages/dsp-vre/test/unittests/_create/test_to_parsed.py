from collections.abc import Callable
from typing import Any

import pytest

from dsp_vre._controlled_vocabularies import controlled_vocabularies
from dsp_vre._create import to_parsed
from dsp_vre._create.models.parsed_ontology import Cardinality
from dsp_vre._create.models.parsed_ontology import GuiElement
from dsp_vre._create.models.parsed_ontology import KnoraObjectType
from dsp_vre._create.models.parsed_ontology import ParsedClass
from dsp_vre._create.models.parsed_ontology import ParsedClassCardinalities
from dsp_vre._create.models.parsed_ontology import ParsedProperty
from dsp_vre._create.models.parsed_ontology import ParsedPropertyCardinality
from dsp_vre._create.models.parsed_project import LimitedViewClasses
from dsp_vre._create.models.parsed_project import ParsedGroup
from dsp_vre._create.models.parsed_project import ParsedGroupDescription
from dsp_vre._create.models.parsed_project import ParsedList
from dsp_vre._create.models.parsed_project import ParsedListNode
from dsp_vre._create.models.parsed_project import ParsedNodeInfo
from dsp_vre._create.models.project_iris import ProjectIris
from dsp_vre._data_model import cardinalities
from dsp_vre._data_model import classes
from dsp_vre._data_model import compound_objects
from dsp_vre._data_model import data_models
from dsp_vre._data_model import properties
from dsp_vre._data_model.models.classes import ImageClass
from dsp_vre._data_model.models.classes import PartOf
from dsp_vre._data_model.models.classes import ResourceClass
from dsp_vre._data_model.models.properties import Property
from dsp_vre._models.refs import ControlledVocabularyRef
from dsp_vre._models.refs import ExternalIri
from dsp_vre._models.texts import Comment
from dsp_vre._models.texts import Description
from dsp_vre._models.texts import Label
from dsp_vre._names import names
from dsp_vre._permissions import groups
from dsp_vre._permissions import restricted_view
from dsp_vre._permissions.models.project_permission_settings import RestrictedView
from dsp_vre._permissions.models.visibility import FileVisibility
from dsp_vre._permissions.models.visibility import Visibility
from dsp_vre._project import projects
from dsp_vre._project.models.legal_settings import License

SERVER = "https://api.dasch.swiss"
KNORA = "http://api.knora.org/ontology/knora-api/v2#"
BIBLIO_IRI = "http://api.dasch.swiss/ontology/0854/biblio/v2"
BIBLIO = names("biblio")
LABEL = Label(en="Label", de="Bezeichnung")
IRIS = ProjectIris(server=SERVER, shortcode="0854")


def test_iris_of_a_class_and_a_property() -> None:
    assert IRIS.data_model("biblio") == BIBLIO_IRI
    assert IRIS.name(BIBLIO.cls("Book")) == f"{BIBLIO_IRI}#Book"
    assert IRIS.name(BIBLIO.prop("title")) == f"{BIBLIO_IRI}#title"


def test_project_metadata() -> None:
    project = projects.project(
        shortcode="0854",
        shortname="daschland",
        longname="Daschland",
        description=Description(en="A project"),
        keywords=["art"],
    )
    result = to_parsed.project_metadata(project)
    assert (result.enabled_licenses, result.data_license, result.default_data_authorship) == ([], None, [])
    with_license = to_parsed.project_metadata(project, [License.BORIS])
    assert with_license.enabled_licenses == ["http://rdfh.ch/licenses/boris"]


@pytest.mark.parametrize("license_", list(License))
def test_each_license_has_an_iri(license_: License) -> None:
    assert to_parsed.license_iri(license_).startswith("http://rdfh.ch/licenses/")


def test_groups() -> None:
    group = groups.group(name="editors", description=Description(en="Editors"))
    assert to_parsed.groups([group]) == [
        ParsedGroup(name="editors", descriptions=[ParsedGroupDescription(lang="en", text="Editors")])
    ]


def test_controlled_vocabulary_with_nodes() -> None:
    vocabulary = controlled_vocabularies.controlled_vocabulary(
        name="colours",
        label=Label(en="Colours"),
        comment=Comment(en="All colours"),
        nodes=[
            controlled_vocabularies.node(
                name="warm",
                label=Label(en="Warm"),
                nodes=[controlled_vocabularies.node(name="red", label=Label(en="Red"))],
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
        (classes.plain_class, "Resource"),
        (classes.image_class, "StillImageRepresentation"),
        (classes.video_class, "MovingImageRepresentation"),
        (classes.audio_class, "AudioRepresentation"),
        (classes.document_class, "DocumentRepresentation"),
        (classes.text_class, "TextRepresentation"),
        (classes.compressed_archive_class, "ArchiveRepresentation"),
    ],
)
def test_each_kind_of_class_has_its_knora_super_class(factory: Callable[..., ResourceClass], knora_class: str) -> None:
    cls = factory(BIBLIO.cls("Book"), label=LABEL)
    assert to_parsed.parsed_class(cls, IRIS).supers == [f"{KNORA}{knora_class}"]


def test_class_with_project_super_classes_and_external_mappings() -> None:
    cls = classes.plain_class(
        BIBLIO.cls("Novel"),
        label=LABEL,
        comment=Comment(fr="Roman"),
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
    cls = classes.plain_class(
        BIBLIO.cls("Book"),
        label=LABEL,
        cardinalities=[
            cardinalities.one_cardinality(BIBLIO.prop("title")),
            cardinalities.zero_or_more_cardinality(BIBLIO.prop("note")),
        ],
    )
    assert to_parsed.class_cardinalities(cls, IRIS) == ParsedClassCardinalities(
        class_iri=f"{BIBLIO_IRI}#Book",
        cards=[
            ParsedPropertyCardinality(propname=f"{BIBLIO_IRI}#title", cardinality=Cardinality.C_1, gui_order=0),
            ParsedPropertyCardinality(propname=f"{BIBLIO_IRI}#note", cardinality=Cardinality.C_0_N, gui_order=1),
        ],
    )


def _prop(factory: Callable[..., Property], **kwargs: Any) -> Property:
    return factory(BIBLIO.prop("p"), label=LABEL, **kwargs)


@pytest.mark.parametrize(
    ("prop", "knora_super", "object_type", "gui_element"),
    [
        (_prop(properties.boolean_property), "hasValue", KnoraObjectType.BOOLEAN, GuiElement.CHECKBOX),
        (_prop(properties.color_property), "hasColor", KnoraObjectType.COLOR, GuiElement.COLORPICKER),
        (_prop(properties.comment_property), "hasComment", KnoraObjectType.TEXT, GuiElement.RICHTEXT),
        (_prop(properties.date_property), "hasValue", KnoraObjectType.DATE, GuiElement.DATE),
        (_prop(properties.decimal_property), "hasValue", KnoraObjectType.DECIMAL, GuiElement.SPINBOX),
        (_prop(properties.geolocation_property), "hasValue", KnoraObjectType.GEOLOCATION, GuiElement.GEOLOCATION),
        (_prop(properties.geoname_property), "hasValue", KnoraObjectType.GEONAME, GuiElement.GEONAMES),
        (_prop(properties.integer_property), "hasValue", KnoraObjectType.INT, GuiElement.SPINBOX),
        (
            _prop(properties.region_preview_property),
            "hasRegionPreview",
            KnoraObjectType.REGION_PREVIEW,
            GuiElement.REGION_PREVIEW,
        ),
        (_prop(properties.text_formatted_property), "hasValue", KnoraObjectType.TEXT, GuiElement.RICHTEXT),
        (_prop(properties.text_multi_line_property), "hasValue", KnoraObjectType.TEXT, GuiElement.TEXTAREA),
        (_prop(properties.text_one_line_property), "hasValue", KnoraObjectType.TEXT, GuiElement.SIMPLETEXT),
        (_prop(properties.time_property), "hasValue", KnoraObjectType.TIME, GuiElement.TIME_STAMP),
        (_prop(properties.uri_property), "hasValue", KnoraObjectType.URI, GuiElement.SIMPLETEXT),
        (_prop(properties.link_property), "hasLinkTo", f"{KNORA}Resource", GuiElement.SEARCHBOX),
        (
            _prop(properties.link_property, target_restriction=BIBLIO.cls("Person")),
            "hasLinkTo",
            f"{BIBLIO_IRI}#Person",
            GuiElement.SEARCHBOX,
        ),
        (
            _prop(properties.link_to_class_with_file_property),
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
    prop = properties.controlled_vocabulary_property(
        BIBLIO.prop("hasGenre"),
        label=LABEL,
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
    book = classes.plain_class(
        BIBLIO.cls("Book"), label=LABEL, cardinalities=[cardinalities.one_cardinality(BIBLIO.prop("title"))]
    )
    person = classes.plain_class(names("persons").cls("Person"), label=LABEL)
    title = properties.text_one_line_property(BIBLIO.prop("title"), label=LABEL)
    result = to_parsed.ontologies(
        data_models=[
            data_models.data_model(BIBLIO, label="Bibliography", comment="Books"),
            data_models.data_model(names("persons"), label="Persons"),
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


def test_overrules_of_private_items_and_limited_views() -> None:
    private_class = classes.plain_class(BIBLIO.cls("Diary"), label=LABEL, visibility=Visibility.PRIVATE)
    photo = classes.image_class(BIBLIO.cls("Photo"), label=LABEL, file_visibility=FileVisibility.LIMITED_VIEW)
    film = classes.video_class(BIBLIO.cls("Film"), label=LABEL, file_visibility=FileVisibility.LIMITED_VIEW)
    private_prop = properties.text_one_line_property(BIBLIO.prop("secret"), label=LABEL, visibility=Visibility.PRIVATE)
    result = to_parsed.overrules([private_class, photo, film], [private_prop], IRIS)
    assert result.overrule_private == [f"{BIBLIO_IRI}#Diary", f"{BIBLIO_IRI}#secret"]
    assert result.overrule_limited_view == LimitedViewClasses(
        still_image={f"{BIBLIO_IRI}#Photo"}, moving_image={f"{BIBLIO_IRI}#Film"}, audio=set()
    )


def test_cardinalities_by_data_model_skip_the_classes_without_cardinalities() -> None:
    book = classes.plain_class(
        BIBLIO.cls("Book"), label=LABEL, cardinalities=[cardinalities.one_cardinality(BIBLIO.prop("title"))]
    )
    person = classes.plain_class(
        names("persons").cls("Person"), label=LABEL, cardinalities=[cardinalities.one_cardinality(BIBLIO.prop("title"))]
    )
    plain = classes.plain_class(BIBLIO.cls("Note"), label=LABEL)
    result = to_parsed.cardinalities_by_data_model([book, person, plain], IRIS)
    assert [(o.name, [c.class_iri for c in o.cardinalities]) for o in result] == [
        ("biblio", [f"{BIBLIO_IRI}#Book"]),
        ("persons", ["http://api.dasch.swiss/ontology/0854/persons/v2#Person"]),
    ]


def test_overrules_of_private_classes_with_a_file() -> None:
    private = Visibility.PRIVATE
    items: list[ResourceClass] = [
        classes.image_class(BIBLIO.cls("Photo"), label=LABEL, visibility=private),
        classes.video_class(BIBLIO.cls("Film"), label=LABEL, visibility=private),
        classes.audio_class(BIBLIO.cls("Song"), label=LABEL, visibility=private),
        classes.document_class(BIBLIO.cls("Scan"), label=LABEL, visibility=private),
        classes.text_class(BIBLIO.cls("Transcript"), label=LABEL, visibility=private),
        classes.compressed_archive_class(BIBLIO.cls("Archive"), label=LABEL, visibility=private),
        classes.plain_class(BIBLIO.cls("Diary"), label=LABEL, visibility=private),
        classes.image_class(BIBLIO.cls("PublicPhoto"), label=LABEL),
    ]
    result = to_parsed.overrules(items, [], IRIS)
    assert result.private_file_values == {
        f"{BIBLIO_IRI}#Photo": f"{KNORA}hasStillImageFileValue",
        f"{BIBLIO_IRI}#Film": f"{KNORA}hasMovingImageFileValue",
        f"{BIBLIO_IRI}#Song": f"{KNORA}hasAudioFileValue",
        f"{BIBLIO_IRI}#Scan": f"{KNORA}hasDocumentFileValue",
        f"{BIBLIO_IRI}#Transcript": f"{KNORA}hasTextFileValue",
        f"{BIBLIO_IRI}#Archive": f"{KNORA}hasArchiveFileValue",
    }


POSITION = compound_objects.seqnum_property(
    BIBLIO.prop("position"),
    label=LABEL,
    external_mappings=[ExternalIri(iri="http://schema.org/position")],
)
IS_PART_OF_BOOK = compound_objects.is_part_of_property(BIBLIO.prop("isPartOfBook"), label=LABEL)


def _page(part_of: PartOf) -> ImageClass:
    return classes.image_class(
        BIBLIO.cls("Page"),
        label=LABEL,
        cardinalities=[cardinalities.zero_or_one_cardinality(BIBLIO.prop("title"))],
        part_of=part_of,
    )


class TestPartOf:
    def test_without_custom_properties_the_class_uses_the_ones_of_knora_api(self) -> None:
        page = _page(compound_objects.part_of(target=BIBLIO.cls("Book")))
        assert to_parsed.class_cardinalities(page, IRIS).cards == [
            ParsedPropertyCardinality(propname=f"{BIBLIO_IRI}#title", cardinality=Cardinality.C_0_1, gui_order=0),
            ParsedPropertyCardinality(propname=f"{KNORA}isPartOf", cardinality=Cardinality.C_1, gui_order=1),
            ParsedPropertyCardinality(propname=f"{KNORA}seqnum", cardinality=Cardinality.C_1, gui_order=2),
        ]
        assert to_parsed.part_of_properties([page], IRIS) == []

    def test_custom_properties_give_their_cardinalities(self) -> None:
        page = _page(compound_objects.part_of(target=BIBLIO.cls("Book"), is_part_of=IS_PART_OF_BOOK, seqnum=POSITION))
        assert to_parsed.class_cardinalities(page, IRIS).cards[1:] == [
            ParsedPropertyCardinality(propname=f"{BIBLIO_IRI}#isPartOfBook", cardinality=Cardinality.C_1, gui_order=1),
            ParsedPropertyCardinality(propname=f"{BIBLIO_IRI}#position", cardinality=Cardinality.C_1, gui_order=2),
        ]

    def test_the_custom_properties_are_sub_properties_of_knora_api(self) -> None:
        page = _page(compound_objects.part_of(target=BIBLIO.cls("Book"), is_part_of=IS_PART_OF_BOOK, seqnum=POSITION))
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
        page = classes.image_class(
            BIBLIO.cls("Page"), label=LABEL, part_of=compound_objects.part_of(target=BIBLIO.cls("Book"))
        )
        result = to_parsed.cardinalities_by_data_model([page], IRIS)
        assert [c.class_iri for o in result for c in o.cardinalities] == [f"{BIBLIO_IRI}#Page"]


@pytest.mark.parametrize(
    ("view", "payload"),
    [
        (restricted_view.restricted_percent(percent=50), {"size": "pct:50"}),
        (restricted_view.restricted_square(max_pixels=512), {"size": "!512,512"}),
        (restricted_view.watermark(), {"watermark": True}),
    ],
)
def test_restricted_view_payload(view: RestrictedView, payload: dict[str, Any]) -> None:
    assert to_parsed.restricted_view_payload(view) == payload
