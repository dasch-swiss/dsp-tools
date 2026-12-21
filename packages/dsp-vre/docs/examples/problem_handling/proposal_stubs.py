"""
Stubs of the proposed dsp-vre API of `docs/problem-handling.md`: one `Result`, problems grouped in 4 categories.

`ProblemDetails`, the problem kinds, the contexts and the items do not change.
Thus the stubs use them from `vre_results`.
"""

from collections.abc import Iterator
from dataclasses import dataclass
from itertools import chain

from dsp_vre.vre_results import CreatedItem
from dsp_vre.vre_results import ProblemDetails
from dsp_vre.vre_results import SkippedItem
from dsp_vre.vre_results import UpdatedItem


@dataclass(frozen=True)
class ProblemGroups:
    """The problems of a result, one field for each category."""

    input: tuple[ProblemDetails, ...] = ()
    conflict: tuple[ProblemDetails, ...] = ()
    not_found: tuple[ProblemDetails, ...] = ()
    server: tuple[ProblemDetails, ...] = ()

    def __iter__(self) -> Iterator[ProblemDetails]:
        return chain(self.input, self.conflict, self.not_found, self.server)

    def __len__(self) -> int:
        return sum(1 for _ in self)


@dataclass(frozen=True, kw_only=True)
class Result:
    """The outcome of one operation. `problems` is empty if all items are written or exist."""

    created: tuple[CreatedItem, ...] = ()
    updated: tuple[UpdatedItem, ...] = ()
    skipped: tuple[SkippedItem, ...] = ()
    problems: ProblemGroups = ProblemGroups()

    @property
    def wrote_nothing(self) -> bool:
        return not self.created and not self.updated

    def to_string(self) -> str:
        sections = [
            ("Input", self.problems.input),
            ("Conflict", self.problems.conflict),
            ("Not found", self.problems.not_found),
            ("Server", self.problems.server),
        ]
        lines = []
        for title, problems in sections:
            if problems:
                lines.append(f"{title}:")
                lines.extend(f"    {problem.to_string()}" for problem in problems)
        if self.skipped:
            lines.append("Skipped (exists on the server, not compared with the input):")
            lines.extend(f"    {item.context.to_string()}" for item in self.skipped)
        return "\n".join(lines)
