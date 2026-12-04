from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre.data_model.models.classes import ResourceClass
    from dsp_vre.data_model.models.properties import Property
    from dsp_vre.models.problems import ProblemDetails


@dataclass(frozen=True, kw_only=True)
class DataModel:
    """The classes and properties of one data model. The server supports one language for its label."""

    name: str
    label: str
    comment: str | None = None
    classes: tuple[ResourceClass, ...] = ()
    properties: tuple[Property, ...] = ()

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Validate the classes, the properties and the references inside this data model.

        Fills `data_model` in the context of each problem of a class, a property or a cardinality.
        """
        raise NotImplementedError
