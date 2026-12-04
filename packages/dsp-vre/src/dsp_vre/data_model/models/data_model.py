from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre.models.contexts import DataModelContext
    from dsp_vre.models.problems import ProblemDetails


@dataclass(frozen=True, kw_only=True)
class DataModel:
    """
    The ontology of a data model, without its classes and properties. The server supports one language for its label.

    The classes and properties name their data model, thus they are separate from it.
    """

    name: str
    label: str
    comment: str | None = None

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> DataModelContext:
        """The context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError
