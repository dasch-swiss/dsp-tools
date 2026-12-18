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
    One setting of the legal settings of a project.

    Attributes:
        ENABLED_MEDIA_LICENSE: The licenses that the project enables for its files.
        DATA_LICENSE: The license of the data of the project.
        DATA_COPYRIGHT_HOLDER: The copyright holder of the data of the project.
        DEFAULT_DATA_AUTHORSHIP: The default authors of the data of the project.
    """

    ENABLED_MEDIA_LICENSE = auto()
    DATA_LICENSE = auto()
    DATA_COPYRIGHT_HOLDER = auto()
    DEFAULT_DATA_AUTHORSHIP = auto()


@dataclass(frozen=True, kw_only=True)
class LegalSettingsContext:
    """
    The legal settings of a project, or one setting of them.

    Attributes:
        shortcode: The shortcode of the project.
        setting: The setting. `None` means all settings.
        media_license: One license of `ENABLED_MEDIA_LICENSE`. `None` if `setting` is not `ENABLED_MEDIA_LICENSE`.
    """

    shortcode: str
    setting: LegalSetting | None = None
    media_license: License | None = None

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class PermissionSettingsContext:
    """
    The permission settings of a project.

    Attributes:
        shortcode: The shortcode of the project.
    """

    shortcode: str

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
