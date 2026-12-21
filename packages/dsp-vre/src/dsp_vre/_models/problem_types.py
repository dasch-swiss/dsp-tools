"""
The kinds of problems. Each kind holds the values that describe it.

`to_string()` gives the message. `to_dict()` gives all values and the name of the kind as `type`.
The context of the [`ProblemDetails`][dsp_vre.vre_results.ProblemDetails] says where the problem is, not the
problem type.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
from typing import Any

from dsp_vre._models import _serialisation

if TYPE_CHECKING:
    from dsp_vre._models.names import ClassName
    from dsp_vre._models.names import PropertyName
    from dsp_vre._models.texts import Language
    from dsp_vre._permissions.models.rights import Operation
    from dsp_vre._permissions.models.visibility import FileVisibility
    from dsp_vre._project.models.legal_settings import License


@dataclass(frozen=True, kw_only=True)
class BadCredentials:
    """[`connect`][dsp_vre.vre_session.connect] got an email or a password that the server rejected."""

    def to_string(self) -> str:
        return "The server rejected the credentials."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class ServerUnreachable:
    """The server cannot be reached."""

    def to_string(self) -> str:
        return "The server cannot be reached."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class RejectedByServer:
    """
    The server rejected the input.

    Attributes:
        reason: The message of the server.
    """

    reason: str

    def to_string(self) -> str:
        return f"The server rejected the input: {self.reason}"

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class MissingRight:
    """
    The user has no right for the operation.

    Attributes:
        operation: The operation that the user cannot do.
    """

    operation: Operation

    def to_string(self) -> str:
        return f"The user has no right for the operation {self.operation.name}."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class UnsupportedByServer:
    """
    The server does not support a feature of the input.

    Attributes:
        feature: The feature that the server does not support.
    """

    feature: str

    def to_string(self) -> str:
        return f"The server does not support {self.feature}."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class AlreadyExists:
    """
    The project exists on the server.

    Only [`create_project`][dsp_vre.vre_project.create_project] gives this problem. An `add_*` operation skips an item
    that exists.
    """

    def to_string(self) -> str:
        return "The item already exists on the server."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class NotFound:
    """
    The project of the shortcode does not exist on the server.

    Create the project with [`create_project`][dsp_vre.vre_project.create_project] first.
    """

    def to_string(self) -> str:
        return "The item does not exist on the server."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class NotSupportedYet:
    """
    The input uses a feature that the interface has, but that dsp-vre cannot write yet.

    Attributes:
        feature: The feature that dsp-vre cannot write yet.
    """

    feature: str

    def to_string(self) -> str:
        return f"dsp-vre does not support {self.feature} yet."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class CircularInheritance:
    """
    The item inherits from `super_name`, and `super_name` inherits from the item, directly or not.

    Attributes:
        super_name: The name of the class or property that the item inherits from.
    """

    super_name: ClassName | PropertyName

    def to_string(self) -> str:
        return f"The inheritance from {self.super_name.to_string()} is circular."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class DuplicateName:
    """
    A name occurs more than once where it must be unique.
    The name of a node must also differ from the names of the nodes of the project on the server.

    Attributes:
        name: The name that occurs more than once.
    """

    name: str

    def to_string(self) -> str:
        return f"The name '{self.name}' occurs more than once."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class UnresolvedReference:
    """
    A reference names an item that is not in the input or on the server.
    Add the item to the input, or add the item to the server first.

    Attributes:
        target: The name in the reference. A class or property name is prefixed, for example `biblio:Book`.
    """

    target: str

    def to_string(self) -> str:
        return f"The reference to '{self.target}' does not resolve."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class UserMismatch:
    """
    A user on the server has the username or the email, but not both.

    Attributes:
        username: The username of the user in the input.
        email: The email of the user in the input.
    """

    username: str
    email: str

    def to_string(self) -> str:
        return f"No user on the server has both the username '{self.username}' and the email '{self.email}'."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class MissingLanguage:
    """
    A label, a comment or a description has no text in any language.

    Attributes:
        field: The name of the field with the text, for example `label`.
    """

    field: str

    def to_string(self) -> str:
        return f"The {self.field} has no language."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class EmptyText:
    """
    A text has only whitespace in one language.

    Attributes:
        field: The name of the field with the text.
        language: The language in which the text is empty.
    """

    field: str
    language: Language

    def to_string(self) -> str:
        return f"The {self.field} is empty in the language {self.language.name}."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class InvalidFormat:
    """
    A value has an invalid format.

    Attributes:
        field: The name of the field with the value.
        value: The value with the invalid format.
    """

    field: str
    value: str

    def to_string(self) -> str:
        return f"The {self.field} '{self.value}' has an invalid format."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class EmptyValue:
    """
    A value has only whitespace.

    Attributes:
        field: The name of the field with the value.
    """

    field: str

    def to_string(self) -> str:
        return f"The {self.field} is empty."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class MissingValue:
    """
    A field that needs at least one value has none.

    Attributes:
        field: The name of the field without a value.
    """

    field: str

    def to_string(self) -> str:
        return f"The field {self.field} has no value."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class InvalidShortcode:
    """
    A shortcode is not four characters of `0`-`9` and `A`-`F`. Lowercase letters are not valid.

    Attributes:
        shortcode: The shortcode that is not valid.
    """

    shortcode: str

    def to_string(self) -> str:
        return f"The shortcode '{self.shortcode}' is not valid."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class DataLicenseNotEnabled:
    """
    The data license is not one of the enabled media licenses.
    Add the data license to `enabled_media_licenses`.

    Attributes:
        data_license: The data license of the project.
    """

    data_license: License

    def to_string(self) -> str:
        return f"The data license {self.data_license.name} is not an enabled media license."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class InvalidRestrictedView:
    """
    A value of the restricted view is out of range.
    The percent is from 1 to 99. The maximum of pixels is greater than 0.

    Attributes:
        value: The value that is out of range.
    """

    value: int

    def to_string(self) -> str:
        return f"The value {self.value} of the restricted view is out of range."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class FileVisibilityOnPrivateClass:
    """
    A private class has a file visibility. A private class takes no file visibility: its files are private.

    Attributes:
        file_visibility: The file visibility of the class.
    """

    file_visibility: FileVisibility

    def to_string(self) -> str:
        return f"The class is private, thus it cannot have the file visibility {self.file_visibility.name}."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class FileVisibilityInPrivateProject:
    """
    A file visibility is not PRIVATE, but the project is private.

    Attributes:
        file_visibility: The file visibility of the class.
    """

    file_visibility: FileVisibility

    def to_string(self) -> str:
        return f"The file visibility is {self.file_visibility.name}, but the project is private."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class DuplicateCardinality:
    """
    A class has more than one cardinality on one property.

    Attributes:
        property_name: The property with more than one cardinality.
    """

    property_name: PropertyName

    def to_string(self) -> str:
        return f"The property {self.property_name.to_string()} has more than one cardinality on the class."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class LimitedViewNotAllowed:
    """A class that is not an image, video or audio class has the file visibility LIMITED_VIEW."""

    def to_string(self) -> str:
        return "Only an image, video or audio class can have the file visibility LIMITED_VIEW."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class IsPartOfWithSeveralTargets:
    """
    One is_part_of property has more than one target class.

    Attributes:
        property: The prefixed name of the is_part_of property.
        targets: The prefixed names of the target classes, separated by commas.
    """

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
    """
    A class names a property of part_of in its cardinalities.

    Attributes:
        property: The prefixed name of the property.
    """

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
    """
    The target of part_of is not a plain class.

    Attributes:
        target: The prefixed name of the target class.
    """

    target: str

    def to_string(self) -> str:
        return f"The target '{self.target}' of part_of is not a plain class."

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.problem_to_dict(self)


@dataclass(frozen=True, kw_only=True)
class LinkTargetWithoutFile:
    """
    The target class of a link to a class with a file has no file.

    Attributes:
        target: The prefixed name of the target class.
    """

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
    | MissingValue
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
"""All problem kinds."""
