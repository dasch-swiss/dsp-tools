"""Problems of the input or of the server. One [`ProblemDetails`][dsp_vre._models.problems.ProblemDetails] holds one
issue of one object."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
from typing import Any

if TYPE_CHECKING:
    from dsp_vre._models.contexts import Context
    from dsp_vre._models.problem_types import ProblemType


@dataclass(frozen=True, kw_only=True)
class ProblemDetails:
    """
    One issue of one object. An object with several issues has several `ProblemDetails` objects.


    Attributes:
        detail: What is wrong.
        context: Where the problem is. `None` if the object does not know its owner, for example
            [`Label`][dsp_vre._models.texts.Label].
            `validate()` of the owner sets it.
    """

    detail: ProblemType
    context: Context | None = None

    def to_string(self) -> str:
        if self.context is None:
            return self.detail.to_string()
        return f"{self.context.to_string()}: {self.detail.to_string()}"

    def to_dict(self) -> dict[str, Any]:
        context = None if self.context is None else self.context.to_dict()
        return {"detail": self.detail.to_dict(), "context": context}
