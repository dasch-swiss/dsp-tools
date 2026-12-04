"""Problems of the input or of the server. One `Problem` holds all problems of one object."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from enum import auto

from dsp_vre.refs import CardinalityRef
from dsp_vre.refs import ClassRef
from dsp_vre.refs import PropertyRef
from dsp_vre.refs import VocabularyRef


class ServerProblem(Enum):
    BAD_CREDENTIALS = auto()
    SERVER_UNREACHABLE = auto()
    REJECTED_BY_SERVER = auto()
    MISSING_RIGHT = auto()
    UNSUPPORTED_BY_SERVER = auto()


class TextProblem(Enum):
    """Problems of the shared texts: `Labels`, `Comments`, `Descriptions`."""

    MISSING_LANGUAGE = auto()
    EMPTY_TEXT = auto()


class ProjectProblem(Enum):
    INVALID_SHORTCODE = auto()
    PROJECT_EXISTS = auto()
    DATA_LICENSE_NOT_ENABLED = auto()


class PermissionProblem(Enum):
    INVALID_RESTRICTED_VIEW = auto()
    USER_EXISTS = auto()
    GROUP_EXISTS = auto()
    UNKNOWN_USER = auto()
    UNKNOWN_GROUP = auto()
    FILE_VISIBILITY_ON_PRIVATE_CLASS = auto()
    FILE_VISIBILITY_IN_PRIVATE_PROJECT = auto()


class DataModelProblem(Enum):
    DATA_MODEL_EXISTS = auto()
    DUPLICATE_NAME = auto()
    UNRESOLVED_REFERENCE = auto()
    DUPLICATE_CARDINALITY = auto()
    LIMITED_VIEW_NOT_ALLOWED = auto()
    PART_OF_TARGET_NOT_PLAIN = auto()
    LINK_TARGET_WITHOUT_FILE = auto()


class VocabularyProblem(Enum):
    VOCABULARY_EXISTS = auto()
    DUPLICATE_NODE_NAME = auto()


type ProblemType = (
    ServerProblem | TextProblem | ProjectProblem | PermissionProblem | DataModelProblem | VocabularyProblem
)


@dataclass(frozen=True, kw_only=True)
class ServerInfo:
    server: str


@dataclass(frozen=True, kw_only=True)
class ProjectInfo:
    shortcode: str


@dataclass(frozen=True, kw_only=True)
class LegalSettingsInfo:
    shortcode: str | None = None


@dataclass(frozen=True, kw_only=True)
class PermissionSettingsInfo:
    shortcode: str | None = None


@dataclass(frozen=True, kw_only=True)
class UserInfo:
    username: str


@dataclass(frozen=True, kw_only=True)
class GroupInfo:
    name: str


@dataclass(frozen=True, kw_only=True)
class MembershipInfo:
    username: str


@dataclass(frozen=True, kw_only=True)
class DataModelInfo:
    name: str


@dataclass(frozen=True, kw_only=True)
class ClassInfo:
    class_ref: ClassRef


@dataclass(frozen=True, kw_only=True)
class PropertyInfo:
    property_ref: PropertyRef


@dataclass(frozen=True, kw_only=True)
class CardinalityInfo:
    cardinality_ref: CardinalityRef


@dataclass(frozen=True, kw_only=True)
class VocabularyInfo:
    vocabulary_ref: VocabularyRef


@dataclass(frozen=True, kw_only=True)
class VocabularyNodeInfo:
    vocabulary_ref: VocabularyRef
    name: str


# Identifies the object with problems. A new kind of object is a new variant.
type ObjectInfo = (
    ServerInfo
    | ProjectInfo
    | LegalSettingsInfo
    | PermissionSettingsInfo
    | UserInfo
    | GroupInfo
    | MembershipInfo
    | DataModelInfo
    | ClassInfo
    | PropertyInfo
    | CardinalityInfo
    | VocabularyInfo
    | VocabularyNodeInfo
)


@dataclass(frozen=True, kw_only=True)
class ProblemDetail:
    problem_type: ProblemType
    message: str
    field: str | None = None


@dataclass(frozen=True, kw_only=True)
class Problem:
    """All problems of one object, for example several problems of its cardinalities."""

    erroneous_object_info: ObjectInfo
    details: tuple[ProblemDetail, ...]
