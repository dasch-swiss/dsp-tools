"""Cardinalities: the number of values of a property that a resource of a class has."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from enum import auto
from typing import TYPE_CHECKING

from dsp_vre._models._type_check import raise_type_errors
from dsp_vre._models._type_check import type_error
from dsp_vre._models.names import PropertyName
from dsp_vre._models.problem_types import DataModelInputProblem
from dsp_vre._permissions.models.visibility import Visibility

if TYPE_CHECKING:
    from dsp_vre._models.names import ClassName
    from dsp_vre._models.problems import ProblemDetails


class CardinalityNumber(Enum):
    """The number of values of a property that a resource of a class has."""

    ZERO_OR_ONE = auto()
    ONE = auto()
    ZERO_OR_MORE = auto()
    ONE_OR_MORE = auto()


@dataclass(frozen=True, kw_only=True)
class Cardinality:
    """Connects a property to a class. The order in the class is the display order.

    `visibility` applies only to this property on this class, not to the property on other classes.
    """

    property_name: PropertyName
    cardinality: CardinalityNumber
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        errors = [
            type_error(self.property_name, PropertyName, "property_name"),
            type_error(self.cardinality, CardinalityNumber, "cardinality"),
            type_error(self.visibility, Visibility, "visibility"),
        ]
        raise_type_errors(self, errors)

    def validate(self, parent: ClassName | None = None) -> tuple[ProblemDetails[DataModelInputProblem], ...]:  # noqa: ARG002  # same signature as the validate() of the other nested objects
        """
        A cardinality has no rules of its own. The class checks its cardinalities together.

        The problems of a cardinality get the name of the class as context and name the property in their detail.
        """
        return ()
