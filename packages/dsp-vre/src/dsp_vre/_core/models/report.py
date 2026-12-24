"""The report of an operation that writes, and its progress events."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from dsp_vre._core.models.results import Failure
from dsp_vre._core.models.results import Success

if TYPE_CHECKING:
    from dsp_vre._core.models.problems import NotAttempted
    from dsp_vre._core.models.problems import OutcomeUnknown
    from dsp_vre._core.models.results import Done
    from dsp_vre._core.models.results import Problem
    from dsp_vre._core.models.results import Result
    from dsp_vre._models.contexts import Context


@dataclass(frozen=True, kw_only=True)
class Entry[R: Result[Done, Problem]]:
    """
    One step of the run.

    Attributes:
        step: What the step writes.
        item: The item of the input that the step belongs to. One item can have several steps.
        outcome: The result of the step. The context of a problem can differ from `step`: it names what is wrong,
            for example a group that is missing.
    """

    step: Context
    item: Context
    outcome: R

    def to_string(self) -> str:
        """
        The outcome as text, for a message.

        Returns:
            The text of the value or of the problem.
        """
        if isinstance(self.outcome, Success):
            return self.outcome.value.to_string()
        return self.outcome.problem.to_string()


@dataclass(frozen=True)
class Report[A: Done, P: Problem]:
    """
    What an operation wrote: one entry for each step, in the order of the run.
    `A` is what a step can give, and `P` is what can go wrong. Each report can also hold
    [`NotAttempted`][dsp_vre.vre_results.NotAttempted].

    Attributes:
        entries: One entry for each step.
    """

    entries: tuple[Entry[Result[A, P | NotAttempted]], ...]

    @property
    def succeeded(self) -> tuple[A, ...]:
        """
        The values of the steps that succeeded.

        Returns:
            One value for each success.
        """
        return tuple(x.outcome.value for x in self.entries if isinstance(x.outcome, Success))

    @property
    def failed(self) -> tuple[P | NotAttempted, ...]:
        """
        The problems of the steps that failed.

        Returns:
            One problem for each failure.
        """
        return tuple(x.outcome.problem for x in self.entries if isinstance(x.outcome, Failure))

    @property
    def failures(self) -> tuple[Entry[Failure[P | NotAttempted]], ...]:
        """
        The entries of the steps that failed. `failed` holds only their problems.

        Returns:
            One entry for each failure.
        """
        return tuple(
            Entry(step=x.step, item=x.item, outcome=x.outcome) for x in self.entries if isinstance(x.outcome, Failure)
        )

    @property
    def items(self) -> tuple[Context, ...]:
        """
        The items of the input that have an entry.

        Returns:
            Each item one time, in the order of the run.
        """
        return tuple(dict.fromkeys(x.item for x in self.entries))

    def of(self, item: Context) -> Report[A, P]:
        """
        Select the entries of one item of the input.

        Args:
            item: The context of the item.

        Returns:
            A report with the entries of the item. It is empty if the item has no entry.
        """
        return Report(tuple(x for x in self.entries if x.item == item))

    def is_complete(self, item: Context) -> bool:
        """
        Tell if each step of an item succeeded.

        Args:
            item: The context of the item.

        Returns:
            `False` if a step failed, or if the item has no entry.
        """
        entries = self.of(item).entries
        return bool(entries) and all(isinstance(x.outcome, Success) for x in entries)

    def to_string(self) -> str:
        """
        The report as text, for a message.

        Returns:
            The text of each entry on a new line, in the order of the run. It is empty if the report has no entry.
        """
        return "\n".join(x.to_string() for x in self.entries)

    def _first_problem(self) -> P | NotAttempted | None:
        return next(iter(self.failed), None)


@dataclass(frozen=True, kw_only=True)
class Progress[A: Done, P: Problem]:
    """
    The event after each step. Each entry of the report has one event, also a step that the operation did not try.

    Attributes:
        done: The number of steps that are done, with this step.
        total: The number of steps of the run.
        entry: The entry of the step.
    """

    done: int
    total: int
    entry: Entry[Result[A, P | NotAttempted | OutcomeUnknown]]
