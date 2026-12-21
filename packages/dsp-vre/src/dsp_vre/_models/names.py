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

if TYPE_CHECKING:
    from dsp_vre._models.contexts import Context
    from dsp_vre._models.problems import ProblemDetails


@dataclass(frozen=True, kw_only=True)
class ClassName:
    """
    The name of a class and the name of its data model.

    A name starts with a letter or `_`. The other characters are letters, digits, `_`, `-` or `.`.
    A reference resolves to a class of the input or of the project on the server.
    Else the operation gives an [`UnresolvedReference`][dsp_vre.vre_results.UnresolvedReference] problem.

    Attributes:
        data_model: The name of a data model of the project.
        name: The name of the class in its data model.
    """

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
        """
        The prefixed name, for example `biblio:Book`.

        Returns:
            The prefixed name.
        """
        return f"{self.data_model}:{self.name}"

    def validate(self, parent: Context | None = None) -> tuple[ProblemDetails, ...]:
        """
        Check the name.

        Args:
            parent: The context of the owner. The problems get it unchanged.

        Returns:
            The problems of the name. Empty if the name is valid.
        """
        return _validate_name(self, parent)


@dataclass(frozen=True, kw_only=True)
class PropertyName:
    """
    The name of a property and the name of its data model.

    A name starts with a letter or `_`. The other characters are letters, digits, `_`, `-` or `.`.
    A reference resolves to a property of the input or of the project on the server.
    Else the operation gives an [`UnresolvedReference`][dsp_vre.vre_results.UnresolvedReference] problem.

    Attributes:
        data_model: The name of a data model of the project.
        name: The name of the property in its data model.
    """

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
        """
        The prefixed name, for example `biblio:hasTitle`.

        Returns:
            The prefixed name.
        """
        return f"{self.data_model}:{self.name}"

    def validate(self, parent: Context | None = None) -> tuple[ProblemDetails, ...]:
        """
        Check the name.

        Args:
            parent: The context of the owner. The problems get it unchanged.

        Returns:
            The problems of the name. Empty if the name is valid.
        """
        return _validate_name(self, parent)


@dataclass(frozen=True, kw_only=True)
class DataModelNames:
    """
    Names with a bound data model, for example [`names("biblio").cls("Book")`][dsp_vre.vre_data_model.names].

    Attributes:
        data_model: The name of the data model.
    """

    data_model: str

    def __post_init__(self) -> None:
        errors = [
            type_error(self.data_model, str, "data_model"),
        ]
        raise_type_errors(self, errors)

    def cls(self, name: str) -> ClassName:
        """
        Build the name of a class of the bound data model.

        Args:
            name: The name of the class in its data model.

        Returns:
            The name of the class.
        """
        return ClassName(data_model=self.data_model, name=name)

    def prop(self, name: str) -> PropertyName:
        """
        Build the name of a property of the bound data model.

        Args:
            name: The name of the property in its data model.

        Returns:
            The name of the property.
        """
        return PropertyName(data_model=self.data_model, name=name)


def _validate_name(name: ClassName | PropertyName, parent: Context | None) -> tuple[ProblemDetails, ...]:
    data_model_problems = _formats.format_problems(name.data_model, _formats.NCNAME, "data_model", parent)
    return data_model_problems + _formats.format_problems(name.name, _formats.NCNAME, "name", parent)
