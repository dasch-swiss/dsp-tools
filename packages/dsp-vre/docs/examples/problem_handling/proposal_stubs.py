"""
Stubs of the proposed dsp-vre API of `docs/problem-handling.md`. Only the parts that `proposal.py` uses.

`ProblemDetails`, the problem kinds and the contexts do not change. Thus the stubs use them from `vre_results`.
"""

from dataclasses import dataclass

from dsp_vre.vre_results import CreatedItem
from dsp_vre.vre_results import ProblemDetails


@dataclass(frozen=True)
class ProblemGroups:
    """The problems of a result, one field for each category."""

    input: tuple[ProblemDetails, ...] = ()
    conflict: tuple[ProblemDetails, ...] = ()
    not_found: tuple[ProblemDetails, ...] = ()
    server: tuple[ProblemDetails, ...] = ()

    def __bool__(self) -> bool:
        return any((self.input, self.conflict, self.not_found, self.server))


@dataclass(frozen=True, kw_only=True)
class Result:
    """The outcome of one operation. `problems` is empty if all items are written or exist."""

    created: tuple[CreatedItem, ...] = ()
    problems: ProblemGroups = ProblemGroups()
