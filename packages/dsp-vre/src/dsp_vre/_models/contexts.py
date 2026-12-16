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
        """All fields. An enum becomes its name."""
        ...

    def to_string(self) -> str:
        """Serialise the fields as text, in the order of the dataclass."""
        ...


@dataclass(frozen=True, kw_only=True)
class ServerContext:
    """The server as a whole, for example when it cannot be reached."""

    server: str

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class ProjectContext:
    """A project."""

    shortcode: str

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


class LegalSetting(Enum):
    """One setting of the legal settings of a project."""

    ENABLED_MEDIA_LICENSE = auto()
    DATA_LICENSE = auto()
    DATA_COPYRIGHT_HOLDER = auto()
    DEFAULT_DATA_AUTHORSHIP = auto()


@dataclass(frozen=True, kw_only=True)
class LegalSettingsContext:
    """`setting` names one setting, `media_license` one license of `ENABLED_MEDIA_LICENSE`. `None`: all settings."""

    shortcode: str
    setting: LegalSetting | None = None
    media_license: License | None = None

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class PermissionSettingsContext:
    """The permission settings of a project."""

    shortcode: str

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class UserContext:
    """A user account."""

    username: str

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class GroupContext:
    """A custom group."""

    group: str

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class MembershipContext:
    """A membership is a user in one project."""

    shortcode: str
    username: str

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class DataModelContext:
    """A data model."""

    data_model: str

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class ControlledVocabularyContext:
    """A controlled vocabulary."""

    controlled_vocabulary: str

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class NodeContext:
    """The name of a node is unique in the project."""

    node: str

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)
