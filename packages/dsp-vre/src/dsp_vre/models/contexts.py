"""
Identify the object of a problem, a created item or a skipped item.

Each kind of object has its own context. `as_context()` of an object sets only its own fields:
its parent fields are `None`. The parent passes its context to `validate(parent)` of the object, which fills them.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from dsp_vre.models import _serialisation


class Context(Protocol):
    def to_json(self) -> str:
        """Serialise all fields as JSON with sorted keys. A parent that is not filled is `null`."""
        ...

    def to_string(self) -> str:
        """Serialise the filled fields as text, the parents first."""
        ...


@dataclass(frozen=True, kw_only=True)
class ServerContext:
    server: str

    def to_json(self) -> str:
        return _serialisation.to_json(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class ProjectContext:
    shortcode: str

    def to_json(self) -> str:
        return _serialisation.to_json(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class LegalSettingsContext:
    shortcode: str | None = None

    def to_json(self) -> str:
        return _serialisation.to_json(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class PermissionSettingsContext:
    shortcode: str | None = None

    def to_json(self) -> str:
        return _serialisation.to_json(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class UserContext:
    username: str

    def to_json(self) -> str:
        return _serialisation.to_json(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class GroupContext:
    group: str

    def to_json(self) -> str:
        return _serialisation.to_json(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class MembershipContext:
    username: str

    def to_json(self) -> str:
        return _serialisation.to_json(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class DataModelContext:
    data_model: str

    def to_json(self) -> str:
        return _serialisation.to_json(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class ClassContext:
    data_model: str | None = None
    class_name: str

    def to_json(self) -> str:
        return _serialisation.to_json(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class PropertyContext:
    data_model: str | None = None
    property_name: str

    def to_json(self) -> str:
        return _serialisation.to_json(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class CardinalityContext:
    """The cardinality of a property on a class. The property can be in another data model than the class."""

    data_model: str | None = None
    class_name: str | None = None
    property_data_model: str
    property_name: str

    def to_json(self) -> str:
        return _serialisation.to_json(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class ControlledVocabularyContext:
    controlled_vocabulary: str

    def to_json(self) -> str:
        return _serialisation.to_json(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)


@dataclass(frozen=True, kw_only=True)
class NodeContext:
    controlled_vocabulary: str | None = None
    node: str

    def to_json(self) -> str:
        return _serialisation.to_json(self)

    def to_string(self) -> str:
        return _serialisation.to_string(self)
