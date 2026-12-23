"""What the validation of a data model against the server finds."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre._core.models.problems import MissingRight
    from dsp_vre._core.models.problems import VisibilityMismatch
    from dsp_vre._models.contexts import Context


@dataclass(frozen=True, kw_only=True)
class DataModelPreview:
    """
    What [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] would do with a valid input.
    Each write is in `missing`, in `existing`, or has a problem in `problems`. The contexts are the ones that `step`
    has in the report, and they have the order of the run.

    Attributes:
        missing: The writes that the server does not have. If the user cannot read the visibilities, `missing` has
            the visibility of each private item, also if the server has this visibility.
        existing: What the operation would report as [`Existing`][dsp_vre.vre_results.Existing].
        problems: The problems that the check finds.
            [`VisibilityMismatch`][dsp_vre.vre_results.VisibilityMismatch]: an item has another visibility on the
            server. [`MissingRight`][dsp_vre.vre_results.MissingRight]: the user has no right to write what is in
            `missing`. This is one problem for the project, not one for each write.
    """

    missing: tuple[Context, ...]
    existing: tuple[Context, ...]
    problems: tuple[MissingRight | VisibilityMismatch, ...]

    def _first_problem(self) -> MissingRight | VisibilityMismatch | None:
        return next(iter(self.problems), None)
