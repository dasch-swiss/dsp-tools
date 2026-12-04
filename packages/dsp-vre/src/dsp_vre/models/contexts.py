"""
Identify the object of a problem, a created item or a skipped item.

A context holds only the fields that identify its object: no parent and no other object.
The names of classes and properties in `models/names.py` are also contexts.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from typing import Protocol

from dsp_vre.models import _serialisation


class Context(Protocol):
    def to_dict(self) -> dict[str, Any]:
        """All fields. An enum becomes its name."""
        ...

    def to_string(self) -> str:
        """Serialise the fields as text, in the order of the dataclass."""
        ...


@dataclass(frozen=True, kw_only=True)
class ServerContext:
    server: str

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class ProjectContext:
    shortcode: str

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class LegalSettingsContext:
    shortcode: str

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class PermissionSettingsContext:
    shortcode: str

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class UserContext:
    username: str

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class GroupContext:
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
    data_model: str

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class ControlledVocabularyContext:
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
