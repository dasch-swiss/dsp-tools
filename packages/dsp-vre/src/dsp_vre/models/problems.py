"""Problems of the input or of the server. One `ProblemDetails` holds one issue of one object."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre.models.contexts import Context
    from dsp_vre.models.problem_types import ProblemType


@dataclass(frozen=True, kw_only=True)
class ProblemDetails:
    """
    One issue of one object. An object with several issues has several `ProblemDetails` objects.

    `detail` says what is wrong. `context` says where.
    `context` is `None` if the object does not know its owner, for example `Labels`. `validate()` of the owner sets it.
    """

    detail: ProblemType
    context: Context | None = None

    def to_string(self) -> str:
        if self.context is None:
            return self.detail.to_string()
        return f"{self.context.to_string()}: {self.detail.to_string()}"

    def to_json(self) -> str:
        context = None if self.context is None else json.loads(self.context.to_json())
        detail = json.loads(self.detail.to_json())
        return json.dumps({"detail": detail, "context": context}, sort_keys=True)
