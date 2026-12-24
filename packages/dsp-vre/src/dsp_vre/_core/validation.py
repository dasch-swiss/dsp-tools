"""The end of the check of the input, before the first request."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from dsp_vre._core.models.problems import InvalidInput
from dsp_vre._core.models.results import Failure

if TYPE_CHECKING:
    from collections.abc import Iterable

    from dsp_vre._models.contexts import Context
    from dsp_vre._models.problems import ProblemDetails


def invalid_input(context: Context, problems: Iterable[ProblemDetails]) -> Failure[InvalidInput] | None:
    """
    The failure for all problems of the input at once. `None` if the input has none.
    A problem without a context gets the one of the input.
    """
    found = tuple(x if x.context is not None else replace(x, context=context) for x in problems)
    return Failure(InvalidInput(context=context, problems=found)) if found else None
