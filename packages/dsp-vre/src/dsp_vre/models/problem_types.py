"""
The kinds of problems. Each kind holds the values that describe it.

`to_string()` gives the message. `to_dict()` gives all values and the name of the kind as `type`.
The context of the `ProblemDetails` says where the problem is, not the problem type.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
from typing import Any

from dsp_vre.models import _serialisation

if TYPE_CHECKING:
    from dsp_vre.models.names import ClassName
    from dsp_vre.models.names import PropertyName
    from dsp_vre.models.texts import Language
    from dsp_vre.permissions.models.rights import Operation
    from dsp_vre.permissions.models.visibility import FileVisibility
    from dsp_vre.project.models.legal_settings import License


@dataclass(frozen=True, kw_only=True)
class BadCredentials:
    def to_string(self) -> str:
        return "The server rejected the credentials."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class ServerUnreachable:
    def to_string(self) -> str:
        return "The server cannot be reached."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class RejectedByServer:
    reason: str

    def to_string(self) -> str:
        return f"The server rejected the input: {self.reason}"

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class MissingRight:
    operation: Operation

    def to_string(self) -> str:
        return f"The user has no right for the operation {self.operation.name}."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class UnsupportedByServer:
    feature: str

    def to_string(self) -> str:
        return f"The server does not support {self.feature}."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class AlreadyExists:
    def to_string(self) -> str:
        return "The item already exists on the server."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class NotFound:
    def to_string(self) -> str:
        return "The item does not exist on the server."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class NotSupportedYet:
    """The input uses a feature that the interface has, but that dsp-vre cannot write yet."""

    feature: str

    def to_string(self) -> str:
        return f"dsp-vre does not support {self.feature} yet."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class CircularInheritance:
    """The item inherits from `super_name`, and `super_name` inherits from the item, directly or not."""

    super_name: ClassName | PropertyName

    def to_string(self) -> str:
        return f"The inheritance from {self.super_name.to_string()} is circular."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class DuplicateName:
    name: str

    def to_string(self) -> str:
        return f"The name '{self.name}' occurs more than once."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class UnresolvedReference:
    target: str

    def to_string(self) -> str:
        return f"The reference to '{self.target}' does not resolve."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class UserMismatch:
    username: str
    email: str

    def to_string(self) -> str:
        return f"No user on the server has both the username '{self.username}' and the email '{self.email}'."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class MissingLanguage:
    field: str

    def to_string(self) -> str:
        return f"The {self.field} has no language."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class EmptyText:
    field: str
    language: Language

    def to_string(self) -> str:
        return f"The {self.field} is empty in the language {self.language.name}."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class InvalidFormat:
    field: str
    value: str

    def to_string(self) -> str:
        return f"The {self.field} '{self.value}' has an invalid format."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class EmptyValue:
    field: str

    def to_string(self) -> str:
        return f"The {self.field} is empty."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class InvalidShortcode:
    shortcode: str

    def to_string(self) -> str:
        return f"The shortcode '{self.shortcode}' is not valid."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class DataLicenseNotEnabled:
    data_license: License

    def to_string(self) -> str:
        return f"The data license {self.data_license.name} is not an enabled media license."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class InvalidRestrictedView:
    value: int

    def to_string(self) -> str:
        return f"The value {self.value} of the restricted view is out of range."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class FileVisibilityOnPrivateClass:
    file_visibility: FileVisibility

    def to_string(self) -> str:
        return f"The class is private, thus it cannot have the file visibility {self.file_visibility.name}."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class FileVisibilityInPrivateProject:
    file_visibility: FileVisibility

    def to_string(self) -> str:
        return f"The file visibility is {self.file_visibility.name}, but the project is private."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class DuplicateCardinality:
    property_name: PropertyName

    def to_string(self) -> str:
        return f"The property {self.property_name.to_string()} has more than one cardinality on the class."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class LimitedViewNotAllowed:
    def to_string(self) -> str:
        return "Only an image, video or audio class can have the file visibility LIMITED_VIEW."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class IsPartOfWithSeveralTargets:
    property: str
    targets: str

    def to_string(self) -> str:
        return (
            f"The is_part_of property '{self.property}' has the targets {self.targets}. "
            "Its object on the server is one class, thus each target needs its own is_part_of property."
        )

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class PartOfPropertyInCardinalities:
    property: str

    def to_string(self) -> str:
        return (
            f"The property '{self.property}' is a property of part_of. "
            "part_of adds its cardinality, which is always ONE, so no class names it in its cardinalities."
        )

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class PartOfTargetNotPlain:
    target: str

    def to_string(self) -> str:
        return f"The target '{self.target}' of part_of is not a plain class."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class LinkTargetWithoutFile:
    target: str

    def to_string(self) -> str:
        return f"The target class '{self.target}' has no file."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


type ProblemType = (
    BadCredentials
    | ServerUnreachable
    | RejectedByServer
    | MissingRight
    | UnsupportedByServer
    | AlreadyExists
    | NotFound
    | NotSupportedYet
    | CircularInheritance
    | DuplicateName
    | UnresolvedReference
    | UserMismatch
    | MissingLanguage
    | EmptyText
    | InvalidFormat
    | EmptyValue
    | InvalidShortcode
    | DataLicenseNotEnabled
    | InvalidRestrictedView
    | FileVisibilityOnPrivateClass
    | FileVisibilityInPrivateProject
    | DuplicateCardinality
    | LimitedViewNotAllowed
    | PartOfTargetNotPlain
    | PartOfPropertyInCardinalities
    | IsPartOfWithSeveralTargets
    | LinkTargetWithoutFile
)
