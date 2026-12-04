"""Problems of the input or of the server. One `Problem` holds one issue of one object."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum
from enum import auto

from dsp_vre.refs import ControlledVocabularyRef
from dsp_vre.refs import PropertyRef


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


class ControlledVocabularyProblem(Enum):
    CONTROLLED_VOCABULARY_EXISTS = auto()
    DUPLICATE_NODE_NAME = auto()


type ProblemType = (
    ServerProblem | TextProblem | ProjectProblem | PermissionProblem | DataModelProblem | ControlledVocabularyProblem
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
    name: str
    data_model: str | None = None


@dataclass(frozen=True, kw_only=True)
class PropertyInfo:
    name: str
    data_model: str | None = None


@dataclass(frozen=True, kw_only=True)
class CardinalityInfo:
    class_name: str
    property_ref: PropertyRef
    data_model: str | None = None


@dataclass(frozen=True, kw_only=True)
class ControlledVocabularyInfo:
    controlled_vocabulary_ref: ControlledVocabularyRef


@dataclass(frozen=True, kw_only=True)
class ControlledVocabularyNodeInfo:
    name: str
    controlled_vocabulary_ref: ControlledVocabularyRef | None = None


# Identifies the object with a problem. A new kind of object is a new variant.
# A nested object does not know its parent: the field of the parent is `None`, and the parent fills it.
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
    | ControlledVocabularyInfo
    | ControlledVocabularyNodeInfo
)


@dataclass(frozen=True, kw_only=True)
class Problem:
    """One issue of one object. An object with several issues has several `Problem` objects."""

    erroneous_object_info: ObjectInfo
    problem_type: ProblemType
    message: str
    field: str | None = None


def sort_problems(problems: Sequence[Problem]) -> tuple[Problem, ...]:
    """Sort by location (project, data model, class, property or cardinality), then by problem type."""
    raise NotImplementedError
