"""Translates the public dataclasses into the models of the server code."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import asdict

from dsp_vre._constants import KNORA_API_PREFIX
from dsp_vre._constants import LICENSE_PREFIX
from dsp_vre._create.models.parsed_ontology import Cardinality
from dsp_vre._create.models.parsed_ontology import GuiElement
from dsp_vre._create.models.parsed_ontology import KnoraObjectType
from dsp_vre._create.models.parsed_ontology import ParsedClass
from dsp_vre._create.models.parsed_ontology import ParsedOntology
from dsp_vre._create.models.parsed_ontology import ParsedProperty
from dsp_vre._create.models.parsed_ontology import ParsedPropertyCardinality
from dsp_vre._create.models.parsed_project import ParsedGroup
from dsp_vre._create.models.parsed_project import ParsedGroupDescription
from dsp_vre._create.models.parsed_project import ParsedProjectMetadata
from dsp_vre._create.models.project_iris import ProjectIris
from dsp_vre._data_model.models.cardinality import CardinalityNumber
from dsp_vre._data_model.models.classes import AudioClass
from dsp_vre._data_model.models.classes import CompressedArchiveClass
from dsp_vre._data_model.models.classes import DocumentClass
from dsp_vre._data_model.models.classes import ImageClass
from dsp_vre._data_model.models.classes import PlainClass
from dsp_vre._data_model.models.classes import TextClass
from dsp_vre._data_model.models.classes import VideoClass
from dsp_vre._data_model.models.data_model import DataModel
from dsp_vre._data_model.models.definitions import CardinalityDefinition
from dsp_vre._data_model.models.definitions import ClassDefinition
from dsp_vre._data_model.models.definitions import PropertyDefinition
from dsp_vre._data_model.models.properties import BooleanProperty
from dsp_vre._data_model.models.properties import ColorProperty
from dsp_vre._data_model.models.properties import CommentProperty
from dsp_vre._data_model.models.properties import ControlledVocabularyProperty
from dsp_vre._data_model.models.properties import DateProperty
from dsp_vre._data_model.models.properties import DecimalProperty
from dsp_vre._data_model.models.properties import GeolocationProperty
from dsp_vre._data_model.models.properties import GeonameProperty
from dsp_vre._data_model.models.properties import IntegerProperty
from dsp_vre._data_model.models.properties import IsPartOfProperty
from dsp_vre._data_model.models.properties import LinkProperty
from dsp_vre._data_model.models.properties import LinkToClassWithFileProperty
from dsp_vre._data_model.models.properties import RegionPreviewProperty
from dsp_vre._data_model.models.properties import SeqnumProperty
from dsp_vre._data_model.models.properties import TextFormattedProperty
from dsp_vre._data_model.models.properties import TextMultiLineProperty
from dsp_vre._data_model.models.properties import TextOneLineProperty
from dsp_vre._data_model.models.properties import TimeProperty
from dsp_vre._data_model.models.properties import UriProperty
from dsp_vre._models.texts import Comment
from dsp_vre._models.texts import Description
from dsp_vre._models.texts import Label
from dsp_vre._permissions.models.users import Group
from dsp_vre._project.models.legal_settings import License
from dsp_vre._project.models.project import Project

_LICENSE_SLUGS = {
    License.CC_BY_4_0: "cc-by-4.0",
    License.CC_BY_SA_4_0: "cc-by-sa-4.0",
    License.CC_BY_NC_4_0: "cc-by-nc-4.0",
    License.CC_BY_NC_SA_4_0: "cc-by-nc-sa-4.0",
    License.CC_BY_ND_4_0: "cc-by-nd-4.0",
    License.CC_BY_NC_ND_4_0: "cc-by-nc-nd-4.0",
    License.CC_0_1_0: "cc-0-1.0",
    License.CC_PDM_1_0: "cc-pdm-1.0",
    License.AI_GENERATED: "ai-generated",
    License.UNKNOWN: "unknown",
    License.PUBLIC_DOMAIN: "public-domain",
    License.BORIS: "boris",
    License.OPEN_LICENCE_2_0: "open-licence-2.0",
    License.NOC_NC_1_0: "noc-nc-1.0",
}

_KNORA_CLASSES: dict[type, str] = {
    AudioClass: "AudioRepresentation",
    CompressedArchiveClass: "ArchiveRepresentation",
    DocumentClass: "DocumentRepresentation",
    ImageClass: "StillImageRepresentation",
    PlainClass: "Resource",
    TextClass: "TextRepresentation",
    VideoClass: "MovingImageRepresentation",
}

_VALUE_PROPERTIES: dict[type, tuple[str, KnoraObjectType, GuiElement]] = {
    BooleanProperty: ("hasValue", KnoraObjectType.BOOLEAN, GuiElement.CHECKBOX),
    ColorProperty: ("hasColor", KnoraObjectType.COLOR, GuiElement.COLORPICKER),
    CommentProperty: ("hasComment", KnoraObjectType.TEXT, GuiElement.RICHTEXT),
    ControlledVocabularyProperty: ("hasValue", KnoraObjectType.LIST, GuiElement.LIST),
    DateProperty: ("hasValue", KnoraObjectType.DATE, GuiElement.DATE),
    DecimalProperty: ("hasValue", KnoraObjectType.DECIMAL, GuiElement.SPINBOX),
    GeolocationProperty: ("hasValue", KnoraObjectType.GEOLOCATION, GuiElement.GEOLOCATION),
    GeonameProperty: ("hasValue", KnoraObjectType.GEONAME, GuiElement.GEONAMES),
    IntegerProperty: ("hasValue", KnoraObjectType.INT, GuiElement.SPINBOX),
    RegionPreviewProperty: ("hasRegionPreview", KnoraObjectType.REGION_PREVIEW, GuiElement.REGION_PREVIEW),
    SeqnumProperty: ("seqnum", KnoraObjectType.INT, GuiElement.SPINBOX),
    TextFormattedProperty: ("hasValue", KnoraObjectType.TEXT, GuiElement.RICHTEXT),
    TextMultiLineProperty: ("hasValue", KnoraObjectType.TEXT, GuiElement.TEXTAREA),
    TextOneLineProperty: ("hasValue", KnoraObjectType.TEXT, GuiElement.SIMPLETEXT),
    TimeProperty: ("hasValue", KnoraObjectType.TIME, GuiElement.TIME_STAMP),
    UriProperty: ("hasValue", KnoraObjectType.URI, GuiElement.SIMPLETEXT),
}

# the super-property, and the object of a link without a target
_LINK_PROPERTIES: dict[type, tuple[str, str]] = {
    IsPartOfProperty: ("isPartOf", "Resource"),
    LinkProperty: ("hasLinkTo", "Resource"),
    LinkToClassWithFileProperty: ("hasRepresentation", "Representation"),
}

_CARDINALITIES = {
    CardinalityNumber.ZERO_OR_ONE: Cardinality.C_0_1,
    CardinalityNumber.ONE: Cardinality.C_1,
    CardinalityNumber.ZERO_OR_MORE: Cardinality.C_0_N,
    CardinalityNumber.ONE_OR_MORE: Cardinality.C_1_N,
}


def license_iri(license_: License) -> str:
    return f"{LICENSE_PREFIX}{_LICENSE_SLUGS[license_]}"


def project_metadata(project: Project, enabled_media_licenses: Sequence[License] = ()) -> ParsedProjectMetadata:
    """Without licenses, the server enables the licenses that it recommends."""
    return ParsedProjectMetadata(
        shortcode=project.shortcode,
        shortname=project.shortname,
        longname=project.longname,
        descriptions=_texts(project.description),
        keywords=list(project.keywords),
        enabled_licenses=[license_iri(x) for x in enabled_media_licenses],
        data_license=None,
        data_copyright_holder=None,
        default_data_authorship=[],
    )


def groups(items: Sequence[Group]) -> list[ParsedGroup]:
    return [
        ParsedGroup(
            name=x.name,
            descriptions=[ParsedGroupDescription(lang=k, text=v) for k, v in _texts(x.description).items()],
        )
        for x in items
    ]


def parsed_data_model(model: DataModel) -> ParsedOntology:
    """The data model alone. The classes, the properties and the cardinalities each have their own write."""
    return ParsedOntology(
        name=model.name, label=model.label, comment=model.comment, classes=[], properties=[], cardinalities=[]
    )


def parsed_class(cls: ClassDefinition, iris: ProjectIris) -> ParsedClass:
    project_supers = [iris.name(x) for x in cls.project_super_classes]
    knora_supers = [] if project_supers else [f"{KNORA_API_PREFIX}{_KNORA_CLASSES[cls.kind]}"]
    return ParsedClass(
        name=iris.name(cls.name),
        labels=_texts(cls.label),
        comments=_texts(cls.comment) or None,
        supers=knora_supers + project_supers + [x.iri for x in cls.external_mappings],
        onto_iri=iris.data_model(cls.data_model),
    )


def parsed_cardinality(
    cardinality: CardinalityDefinition, iris: ProjectIris, *, position: int
) -> ParsedPropertyCardinality:
    return ParsedPropertyCardinality(
        propname=iris.name(cardinality.property_name),
        cardinality=_CARDINALITIES[cardinality.number],
        gui_order=position,
    )


def parsed_property(prop: PropertyDefinition, iris: ProjectIris) -> ParsedProperty:
    knora_super, object_type, gui_element = _knora_super_object_and_gui(prop, iris)
    project_supers = [iris.name(x) for x in prop.project_super_properties]
    knora_supers = [] if project_supers else [f"{KNORA_API_PREFIX}{knora_super}"]
    return ParsedProperty(
        name=iris.name(prop.name),
        labels=_texts(prop.label),
        comments=_texts(prop.comment) or None,
        supers=knora_supers + project_supers + [x.iri for x in prop.external_mappings],
        object=object_type,
        subject=None if prop.subject_class is None else iris.name(prop.subject_class),
        gui_element=gui_element,
        node_name=prop.controlled_vocabulary,
        onto_iri=iris.data_model(prop.data_model),
    )


def _knora_super_object_and_gui(
    prop: PropertyDefinition, iris: ProjectIris
) -> tuple[str, KnoraObjectType | str, GuiElement]:
    if prop.kind not in _LINK_PROPERTIES:
        return _VALUE_PROPERTIES[prop.kind]
    knora_super, knora_class = _LINK_PROPERTIES[prop.kind]
    target = f"{KNORA_API_PREFIX}{knora_class}" if prop.target is None else iris.name(prop.target)
    return knora_super, target, GuiElement.SEARCHBOX


def _texts(texts: Label | Comment | Description | None) -> dict[str, str]:
    """The texts by language code. A language without text is not in the result."""
    if texts is None:
        return {}
    return {language: text for language, text in asdict(texts).items() if text is not None}
