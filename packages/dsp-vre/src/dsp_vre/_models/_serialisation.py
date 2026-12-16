"""Serialisation of the contexts and the problem types into dicts and strings."""

from __future__ import annotations

import dataclasses
from enum import Enum
from typing import TYPE_CHECKING
from typing import Any
from typing import Protocol

if TYPE_CHECKING:
    from collections.abc import Mapping
    from collections.abc import Sequence

    from _typeshed import DataclassInstance


class _Message(Protocol):
    def to_dict(self) -> dict[str, Any]: ...

    def to_string(self) -> str: ...


def to_dict(obj: DataclassInstance) -> dict[str, Any]:
    """All fields. An enum becomes its name, a nested dataclass a dict."""
    return {field.name: _to_value(getattr(obj, field.name)) for field in dataclasses.fields(obj)}


def problem_to_dict(obj: DataclassInstance) -> dict[str, Any]:
    """All fields and the name of the kind as `type`."""
    return to_dict(obj) | {"type": type(obj).__name__}


def to_string(obj: DataclassInstance) -> str:
    """The fields that are not `None`, in the order of the dataclass."""
    values = ((f.name, getattr(obj, f.name)) for f in dataclasses.fields(obj))
    return ", ".join(f"{name}={value!r}" for name, value in values if value is not None)


def sections_to_string(sections: Mapping[str, Sequence[_Message]]) -> str:
    """One section per non-empty sequence: the header, then one line per item that starts with `- `."""
    return "\n".join(
        "\n".join([header, *(f"- {item.to_string()}" for item in items)]) for header, items in sections.items() if items
    )


def result_to_dict(obj: DataclassInstance) -> dict[str, Any]:
    """Each field as the list of the dicts of its items, and the name of the kind as `type`."""
    items = {field.name: [item.to_dict() for item in getattr(obj, field.name)] for field in dataclasses.fields(obj)}
    return items | {"type": type(obj).__name__}


def _to_value(value: object) -> object:
    if isinstance(value, Enum):
        return value.name
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return to_dict(value)
    return value
