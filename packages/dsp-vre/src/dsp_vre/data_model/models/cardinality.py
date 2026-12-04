from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from enum import auto
from typing import TYPE_CHECKING

from dsp_vre.permissions.models.visibility import Visibility

if TYPE_CHECKING:
    from dsp_vre.models.contexts import CardinalityContext
    from dsp_vre.models.contexts import ClassContext
    from dsp_vre.models.problems import ProblemDetails
    from dsp_vre.models.refs import PropertyRef


class CardinalityNumber(Enum):
    ZERO_OR_ONE = auto()
    ONE = auto()
    ZERO_OR_MORE = auto()
    ONE_OR_MORE = auto()


@dataclass(frozen=True, kw_only=True)
class Cardinality:
    """Connects a property to a class. The order in the class is the display order.

    `visibility` applies only to this property on this class, not to the property on other classes.
    """

    property: PropertyRef
    cardinality: CardinalityNumber
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> CardinalityContext:
        """The context of this object. The parent fields are `None`."""
        raise NotImplementedError

    def validate(self, parent: ClassContext | None = None) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError
