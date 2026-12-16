"""
The names of classes and properties. A name holds its data model, thus it identifies the item.

A name is the context of the problems of its item, and it refers to the item from other items.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
from typing import Any

from dsp_vre._models import _formats
from dsp_vre._models import _serialisation
from dsp_vre._models._type_check import raise_type_errors
from dsp_vre._models._type_check import type_error
from dsp_vre._models.problem_types import InvalidFormat

if TYPE_CHECKING:
    from dsp_vre._models.contexts import Context
    from dsp_vre._models.problems import ProblemDetails


@dataclass(frozen=True, kw_only=True)
class ClassName:
    """The name of a class and the name of its data model."""

    data_model: str
    name: str

    def __post_init__(self) -> None:
        errors = [
            type_error(self.data_model, str, "data_model"),
            type_error(self.name, str, "name"),
        ]
        raise_type_errors(self, errors)

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        """The prefixed name, for example `biblio:Book`."""
        return f"{self.data_model}:{self.name}"

    def validate(self, parent: Context | None = None) -> tuple[ProblemDetails[InvalidFormat], ...]:
        """`parent` is the context of the owner. The problems get it unchanged."""
        return _validate_name(self, parent)


@dataclass(frozen=True, kw_only=True)
class PropertyName:
    """The name of a property and the name of its data model."""

    data_model: str
    name: str

    def __post_init__(self) -> None:
        errors = [
            type_error(self.data_model, str, "data_model"),
            type_error(self.name, str, "name"),
        ]
        raise_type_errors(self, errors)

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.to_dict(self)

    def to_string(self) -> str:
        """The prefixed name, for example `biblio:Book`."""
        return f"{self.data_model}:{self.name}"

    def validate(self, parent: Context | None = None) -> tuple[ProblemDetails[InvalidFormat], ...]:
        """`parent` is the context of the owner. The problems get it unchanged."""
        return _validate_name(self, parent)


@dataclass(frozen=True, kw_only=True)
class DataModelNames:
    """Names with a bound data model, for example `names("biblio").cls("Book")`."""

    data_model: str

    def __post_init__(self) -> None:
        errors = [
            type_error(self.data_model, str, "data_model"),
        ]
        raise_type_errors(self, errors)

    def cls(self, name: str) -> ClassName:
        return ClassName(data_model=self.data_model, name=name)

    def prop(self, name: str) -> PropertyName:
        return PropertyName(data_model=self.data_model, name=name)


def _validate_name(name: ClassName | PropertyName, parent: Context | None) -> tuple[ProblemDetails[InvalidFormat], ...]:
    data_model_problems = _formats.format_problems(name.data_model, _formats.NCNAME, "data_model", parent)
    return data_model_problems + _formats.format_problems(name.name, _formats.NCNAME, "name", parent)
