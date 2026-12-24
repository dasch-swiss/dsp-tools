"""
The exceptions of the package. In the public interface, they come only out of `expect()` and `expect_report()`.

The two branches never mix. `dsp_vre.clients.exceptions` has other classes with the names
[`BadCredentialsError`][dsp_vre.vre_results.BadCredentialsError] and
[`InvalidInputError`][dsp_vre.vre_results.InvalidInputError]. A module that needs both kinds imports the module of the
clients, not the names.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre.clients.exceptions import DspVreBaseError
from dsp_vre.clients.exceptions import DspVreUserError

if TYPE_CHECKING:
    from dsp_vre._core.models.problems import AlreadyExists
    from dsp_vre._core.models.problems import BadCredentials
    from dsp_vre._core.models.problems import Conflict
    from dsp_vre._core.models.problems import InvalidInput
    from dsp_vre._core.models.problems import MissingRight
    from dsp_vre._core.models.problems import NotAttempted
    from dsp_vre._core.models.problems import NotFound
    from dsp_vre._core.models.problems import OutcomeUnknown
    from dsp_vre._core.models.problems import Rejected
    from dsp_vre._core.models.problems import UserMismatch
    from dsp_vre._core.models.problems import VisibilityMismatch
    from dsp_vre._core.models.results import Problem


class DefectError(DspVreBaseError):
    """
    The operation could not give an answer. This is the base class of the defects.

    Each direct subclass is a category, which says what the caller can do next.
    """


class ConnectionLostError(DefectError):
    """
    The server gave no answer. It is not known if the server did a write.

    Check the connection and call the operation again.
    """


class NotLoggedInError(DefectError):
    """
    The server did not accept the login of the session.

    Log in again and call the operation with the new session.
    """


class ServerError(DefectError):
    """
    The server reported an error of its own. It is not known if the server did a write.

    Call the operation again. A new attempt can help, but not if the cause is a bug of the server.
    """


class InternalError(DefectError):
    """
    The package does not understand the answer of the server. This is the base class of these defects.

    A new attempt does not help. Report the problem, or update the package.
    """


class UnexpectedStatusError(InternalError):
    """The package does not expect the status code of the answer."""


class MalformedAnswerError(InternalError):
    """The package cannot read the answer. If the request was a write, the server can have done it."""


class UnsupportedDataError(InternalError):
    """The server has data that the package does not know, for example an unknown license."""


class ExpectationFailedError(DspVreUserError):
    """
    The operation answered with a problem, and the caller called `expect()` or `expect_report()`.
    Each kind of problem has one subclass. An `except` for this class catches all kinds.

    Args:
        problem: The problem.

    Attributes:
        problem: The problem. In a subclass, it has the type of the kind.
    """

    problem: Problem

    def __init__(self, problem: Problem) -> None:
        super().__init__(problem.to_string())
        self.problem = problem


class AlreadyExistsError(ExpectationFailedError):
    """
    The item is on the server.

    Attributes:
        problem: The problem.
    """

    problem: AlreadyExists


class BadCredentialsError(ExpectationFailedError):
    """
    The server did not accept the email and the password.

    Attributes:
        problem: The problem.
    """

    problem: BadCredentials


class ConflictError(ExpectationFailedError):
    """
    Another client changed the data model during the write.

    Attributes:
        problem: The problem.
    """

    problem: Conflict


class InvalidInputError(ExpectationFailedError):
    """
    The input is not valid.

    Attributes:
        problem: The problem, with the list of all problems of the input.
    """

    problem: InvalidInput


class MissingRightError(ExpectationFailedError):
    """
    The user of the session has no right for the operation.

    Attributes:
        problem: The problem.
    """

    problem: MissingRight


class NotAttemptedError(ExpectationFailedError):
    """
    The operation did not try the step. Only `expect()` on the outcome of one entry raises this exception.

    Attributes:
        problem: The problem.
    """

    problem: NotAttempted


class NotFoundError(ExpectationFailedError):
    """
    An item that the operation needs is not on the server.

    Attributes:
        problem: The problem.
    """

    problem: NotFound


class VisibilityMismatchError(ExpectationFailedError):
    """
    The item has another visibility on the server.

    Attributes:
        problem: The problem.
    """

    problem: VisibilityMismatch


class OutcomeUnknownError(ExpectationFailedError):
    """
    A defect interrupted the step. Only `expect()` on the outcome of one entry raises this exception.

    Attributes:
        problem: The problem.
    """

    problem: OutcomeUnknown


class RejectedError(ExpectationFailedError):
    """
    The server rejected the item.

    Attributes:
        problem: The problem.
    """

    problem: Rejected


class UserMismatchError(ExpectationFailedError):
    """
    The username and the email do not belong to one user on the server.

    Attributes:
        problem: The problem.
    """

    problem: UserMismatch
