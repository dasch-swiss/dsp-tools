"""The data models with their classes, properties and cardinalities, and the names and references."""

from dsp_vre._data_model.cardinalities import one_cardinality
from dsp_vre._data_model.cardinalities import one_or_more_cardinality
from dsp_vre._data_model.cardinalities import zero_or_more_cardinality
from dsp_vre._data_model.cardinalities import zero_or_one_cardinality
from dsp_vre._data_model.classes import audio_class
from dsp_vre._data_model.classes import compressed_archive_class
from dsp_vre._data_model.classes import document_class
from dsp_vre._data_model.classes import image_class
from dsp_vre._data_model.classes import plain_class
from dsp_vre._data_model.classes import text_class
from dsp_vre._data_model.classes import video_class
from dsp_vre._data_model.compound_objects import is_part_of_property
from dsp_vre._data_model.compound_objects import part_of
from dsp_vre._data_model.compound_objects import seqnum_property
from dsp_vre._data_model.data_models import data_model
from dsp_vre._data_model.models.cardinality import Cardinality
from dsp_vre._data_model.models.cardinality import CardinalityNumber
from dsp_vre._data_model.models.classes import AudioClass
from dsp_vre._data_model.models.classes import CompressedArchiveClass
from dsp_vre._data_model.models.classes import DocumentClass
from dsp_vre._data_model.models.classes import ImageClass
from dsp_vre._data_model.models.classes import PartOf
from dsp_vre._data_model.models.classes import PlainClass
from dsp_vre._data_model.models.classes import ResourceClass
from dsp_vre._data_model.models.classes import TextClass
from dsp_vre._data_model.models.classes import VideoClass
from dsp_vre._data_model.models.data_model import DataModel
from dsp_vre._data_model.models.preview import DataModelPreview
from dsp_vre._data_model.models.problems import DataModelProblem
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
from dsp_vre._data_model.models.properties import Property
from dsp_vre._data_model.models.properties import RegionPreviewProperty
from dsp_vre._data_model.models.properties import SeqnumProperty
from dsp_vre._data_model.models.properties import TextFormattedProperty
from dsp_vre._data_model.models.properties import TextMultiLineProperty
from dsp_vre._data_model.models.properties import TextOneLineProperty
from dsp_vre._data_model.models.properties import TimeProperty
from dsp_vre._data_model.models.properties import UriProperty
from dsp_vre._data_model.operations import create_or_skip_data_model
from dsp_vre._data_model.operations import validate_data_model
from dsp_vre._data_model.properties import boolean_property
from dsp_vre._data_model.properties import color_property
from dsp_vre._data_model.properties import comment_property
from dsp_vre._data_model.properties import controlled_vocabulary_property
from dsp_vre._data_model.properties import date_property
from dsp_vre._data_model.properties import decimal_property
from dsp_vre._data_model.properties import geolocation_property
from dsp_vre._data_model.properties import geoname_property
from dsp_vre._data_model.properties import integer_property
from dsp_vre._data_model.properties import link_property
from dsp_vre._data_model.properties import link_to_class_with_file_property
from dsp_vre._data_model.properties import region_preview_property
from dsp_vre._data_model.properties import text_formatted_property
from dsp_vre._data_model.properties import text_multi_line_property
from dsp_vre._data_model.properties import text_one_line_property
from dsp_vre._data_model.properties import time_property
from dsp_vre._data_model.properties import uri_property
from dsp_vre._models.names import ClassName
from dsp_vre._models.names import DataModelNames
from dsp_vre._models.names import PropertyName
from dsp_vre._models.refs import ControlledVocabularyRef
from dsp_vre._models.refs import ExternalIri
from dsp_vre._names import class_name
from dsp_vre._names import names
from dsp_vre._names import property_name
from dsp_vre._refs import controlled_vocabulary_ref
from dsp_vre._refs import external_iri

__all__ = [
    "AudioClass",
    "BooleanProperty",
    "Cardinality",
    "CardinalityNumber",
    "ClassName",
    "ColorProperty",
    "CommentProperty",
    "CompressedArchiveClass",
    "ControlledVocabularyProperty",
    "ControlledVocabularyRef",
    "DataModel",
    "DataModelNames",
    "DataModelPreview",
    "DataModelProblem",
    "DateProperty",
    "DecimalProperty",
    "DocumentClass",
    "ExternalIri",
    "GeolocationProperty",
    "GeonameProperty",
    "ImageClass",
    "IntegerProperty",
    "IsPartOfProperty",
    "LinkProperty",
    "LinkToClassWithFileProperty",
    "PartOf",
    "PlainClass",
    "Property",
    "PropertyName",
    "RegionPreviewProperty",
    "ResourceClass",
    "SeqnumProperty",
    "TextClass",
    "TextFormattedProperty",
    "TextMultiLineProperty",
    "TextOneLineProperty",
    "TimeProperty",
    "UriProperty",
    "VideoClass",
    "audio_class",
    "boolean_property",
    "class_name",
    "color_property",
    "comment_property",
    "compressed_archive_class",
    "controlled_vocabulary_property",
    "controlled_vocabulary_ref",
    "create_or_skip_data_model",
    "data_model",
    "date_property",
    "decimal_property",
    "document_class",
    "external_iri",
    "geolocation_property",
    "geoname_property",
    "image_class",
    "integer_property",
    "is_part_of_property",
    "link_property",
    "link_to_class_with_file_property",
    "names",
    "one_cardinality",
    "one_or_more_cardinality",
    "part_of",
    "plain_class",
    "property_name",
    "region_preview_property",
    "seqnum_property",
    "text_class",
    "text_formatted_property",
    "text_multi_line_property",
    "text_one_line_property",
    "time_property",
    "uri_property",
    "validate_data_model",
    "video_class",
    "zero_or_more_cardinality",
    "zero_or_one_cardinality",
]
