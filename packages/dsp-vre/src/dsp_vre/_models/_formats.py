"""The formats of the names and identifiers, as in the JSON project file of dsp-tools."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from dsp_vre._models.problem_types import EmptyValue
from dsp_vre._models.problem_types import InvalidFormat
from dsp_vre._models.problems import ProblemDetails

if TYPE_CHECKING:
    from dsp_vre._models.contexts import Context

NCNAME = re.compile(r"[a-zA-Z_][\w.-]*")
SHORTCODE = re.compile(r"[0-9A-F]{4}")
LONGNAME = re.compile(r".{3,256}")
SHORTNAME = re.compile(r"[a-zA-Z][a-zA-Z0-9_-]{2,19}")
USERNAME = re.compile(r"(?=.{3,50}$)(?![_.-])(?!.*[_.-]{2})[a-zA-Z0-9._-]+(?<![_.-])")
EMAIL = re.compile(
    r"[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?"
    r"(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*"
)
IRI = re.compile(r"https?://.+")
GROUP_NAME = re.compile(r"[-\w .]+")


def format_problems(
    value: str, pattern: re.Pattern[str], field: str, context: Context | None
) -> tuple[ProblemDetails, ...]:
    """One `InvalidFormat` if the complete `value` does not match `pattern`."""
    if pattern.fullmatch(value):
        return ()
    return (ProblemDetails(detail=InvalidFormat(field=field, value=value), context=context),)


def empty_problems(value: str | None, field: str, context: Context | None) -> tuple[ProblemDetails, ...]:
    """One `EmptyValue` if `value` has only whitespace. `None` is an absent value, not an empty one."""
    if value is None or value.strip():
        return ()
    return (ProblemDetails(detail=EmptyValue(field=field), context=context),)


def empty_item_problems(values: tuple[str, ...], field: str, context: Context | None) -> tuple[ProblemDetails, ...]:
    """One `EmptyValue` for each item of `values` that has only whitespace."""
    return tuple(problem for value in values for problem in empty_problems(value, field, context))
