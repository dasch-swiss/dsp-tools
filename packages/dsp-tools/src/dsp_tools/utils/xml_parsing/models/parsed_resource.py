from __future__ import annotations

from abc import ABC
from dataclasses import dataclass
from enum import Enum
from enum import auto

from dsp_tools.utils.rdf_constants import URN_DASCH_PLACEHOLDER


@dataclass
class ParsedResource:
    res_id: str
    res_type: str
    label: str
    permissions_id: str | None
    values: list[ParsedValue]
    file_value: ParsedFileValue | None
    migration_metadata: ParsedMigrationMetadata | None
    authorship_id: str | None = None


@dataclass
class ParsedMigrationMetadata:
    iri: str | None
    ark: str | None
    creation_date: str | None


@dataclass
class ParsedValue:
    prop_name: str
    value: str | tuple[str | None, str | None] | ParsedGeolocation | None
    value_type: KnoraValueType
    permissions_id: str | None
    comment: str | None
    value_order: int | None
    xml_value_order: int


@dataclass
class ParsedGeolocation:
    """
    A geolocation as written in the XML: a CRS code,
    the ordinates keyed by their attribute names, and an optional elevation.
    """

    crs: str
    ordinates: dict[str, str]
    elevation: str | None = None


@dataclass
class ParsedFileValue:
    value: ParsedFileValueValue
    value_type: KnoraFileValueType | None
    metadata: ParsedFileValueMetadata


@dataclass
class ParsedFileValueValue(ABC):
    value: str | None


@dataclass
class ParsedFileBitstream(ParsedFileValueValue):
    """Content of the bitstream tag, i.e. the filepath."""


@dataclass
class ParsedFileIiifUri(ParsedFileValueValue):
    """Content of the iiif-uri tag, i.e. the IIIF-URI."""


class ParsedFilePlaceholder(ParsedFileValueValue):
    def __init__(self) -> None:
        self.value = URN_DASCH_PLACEHOLDER


@dataclass
class ParsedFileValueMetadata:
    license_iri: str | None
    copyright_holder: str | None
    authorship_id: str | None
    permissions_id: str | None


class KnoraValueType(Enum):
    """
    Maps to a knora value type, for example: BOOLEAN_VALUE -> knora-api:BooleanValue
    """

    BOOLEAN_VALUE = auto()
    COLOR_VALUE = auto()
    DATE_VALUE = auto()
    DECIMAL_VALUE = auto()
    GEOLOCATION_VALUE = auto()
    GEONAME_VALUE = auto()
    GEOM_VALUE = auto()
    INT_VALUE = auto()
    INTERVAL_VALUE = auto()
    LINK_VALUE = auto()
    REGION_PREVIEW_VALUE = auto()
    LIST_VALUE = auto()
    SIMPLETEXT_VALUE = auto()
    RICHTEXT_VALUE = auto()
    TIME_VALUE = auto()
    URI_VALUE = auto()


class KnoraFileValueType(Enum):
    ARCHIVE_FILE = auto()
    AUDIO_FILE = auto()
    DOCUMENT_FILE = auto()
    MOVING_IMAGE_FILE = auto()
    STILL_IMAGE_FILE = auto()
    STILL_IMAGE_IIIF = auto()
    STILL_IMAGE_SVG = auto()
    TEXT_FILE = auto()
