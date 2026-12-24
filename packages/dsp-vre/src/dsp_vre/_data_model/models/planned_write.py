"""One write in the plan for a data model, and what the read of the project says about it."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre._core.models.problems import VisibilityMismatch
    from dsp_vre._core.models.results import Existing
    from dsp_vre._core.models.results import Failure
    from dsp_vre._core.models.results import Success
    from dsp_vre._data_model.models.data_model import DataModel
    from dsp_vre._data_model.models.definitions import Definition
    from dsp_vre._data_model.models.visibility import VisibilityDefinition
    from dsp_vre._models.contexts import Context


@dataclass(frozen=True, kw_only=True)
class PlannedWrite:
    """
    `item` is the item of the input that the write belongs to, and `needs` names the writes that come before.
    `known` is the outcome if the read of the project gives it: no request is necessary then.
    `position` is the display position of a cardinality.
    """

    definition: DataModel | Definition | VisibilityDefinition
    item: Context
    needs: tuple[Context, ...] = ()
    known: Success[Existing] | Failure[VisibilityMismatch] | None = None
    position: int | None = None

    @property
    def context(self) -> Context:
        return self.definition.as_context()
