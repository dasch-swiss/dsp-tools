"""Translates the public dataclasses into the models of the server code."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import asdict
from dataclasses import dataclass

from dsp_vre._create._iris import make_dsp_ontology_prefix
from dsp_vre._create._rdf import KNORA_API_HAS_ARCHIVE_FILE_VALUE
from dsp_vre._create._rdf import KNORA_API_HAS_AUDIO_FILE_VALUE
from dsp_vre._create._rdf import KNORA_API_HAS_DOCUMENT_FILE_VALUE
from dsp_vre._create._rdf import KNORA_API_HAS_MOVING_IMAGE_FILE_VALUE
from dsp_vre._create._rdf import KNORA_API_HAS_STILL_IMAGE_FILE_VALUE
from dsp_vre._create._rdf import KNORA_API_HAS_TEXT_FILE_VALUE
from dsp_vre._create._rdf import KNORA_API_PREFIX
from dsp_vre._create.models.parsed_ontology import Cardinality
from dsp_vre._create.models.parsed_ontology import GuiElement
from dsp_vre._create.models.parsed_ontology import KnoraObjectType
from dsp_vre._create.models.parsed_ontology import ParsedClass
from dsp_vre._create.models.parsed_ontology import ParsedClassCardinalities
from dsp_vre._create.models.parsed_ontology import ParsedOntology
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
from dsp_vre._create.models.parsed_project import ParsedPermissions
from dsp_vre._create.models.parsed_project import ParsedProjectMetadata
from dsp_vre._create.models.parsed_project import ParsedUser
from dsp_vre._create.models.parsed_project import ParsedUserMemberShipInfo
from dsp_vre._part_of import custom_properties
from dsp_vre._part_of import is_part_of_targets
from dsp_vre.controlled_vocabularies.models.controlled_vocabulary import ControlledVocabulary
from dsp_vre.controlled_vocabularies.models.controlled_vocabulary import ControlledVocabularyNode
from dsp_vre.data_model.models.cardinality import CardinalityNumber
from dsp_vre.data_model.models.classes import AudioClass
from dsp_vre.data_model.models.classes import CompressedArchiveClass
from dsp_vre.data_model.models.classes import DocumentClass
from dsp_vre.data_model.models.classes import ImageClass
from dsp_vre.data_model.models.classes import PlainClass
from dsp_vre.data_model.models.classes import ResourceClass
from dsp_vre.data_model.models.classes import TextClass
from dsp_vre.data_model.models.classes import VideoClass
from dsp_vre.data_model.models.data_model import DataModel
from dsp_vre.data_model.models.properties import BooleanProperty
from dsp_vre.data_model.models.properties import ColorProperty
from dsp_vre.data_model.models.properties import CommentProperty
from dsp_vre.data_model.models.properties import ControlledVocabularyProperty
from dsp_vre.data_model.models.properties import DateProperty
from dsp_vre.data_model.models.properties import DecimalProperty
from dsp_vre.data_model.models.properties import GeolocationProperty
from dsp_vre.data_model.models.properties import GeonameProperty
from dsp_vre.data_model.models.properties import IntegerProperty
from dsp_vre.data_model.models.properties import IsPartOfProperty
from dsp_vre.data_model.models.properties import LinkProperty
from dsp_vre.data_model.models.properties import LinkToClassWithFileProperty
from dsp_vre.data_model.models.properties import Property
from dsp_vre.data_model.models.properties import RegionPreviewProperty
from dsp_vre.data_model.models.properties import SeqnumProperty
from dsp_vre.data_model.models.properties import TextFormattedProperty
from dsp_vre.data_model.models.properties import TextMultiLineProperty
from dsp_vre.data_model.models.properties import TextOneLineProperty
from dsp_vre.data_model.models.properties import TimeProperty
from dsp_vre.data_model.models.properties import UriProperty
from dsp_vre.models.names import ClassName
from dsp_vre.models.names import PropertyName
from dsp_vre.models.texts import Comments
from dsp_vre.models.texts import Descriptions
from dsp_vre.models.texts import Labels
from dsp_vre.permissions.models.project_permission_settings import ProjectPermissionSettings
from dsp_vre.permissions.models.users import Group
from dsp_vre.permissions.models.users import ProjectMembership
from dsp_vre.permissions.models.users import ProjectRole
from dsp_vre.permissions.models.users import User
from dsp_vre.permissions.models.visibility import FileVisibility
from dsp_vre.permissions.models.visibility import Visibility
from dsp_vre.project.models.legal_settings import License
from dsp_vre.project.models.legal_settings import ProjectLegalSettings
from dsp_vre.project.models.project import Project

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
    TextFormattedProperty: ("hasValue", KnoraObjectType.TEXT, GuiElement.RICHTEXT),
    TextMultiLineProperty: ("hasValue", KnoraObjectType.TEXT, GuiElement.TEXTAREA),
    TextOneLineProperty: ("hasValue", KnoraObjectType.TEXT, GuiElement.SIMPLETEXT),
    TimeProperty: ("hasValue", KnoraObjectType.TIME, GuiElement.TIME_STAMP),
    UriProperty: ("hasValue", KnoraObjectType.URI, GuiElement.SIMPLETEXT),
}

_CARDINALITIES = {
    CardinalityNumber.ZERO_OR_ONE: Cardinality.C_0_1,
    CardinalityNumber.ONE: Cardinality.C_1,
    CardinalityNumber.ZERO_OR_MORE: Cardinality.C_0_N,
    CardinalityNumber.ONE_OR_MORE: Cardinality.C_1_N,
}


@dataclass(frozen=True, kw_only=True)
class ProjectIris:
    """Builds the IRIs of the data models of one project on one server."""

    server: str
    shortcode: str

    def data_model(self, data_model: str) -> str:
        return self._prefix(data_model).rstrip("#")

    def name(self, name: ClassName | PropertyName) -> str:
        return f"{self._prefix(name.data_model)}{name.name}"

    def _prefix(self, data_model: str) -> str:
        return make_dsp_ontology_prefix(self.server, self.shortcode, data_model)


def license_iri(license_: License) -> str:
    return f"http://rdfh.ch/licenses/{_LICENSE_SLUGS[license_]}"


def project_metadata(project: Project, legal: ProjectLegalSettings | None) -> ParsedProjectMetadata:
    legal = legal or ProjectLegalSettings()
    return ParsedProjectMetadata(
        shortcode=project.shortcode,
        shortname=project.shortname,
        longname=project.longname,
        descriptions=_texts(project.descriptions),
        keywords=list(project.keywords),
        enabled_licenses=[license_iri(x) for x in legal.enabled_licenses],
        data_license=None if legal.data_license is None else license_iri(legal.data_license),
        data_copyright_holder=legal.data_copyright_holder,
        default_data_authorship=list(legal.default_data_authorship),
    )


def users(items: Sequence[User]) -> list[ParsedUser]:
    return [
        ParsedUser(
            username=x.username,
            email=x.email,
            given_name=x.given_name,
            family_name=x.family_name,
            password=x.password,
            lang=x.language.name.lower(),
        )
        for x in items
    ]


def groups(items: Sequence[Group]) -> list[ParsedGroup]:
    return [
        ParsedGroup(
            name=x.name,
            descriptions=[ParsedGroupDescription(lang=k, text=v) for k, v in _texts(x.descriptions).items()],
        )
        for x in items
    ]


def memberships(items: Sequence[ProjectMembership]) -> list[ParsedUserMemberShipInfo]:
    return [
        ParsedUserMemberShipInfo(username=x.username, is_admin=x.role == ProjectRole.ADMIN, groups=list(x.groups))
        for x in items
    ]


def lists(items: Sequence[ControlledVocabulary]) -> list[ParsedList]:
    return [ParsedList(list_info=_node_info(x.name, x.labels, x.comments), children=_nodes(x.nodes)) for x in items]


def ontologies(
    *,
    data_models: Sequence[DataModel],
    classes: Sequence[ResourceClass],
    properties: Sequence[Property],
    iris: ProjectIris,
) -> list[ParsedOntology]:
    return [
        ParsedOntology(
            name=model.name,
            label=model.label,
            comment=model.comment,
            classes=[parsed_class(x, iris) for x in classes if x.name.data_model == model.name],
            properties=[parsed_property(x, iris) for x in properties if x.name.data_model == model.name],
            cardinalities=[
                class_cardinalities(x, iris)
                for x in classes
                if x.name.data_model == model.name and has_cardinalities(x)
            ],
        )
        for model in data_models
    ]


def cardinalities_by_data_model(classes: Sequence[ResourceClass], iris: ProjectIris) -> list[ParsedOntology]:
    """
    The cardinalities of the classes, one ontology for each data model.
    The data model can be on the server only. `add_all_cardinalities` reads only the name and the cardinalities.
    """
    data_models = list(dict.fromkeys(x.name.data_model for x in classes if has_cardinalities(x)))
    return [
        ParsedOntology(
            name=model,
            label=model,
            comment=None,
            classes=[],
            properties=[],
            cardinalities=[
                class_cardinalities(x, iris) for x in classes if x.name.data_model == model and has_cardinalities(x)
            ],
        )
        for model in data_models
    ]


def parsed_class(cls: ResourceClass, iris: ProjectIris) -> ParsedClass:
    project_supers = [iris.name(x) for x in cls.project_super_classes]
    knora_supers = [] if project_supers else [f"{KNORA_API_PREFIX}{_KNORA_CLASSES[type(cls)]}"]
    return ParsedClass(
        name=iris.name(cls.name),
        labels=_texts(cls.labels),
        comments=_texts(cls.comments) or None,
        supers=knora_supers + project_supers + [x.iri for x in cls.external_mappings],
        onto_iri=iris.data_model(cls.name.data_model),
    )


def has_cardinalities(cls: ResourceClass) -> bool:
    """A part of a compound object has the cardinalities of `part_of`, also without its own cardinalities."""
    return bool(cls.cardinalities) or (isinstance(cls, ImageClass) and cls.part_of is not None)


def class_cardinalities(cls: ResourceClass, iris: ProjectIris) -> ParsedClassCardinalities:
    """The order of the cardinalities is the GUI order. The ones of `part_of` come last."""
    own = [(iris.name(x.property_name), _CARDINALITIES[x.cardinality]) for x in cls.cardinalities]
    return ParsedClassCardinalities(
        class_iri=iris.name(cls.name),
        cards=[
            ParsedPropertyCardinality(propname=prop, cardinality=cardinality, gui_order=position)
            for position, (prop, cardinality) in enumerate(own + _part_of_cardinalities(cls, iris))
        ],
    )


def _part_of_cardinalities(cls: ResourceClass, iris: ProjectIris) -> list[tuple[str, Cardinality]]:
    """The cardinality of the properties of `part_of` is always `ONE`."""
    if not isinstance(cls, ImageClass) or cls.part_of is None:
        return []
    is_part_of, seqnum = cls.part_of.is_part_of, cls.part_of.seqnum
    return [
        (f"{KNORA_API_PREFIX}isPartOf" if is_part_of is None else iris.name(is_part_of.name), Cardinality.C_1),
        (f"{KNORA_API_PREFIX}seqnum" if seqnum is None else iris.name(seqnum.name), Cardinality.C_1),
    ]


def part_of_properties(classes: Sequence[ResourceClass], iris: ProjectIris) -> list[ParsedProperty]:
    """The custom properties of `part_of`. The object of a custom `is_part_of` is its target."""
    targets = is_part_of_targets(classes)
    return [_parsed_part_property(x, targets, iris) for x in custom_properties(classes)]


def _parsed_part_property(
    prop: IsPartOfProperty | SeqnumProperty, targets: dict[IsPartOfProperty, tuple[ClassName, ...]], iris: ProjectIris
) -> ParsedProperty:
    if isinstance(prop, IsPartOfProperty):
        knora_super, object_type, gui_element = "isPartOf", iris.name(targets[prop][0]), GuiElement.SEARCHBOX
    else:
        knora_super, object_type, gui_element = "seqnum", KnoraObjectType.INT, GuiElement.SPINBOX
    return ParsedProperty(
        name=iris.name(prop.name),
        labels=_texts(prop.labels),
        comments=_texts(prop.comments) or None,
        supers=[f"{KNORA_API_PREFIX}{knora_super}", *(x.iri for x in prop.external_mappings)],
        object=object_type,
        subject=None,
        gui_element=gui_element,
        node_name=None,
        onto_iri=iris.data_model(prop.name.data_model),
    )


def parsed_property(prop: Property, iris: ProjectIris) -> ParsedProperty:
    knora_super, object_type, gui_element = _knora_super_object_and_gui(prop, iris)
    project_supers = [iris.name(x) for x in prop.project_super_properties]
    knora_supers = [] if project_supers else [f"{KNORA_API_PREFIX}{knora_super}"]
    return ParsedProperty(
        name=iris.name(prop.name),
        labels=_texts(prop.labels),
        comments=_texts(prop.comments) or None,
        supers=knora_supers + project_supers + [x.iri for x in prop.external_mappings],
        object=object_type,
        subject=None if prop.subject_class is None else iris.name(prop.subject_class),
        gui_element=gui_element,
        node_name=prop.controlled_vocabulary.name if isinstance(prop, ControlledVocabularyProperty) else None,
        onto_iri=iris.data_model(prop.name.data_model),
    )


def permissions(
    settings: ProjectPermissionSettings | None,
    classes: Sequence[ResourceClass],
    properties: Sequence[Property | IsPartOfProperty | SeqnumProperty],
    iris: ProjectIris,
) -> ParsedPermissions:
    is_private = settings is not None and settings.visibility == Visibility.PRIVATE
    private_items = [x for x in [*classes, *properties] if x.visibility == Visibility.PRIVATE]
    return ParsedPermissions(
        default_permissions=DefaultPermissions.PRIVATE if is_private else DefaultPermissions.PUBLIC,
        overrule_private=[iris.name(x.name) for x in private_items] or None,
        overrule_limited_view=_limited_view(classes, iris),
        private_file_values={} if is_private else _private_file_values(classes, iris),
    )


_FILE_VALUE_BY_CLASS: dict[type, str] = {
    ImageClass: KNORA_API_HAS_STILL_IMAGE_FILE_VALUE,
    VideoClass: KNORA_API_HAS_MOVING_IMAGE_FILE_VALUE,
    AudioClass: KNORA_API_HAS_AUDIO_FILE_VALUE,
    DocumentClass: KNORA_API_HAS_DOCUMENT_FILE_VALUE,
    TextClass: KNORA_API_HAS_TEXT_FILE_VALUE,
    CompressedArchiveClass: KNORA_API_HAS_ARCHIVE_FILE_VALUE,
}


def _private_file_values(classes: Sequence[ResourceClass], iris: ProjectIris) -> dict[str, str]:
    return {
        iris.name(x.name): _FILE_VALUE_BY_CLASS[type(x)]
        for x in classes
        if x.visibility == Visibility.PRIVATE and type(x) in _FILE_VALUE_BY_CLASS
    }


def _limited_view(
    classes: Sequence[ResourceClass], iris: ProjectIris
) -> LimitedViewClasses | GlobalLimitedViewPermission:
    def limited(kind: type) -> set[str]:
        return {
            iris.name(x.name)
            for x in classes
            if isinstance(x, kind) and getattr(x, "file_visibility", None) == FileVisibility.LIMITED_VIEW
        }

    selection = LimitedViewClasses(
        still_image=limited(ImageClass), moving_image=limited(VideoClass), audio=limited(AudioClass)
    )
    if selection.still_image or selection.moving_image or selection.audio:
        return selection
    return GlobalLimitedViewPermission.NONE


def _knora_super_object_and_gui(prop: Property, iris: ProjectIris) -> tuple[str, KnoraObjectType | str, GuiElement]:
    match prop:
        case LinkProperty():
            return "hasLinkTo", _link_target(prop.target_restriction, "Resource", iris), GuiElement.SEARCHBOX
        case LinkToClassWithFileProperty():
            return (
                "hasRepresentation",
                _link_target(prop.target_restriction, "Representation", iris),
                GuiElement.SEARCHBOX,
            )
        case _:
            return _VALUE_PROPERTIES[type(prop)]


def _link_target(target: ClassName | None, knora_class: str, iris: ProjectIris) -> str:
    return f"{KNORA_API_PREFIX}{knora_class}" if target is None else iris.name(target)


def _nodes(nodes: Sequence[ControlledVocabularyNode]) -> list[ParsedListNode]:
    return [ParsedListNode(node_info=_node_info(x.name, x.labels, x.comments), children=_nodes(x.nodes)) for x in nodes]


def _node_info(name: str, labels: Labels, comments: Comments | None) -> ParsedNodeInfo:
    return ParsedNodeInfo(name=name, labels=_texts(labels), comments=_texts(comments) or None)


def _texts(texts: Labels | Comments | Descriptions | None) -> dict[str, str]:
    """The texts by language code. A language without text is not in the result."""
    if texts is None:
        return {}
    return {language: text for language, text in asdict(texts).items() if text is not None}
