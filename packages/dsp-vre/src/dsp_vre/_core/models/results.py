"""The result of an operation: a success with a value, or a failure with a problem."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
from typing import Never
from typing import Protocol
from typing import runtime_checkable

if TYPE_CHECKING:
    from dsp_vre._core.models.errors import DefectError
    from dsp_vre._core.models.errors import ExpectationFailedError
    from dsp_vre._core.models.report import Report
    from dsp_vre._models.contexts import Context


class Problem(Protocol):
    """A reason why an operation or a step has no success. Each kind of problem is a class of its own."""

    @property
    def context(self) -> Context:
        """
        The item that the problem is about.

        Returns:
            The context of the item.
        """
        ...

    def to_string(self) -> str:
        """
        The problem as text, for a message.

        Returns:
            The problem as text.
        """
        ...

    def to_error(self) -> ExpectationFailedError | DefectError:
        """
        The exception that `expect()` raises for the problem.

        Returns:
            The exception of the kind of the problem. For a run that a defect stopped, the defect.
        """
        ...


@runtime_checkable
class _CanHoldProblems(Protocol):
    def _first_problem(self) -> Problem | None: ...


@dataclass(frozen=True)
class Success[A]:
    """
    The operation or the step has a value.

    Attributes:
        value: The value, for example the session of [`connect`][dsp_vre.vre_session.connect].
    """

    value: A

    def expect(self) -> A:
        """
        Give the value. If the value is a report that holds failures, raise the exception of the first one.
        The run ended before: it tried each step that did not need a failed step.
        For a [`DataModelPreview`][dsp_vre.vre_data_model.DataModelPreview] that holds problems, raise the exception
        of the first one.

        Returns:
            The value. A report has no failures, and a preview has no problems.
        """
        if isinstance(self.value, _CanHoldProblems) and (problem := self.value._first_problem()) is not None:
            _raise(problem.to_error())
        return self.value

    def expect_report[D: Done, P: Problem](self: Success[Report[D, P]]) -> Report[D, P]:
        """
        Give the report, also if it holds failures. Only the result of an operation that writes has a report.

        Returns:
            The report.
        """
        return self.value


@dataclass(frozen=True)
class Failure[B: Problem]:
    """
    The operation or the step has no value.

    Attributes:
        problem: The reason.
    """

    problem: B

    def expect(self) -> Never:
        """
        Raise the exception for the kind of the problem. For [`Stopped`][dsp_vre.vre_results.Stopped], raise the defect.
        The exception of a defect does not hold the report. If you need the report, read it from `problem` first.

        Returns:
            Never.
        """
        _raise(self.problem.to_error())

    def expect_report(self) -> Never:
        """
        Do the same as `expect()`, because a failure is no report.

        Returns:
            Never.
        """
        self.expect()


def _raise(error: Exception) -> Never:
    raise error


type Result[A, B: Problem] = Success[A] | Failure[B]
"""The result of an operation or of a step: a success with an `A`, or a failure with one of the problems `B`."""


@dataclass(frozen=True, kw_only=True)
class Created:
    """
    A step wrote an item.

    Attributes:
        context: The item.
        iri: The IRI of the item on the server.
    """

    context: Context
    iri: str

    def to_string(self) -> str:
        """
        The success as text, for a message.

        Returns:
            The success as text.
        """
        return f"{self.context.to_string()}: created."


@dataclass(frozen=True, kw_only=True)
class Written:
    """
    A step wrote something that has no IRI, for example a setting.

    Attributes:
        context: What the step wrote.
    """

    context: Context

    def to_string(self) -> str:
        """
        The success as text, for a message.

        Returns:
            The success as text.
        """
        return f"{self.context.to_string()}: written."


@dataclass(frozen=True, kw_only=True)
class Existing:
    """
    The item was on the server before the step. The step did not change it.
    The reference of the operation tells if it compares the item with the input.

    Attributes:
        context: The item.
        iri: The IRI of the item on the server. `None` if the item has no IRI or the operation did not read it.
    """

    context: Context
    iri: str | None = None

    def to_string(self) -> str:
        """
        The success as text, for a message.

        Returns:
            The success as text.
        """
        return f"{self.context.to_string()}: exists on the server, not changed."


type Done = Created | Written | Existing
"""What a successful step can give."""
