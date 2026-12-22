"""
Identify the object of a problem, a created item or a skipped item.

A context holds only the fields that identify its object: no parent and no other object.
The names of classes and properties in `models/names.py` are also contexts.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from enum import auto
from typing import TYPE_CHECKING
from typing import Any
from typing import Protocol

from dsp_vre._models import _serialisation

if TYPE_CHECKING:
    from dsp_vre._models.names import ClassName
    from dsp_vre._models.names import PropertyName
    from dsp_vre._project.models.legal_settings import License


class Context(Protocol):
    """Where a problem is: the item of the input or the server."""

    def to_dict(self) -> dict[str, Any]:
        """
        All fields. An enum becomes its name.

        Returns:
            The context as a dict for JSON or for a log.
        """
        ...

    def to_string(self) -> str:
        """
        The context as text, for a message.

        Returns:
            The context as text.
        """
        ...


@dataclass(frozen=True, kw_only=True)
class ServerContext:
    """
    The server as a whole, for example when it cannot be reached.

    Attributes:
        server: The URL of the server.
    """

    server: str

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class ProjectContext:
    """
    A project.

    Attributes:
        shortcode: The shortcode of the project.
    """

    shortcode: str

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


class LegalSetting(Enum):
    """
    What one write of the legal settings of a project sets.

    Attributes:
        ENABLED_MEDIA_LICENSE: The write enables a license for the files of the project.
        DISABLED_MEDIA_LICENSE: The write disables a license for the files of the project.
        ALLOWED_COPYRIGHT_HOLDER: The write adds a copyright holder to the ones that the project allows.
        DATA_SETTINGS: The write sets the license, the copyright holder and the default authorship of the data of the
            project together.
    """

    ENABLED_MEDIA_LICENSE = auto()
    DISABLED_MEDIA_LICENSE = auto()
    ALLOWED_COPYRIGHT_HOLDER = auto()
    DATA_SETTINGS = auto()


@dataclass(frozen=True, kw_only=True)
class LegalSettingsContext:
    """
    The legal settings of a project, or one write of them.

    Attributes:
        shortcode: The shortcode of the project.
        setting: What the write sets. `None` means the legal settings as a whole.
        media_license: The license that the write enables or disables. `None` for each other `setting`.
    """

    shortcode: str
    setting: LegalSetting | None = None
    media_license: License | None = None

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


class PermissionSetting(Enum):
    """
    What one write of the permission settings of a project sets.

    Attributes:
        VISIBILITY: The write sets the visibility of the project.
        ADMIN_VISIBILITY: The write removes the separate visibility of the data that a project admin or a system admin
            creates.
        RESTRICTED_VIEW: The write sets the restricted view of the project.
    """

    VISIBILITY = auto()
    ADMIN_VISIBILITY = auto()
    RESTRICTED_VIEW = auto()


@dataclass(frozen=True, kw_only=True)
class PermissionSettingsContext:
    """
    The permission settings of a project, or one write of them.

    Attributes:
        shortcode: The shortcode of the project.
        setting: What the write sets. `None` means the permission settings as a whole.
    """

    shortcode: str
    setting: PermissionSetting | None = None

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class UserContext:
    """
    A user account.

    Attributes:
        username: The username of the user account.
    """

    username: str

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class GroupContext:
    """
    A custom group.

    Attributes:
        group: The name of the custom group.
    """

    group: str

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class MembershipContext:
    """
    A membership: one user account in one project.

    Attributes:
        shortcode: The shortcode of the project.
        username: The username of the user account.
    """

    shortcode: str
    username: str

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class ProjectAdminContext:
    """
    The part of a membership that makes the member a project admin.

    Attributes:
        shortcode: The shortcode of the project.
        username: The username of the user account.
    """

    shortcode: str
    username: str

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return f"project admin, {_serialisation.to_string(self)}"


@dataclass(frozen=True, kw_only=True)
class GroupMembershipContext:
    """
    The part of a membership that adds the member to one custom group.

    Attributes:
        shortcode: The shortcode of the project.
        group: The name of the custom group.
        username: The username of the user account.
    """

    shortcode: str
    group: str
    username: str

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class DataModelContext:
    """
    A data model.

    Attributes:
        data_model: The name of the data model.
    """

    data_model: str

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class CardinalityContext:
    """
    The cardinality of one property in one class.

    Attributes:
        class_name: The name of the class.
        property_name: The name of the property. For a property of
            [`part_of(target=...)`][dsp_vre.vre_data_model.part_of] without a custom property, the data model is
            `knora-api`.
    """

    class_name: ClassName
    property_name: PropertyName

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return f"{self.class_name.to_string()} / {self.property_name.to_string()}"


@dataclass(frozen=True, kw_only=True)
class VisibilityContext:
    """
    The visibility of a class or a property.

    Attributes:
        item: The name of the class or the property.
    """

    item: ClassName | PropertyName

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return f"visibility of {self.item.to_string()}"


@dataclass(frozen=True, kw_only=True)
class FileVisibilityContext:
    """
    The visibility of the files of a class.

    Attributes:
        class_name: The name of the class.
    """

    class_name: ClassName

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return f"visibility of the files of {self.class_name.to_string()}"


@dataclass(frozen=True, kw_only=True)
class ControlledVocabularyContext:
    """
    A controlled vocabulary.

    Attributes:
        controlled_vocabulary: The name of the controlled vocabulary.
    """

    controlled_vocabulary: str

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class NodeContext:
    """
    A node of a controlled vocabulary.

    Attributes:
        node: The name of the node. It is unique in the project.
    """

    node: str

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)
