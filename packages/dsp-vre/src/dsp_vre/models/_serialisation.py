"""Stable serialisation of the contexts and the problem types."""

from __future__ import annotations

import dataclasses
import json
from enum import Enum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from _typeshed import DataclassInstance


def to_json(obj: DataclassInstance, **extra: object) -> str:
    """All fields as JSON with sorted keys. An enum becomes its name."""
    return json.dumps({**dataclasses.asdict(obj), **extra}, sort_keys=True, default=_enum_name)


def to_string(obj: DataclassInstance) -> str:
    """The fields that are not `None`, in the order of the dataclass."""
    values = ((f.name, getattr(obj, f.name)) for f in dataclasses.fields(obj))
    return ", ".join(f"{name}={value!r}" for name, value in values if value is not None)


def _enum_name(value: object) -> str:
    if isinstance(value, Enum):
        return value.name
    # json.dumps requires default() to raise for an unknown type, else the value becomes null
    raise TypeError(f"{type(value).__name__} is not serialisable: {value!r}")
