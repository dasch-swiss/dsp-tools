"""Sort the problems."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre.models.problems import ProblemDetails


def sort_problems(problems: Sequence[ProblemDetails]) -> tuple[ProblemDetails, ...]:
    """
    Sort by the context, then by the detail. A problem without context comes first.

    The contexts sort first by their kind, in the order of the set-up, then by their fields.
    """
    raise NotImplementedError
