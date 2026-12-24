from collections.abc import Callable
from typing import Any

import pytest

from dsp_vre._create import to_parsed
from dsp_vre._create.models.parsed_ontology import Cardinality
from dsp_vre._create.models.parsed_ontology import GuiElement
from dsp_vre._create.models.parsed_ontology import KnoraObjectType
from dsp_vre._create.models.parsed_ontology import ParsedClass
from dsp_vre._create.models.parsed_ontology import ParsedOntology
from dsp_vre._create.models.parsed_ontology import ParsedProperty
from dsp_vre._create.models.parsed_ontology import ParsedPropertyCardinality
from dsp_vre._create.models.parsed_project import ParsedGroup
from dsp_vre._create.models.parsed_project import ParsedGroupDescription
from dsp_vre._create.models.project_iris import ProjectIris
from dsp_vre._data_model import cardinalities
from dsp_vre._data_model import classes
from dsp_vre._data_model import compound_objects
from dsp_vre._data_model import data_models
from dsp_vre._data_model import properties
from dsp_vre._data_model.models.cardinality import Cardinality as PublicCardinality
from dsp_vre._data_model.models.classes import ResourceClass
from dsp_vre._data_model.models.definitions import CardinalityDefinition
from dsp_vre._data_model.models.definitions import ClassDefinition
from dsp_vre._data_model.models.definitions import PropertyDefinition
from dsp_vre._data_model.models.properties import Property
from dsp_vre._models.refs import ControlledVocabularyRef
from dsp_vre._models.refs import ExternalIri
from dsp_vre._models.texts import Comment
from dsp_vre._models.texts import Description
from dsp_vre._models.texts import Label
from dsp_vre._names import names
from dsp_vre._part_of import part_of_cardinalities
from dsp_vre._permissions import groups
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
    assert to_parsed.parsed_class(ClassDefinition.from_class(cls), IRIS).supers == [f"{KNORA}{knora_class}"]


def test_class_with_project_super_classes_and_external_mappings() -> None:
    cls = classes.plain_class(
        BIBLIO.cls("Novel"),
        label=LABEL,
        comment=Comment(fr="Roman"),
        project_super_classes=[BIBLIO.cls("Book")],
        external_mappings=[ExternalIri(iri="http://www.cidoc-crm.org/cidoc-crm/E22")],
    )
    assert to_parsed.parsed_class(ClassDefinition.from_class(cls), IRIS) == ParsedClass(
        name=f"{BIBLIO_IRI}#Novel",
        labels={"en": "Label", "de": "Bezeichnung"},
        comments={"fr": "Roman"},
        supers=[f"{BIBLIO_IRI}#Book", "http://www.cidoc-crm.org/cidoc-crm/E22"],
        onto_iri=BIBLIO_IRI,
    )


@pytest.mark.parametrize(
    ("factory", "expected"),
    [
        (cardinalities.zero_or_one_cardinality, Cardinality.C_0_1),
        (cardinalities.one_cardinality, Cardinality.C_1),
        (cardinalities.zero_or_more_cardinality, Cardinality.C_0_N),
        (cardinalities.one_or_more_cardinality, Cardinality.C_1_N),
    ],
)
def test_each_number_of_a_cardinality(factory: Callable[..., PublicCardinality], expected: Cardinality) -> None:
    definition = CardinalityDefinition.from_cardinality(factory(BIBLIO.prop("title")), class_name=BIBLIO.cls("Book"))
    assert to_parsed.parsed_cardinality(definition, IRIS, position=3) == ParsedPropertyCardinality(
        propname=f"{BIBLIO_IRI}#title", cardinality=expected, gui_order=3
    )


def test_a_cardinality_of_a_built_in_property() -> None:
    page = classes.image_class(
        BIBLIO.cls("Page"), label=LABEL, part_of=compound_objects.part_of(target=BIBLIO.cls("Book"))
    )
    definitions = [CardinalityDefinition.from_cardinality(x, class_name=page.name) for x in part_of_cardinalities(page)]
    parsed = [to_parsed.parsed_cardinality(x, IRIS, position=0) for x in definitions]
    assert parsed == [
        ParsedPropertyCardinality(propname=f"{KNORA}isPartOf", cardinality=Cardinality.C_1, gui_order=0),
        ParsedPropertyCardinality(propname=f"{KNORA}seqnum", cardinality=Cardinality.C_1, gui_order=0),
    ]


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
    parsed = to_parsed.parsed_property(PropertyDefinition.from_property(prop), IRIS)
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
    assert to_parsed.parsed_property(PropertyDefinition.from_property(prop), IRIS) == ParsedProperty(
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


def test_a_data_model_has_no_items() -> None:
    model = data_models.data_model(BIBLIO, label="Bibliography", comment="Books")
    assert to_parsed.parsed_data_model(model) == ParsedOntology(
        name="biblio", label="Bibliography", comment="Books", classes=[], properties=[], cardinalities=[]
    )


def test_a_custom_is_part_of_is_a_link_to_its_target() -> None:
    prop = compound_objects.is_part_of_property(BIBLIO.prop("isPartOfBook"), label=LABEL)
    definition = PropertyDefinition.from_part_property(prop, target=BIBLIO.cls("Book"))
    parsed = to_parsed.parsed_property(definition, IRIS)
    assert (parsed.supers, parsed.object, parsed.gui_element) == (
        [f"{KNORA}isPartOf"],
        f"{BIBLIO_IRI}#Book",
        GuiElement.SEARCHBOX,
    )


def test_a_custom_seqnum_is_a_number() -> None:
    prop = compound_objects.seqnum_property(
        BIBLIO.prop("position"), label=LABEL, external_mappings=[ExternalIri(iri="http://schema.org/position")]
    )
    parsed = to_parsed.parsed_property(PropertyDefinition.from_part_property(prop), IRIS)
    assert (parsed.supers, parsed.object, parsed.gui_element) == (
        [f"{KNORA}seqnum", "http://schema.org/position"],
        KnoraObjectType.INT,
        GuiElement.SPINBOX,
    )
