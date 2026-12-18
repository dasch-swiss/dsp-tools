"""Data models: each holds classes and properties."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from dsp_vre._models import _formats
from dsp_vre._models._type_check import raise_type_errors
from dsp_vre._models._type_check import type_error
from dsp_vre._models.contexts import DataModelContext

if TYPE_CHECKING:
    from dsp_vre._models.problems import ProblemDetails


@dataclass(frozen=True, kw_only=True)
class DataModel:
    """
    A data model, without its classes and properties. [`data_model(...)`][dsp_vre.vre_data_model.data_model] builds it.

    The classes and properties name their data model, thus they are separate from it.

    Attributes:
        name: The name of the data model, unique in the project. It starts with a letter or `_`.
            The other characters are letters, digits, `_`, `-` or `.`.
        label: The label of the data model, in one language. The server supports only one language.
        comment: The comment of the data model, in one language.
    """

    name: str
    label: str
    comment: str | None = None

    def __post_init__(self) -> None:
        errors = [
            type_error(self.name, str, "name"),
            type_error(self.label, str, "label"),
            type_error(self.comment, str | None, "comment"),
        ]
        raise_type_errors(self, errors)

    def as_context(self) -> DataModelContext:
        """
        The context of this object.

        Returns:
            The context of the data model in a problem or a result.
        """
        return DataModelContext(data_model=self.name)

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the data model.

        Returns:
            The problems of the data model. Empty if the data model is valid.
        """
        context = self.as_context()
        return (
            _formats.format_problems(self.name, _formats.NCNAME, "name", context)
            + _formats.empty_problems(self.label, "label", context)
            + _formats.empty_problems(self.comment, "comment", context)
        )
