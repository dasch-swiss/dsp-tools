"""Cardinalities: the number of values of a property that a resource of a class has."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from enum import auto
from typing import TYPE_CHECKING

from dsp_vre._models._type_check import raise_type_errors
from dsp_vre._models._type_check import type_error
from dsp_vre._models.names import PropertyName
from dsp_vre._permissions.models.visibility import Visibility

if TYPE_CHECKING:
    from dsp_vre._models.names import ClassName
    from dsp_vre._models.problems import ProblemDetails


class CardinalityNumber(Enum):
    """
    The number of values of a property that a resource of a class has.

    Attributes:
        ZERO_OR_ONE: Zero or one value.
        ONE: Exactly one value.
        ZERO_OR_MORE: Any number of values.
        ONE_OR_MORE: One or more values.
    """

    ZERO_OR_ONE = auto()
    ONE = auto()
    ZERO_OR_MORE = auto()
    ONE_OR_MORE = auto()


@dataclass(frozen=True, kw_only=True)
class Cardinality:
    """
    Connects a property to a class. The order in the class is the display order.

    Attributes:
        property_name: The property that the class has values of.
        cardinality: The number of values of the property that a resource of the class has.
        visibility: Who can see the values of the property on this class. It does not apply on other classes.
            [`Visibility.PRIVATE`][dsp_vre.vre_permissions.Visibility] gives a
            [`NotSupportedYet`][dsp_vre.vre_results.NotSupportedYet] problem.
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

    def validate(self, parent: ClassName | None = None) -> tuple[ProblemDetails, ...]:  # noqa: ARG002  # same signature as the validate() of the other nested objects
        """
        Check the cardinality.

        A cardinality has no rules of its own. The class checks its cardinalities together.

        The problems of a cardinality get the name of the class as context and name the property in their detail.

        Args:
            parent: Not used. The other nested objects have the same signature.

        Returns:
            The problems of the cardinality. Empty if the cardinality is valid.
        """
        return ()
