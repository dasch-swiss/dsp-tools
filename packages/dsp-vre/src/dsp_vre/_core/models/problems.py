"""
The kinds of problems that an operation returns.

Each kind is final, and has one exception in `errors.py`, which `to_error()` gives.
[`Stopped`][dsp_vre.vre_results.Stopped] is the exception: it gives the defect that stopped the run.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING
from typing import final

from dsp_vre._core.models.errors import AlreadyExistsError
from dsp_vre._core.models.errors import BadCredentialsError
from dsp_vre._core.models.errors import ConflictError
from dsp_vre._core.models.errors import InvalidInputError
from dsp_vre._core.models.errors import MissingRightError
from dsp_vre._core.models.errors import NotAttemptedError
from dsp_vre._core.models.errors import NotFoundError
from dsp_vre._core.models.errors import OutcomeUnknownError
from dsp_vre._core.models.errors import RejectedError
from dsp_vre._core.models.errors import UserMismatchError
from dsp_vre._core.models.errors import VisibilityMismatchError

if TYPE_CHECKING:
    from dsp_vre._core.models.errors import DefectError
    from dsp_vre._core.models.report import Report
    from dsp_vre._core.models.results import Done
    from dsp_vre._core.models.results import Problem
    from dsp_vre._models.contexts import Context
    from dsp_vre._models.problems import ProblemDetails


@final
@dataclass(frozen=True, kw_only=True)
class BadCredentials:
    """
    The server did not accept the email and the password. Only [`connect`][dsp_vre.vre_session.connect] returns this
    problem.

    Attributes:
        context: The server.
    """

    context: Context

    def to_string(self) -> str:
        return f"{self.context.to_string()}: the server did not accept the email and the password."

    def to_error(self) -> BadCredentialsError:
        return BadCredentialsError(self)


@final
@dataclass(frozen=True, kw_only=True)
class InvalidInput:
    """
    The input is not valid. The operation wrote nothing.

    Attributes:
        context: The input as a whole, for example the project that it belongs to.
        problems: All problems of the input.
    """

    context: Context
    problems: tuple[ProblemDetails, ...]

    def to_string(self) -> str:
        lines = "\n".join(f"- {x.to_string()}" for x in self.problems)
        return f"{self.context.to_string()}: the input is not valid.\n{lines}"

    def to_error(self) -> InvalidInputError:
        return InvalidInputError(self)


@final
@dataclass(frozen=True, kw_only=True)
class AlreadyExists:
    """
    The item is on the server. The operation did not change it.

    Attributes:
        context: The item.
        iri: The IRI of the item on the server. `None` if the item has no IRI or the operation did not read it.
    """

    context: Context
    iri: str | None = None

    def to_string(self) -> str:
        return f"{self.context.to_string()}: exists on the server."

    def to_error(self) -> AlreadyExistsError:
        return AlreadyExistsError(self)


@final
@dataclass(frozen=True, kw_only=True)
class NotFound:
    """
    An item that the operation needs is not on the server, for example the project.

    Attributes:
        context: The item that is missing.
    """

    context: Context

    def to_string(self) -> str:
        return f"{self.context.to_string()}: does not exist on the server."

    def to_error(self) -> NotFoundError:
        return NotFoundError(self)


class RequiredRole(Enum):
    """
    The lowest role that has the right for an operation. A system admin has each right of a project admin.

    Attributes:
        SYSTEM_ADMIN: An administrator of the server.
        PROJECT_ADMIN: An administrator of the project. The creation of a user needs an administrator of any project.
    """

    SYSTEM_ADMIN = "system admin"
    PROJECT_ADMIN = "project admin"


@final
@dataclass(frozen=True, kw_only=True)
class MissingRight:
    """
    The user of the session has no right for the operation on the item.

    Attributes:
        context: The item.
        needs: The role that has the right. `None` if the operation does not know the role.
    """

    context: Context
    needs: RequiredRole | None = None

    def to_string(self) -> str:
        message = f"{self.context.to_string()}: the user has no right for this operation."
        return message if self.needs is None else f"{message} The operation needs a {self.needs.value}."

    def to_error(self) -> MissingRightError:
        return MissingRightError(self)


@final
@dataclass(frozen=True, kw_only=True)
class Rejected:
    """
    The server rejected the item.

    Attributes:
        context: The item.
        reason: The message of the server.
    """

    context: Context
    reason: str

    def to_string(self) -> str:
        return f"{self.context.to_string()}: the server rejected the item. {self.reason}"

    def to_error(self) -> RejectedError:
        return RejectedError(self)


@final
@dataclass(frozen=True, kw_only=True)
class Conflict:
    """
    Another client changed the data model at the same time. The server did not write the item.

    Call the operation again. The second run writes the item.

    Attributes:
        context: The item.
    """

    context: Context

    def to_string(self) -> str:
        return f"{self.context.to_string()}: not written, because another client changed the data model."

    def to_error(self) -> ConflictError:
        return ConflictError(self)


@final
@dataclass(frozen=True, kw_only=True)
class VisibilityMismatch:
    """
    The class, the property or the files have another visibility on the server. The operation did not change it.

    Attributes:
        context: The visibility of the input.
    """

    context: Context

    def to_string(self) -> str:
        return f"{self.context.to_string()}: the server has another visibility than the input."

    def to_error(self) -> VisibilityMismatchError:
        return VisibilityMismatchError(self)


@final
@dataclass(frozen=True, kw_only=True)
class UserMismatch:
    """
    The username and the email do not belong to one user on the server. For example, another person has the username.
    The operation did not change a user or a membership.

    Attributes:
        context: The user of the input.
        email: The email of the user of the input.
        username_exists: `True` if a user on the server has the username.
        email_exists: `True` if a user on the server has the email.
    """

    context: Context
    email: str
    username_exists: bool
    email_exists: bool

    def to_string(self) -> str:
        if self.username_exists and self.email_exists:
            reason = f"the username and the email {self.email!r} belong to two different users on the server."
        elif self.username_exists:
            reason = f"the user on the server with this username does not have the email {self.email!r}."
        else:
            reason = f"the user on the server with the email {self.email!r} has another username."
        return f"{self.context.to_string()}: {reason}"

    def to_error(self) -> UserMismatchError:
        return UserMismatchError(self)


@final
@dataclass(frozen=True, kw_only=True)
class NotAttempted:
    """
    The operation did not try the step.

    Attributes:
        context: What the step writes.
        blocked_by: The step that blocked this step: this step needs it, and it has no success.
            `None` if a defect stopped the run before this step.
    """

    context: Context
    blocked_by: Context | None

    def to_string(self) -> str:
        if self.blocked_by is None:
            return f"{self.context.to_string()}: not written, because the run stopped before this step."
        return f"{self.context.to_string()}: not written, because it needs {self.blocked_by.to_string()}."

    def to_error(self) -> NotAttemptedError:
        return NotAttemptedError(self)


@final
@dataclass(frozen=True, kw_only=True)
class OutcomeUnknown:
    """
    A defect interrupted the step. It is not known if the server did the write.
    The defect can also come from a read after the server refused the write.

    Attributes:
        context: What the step writes.
    """

    context: Context

    def to_string(self) -> str:
        return f"{self.context.to_string()}: it is not known if the server did the write."

    def to_error(self) -> OutcomeUnknownError:
        return OutcomeUnknownError(self)


@final
@dataclass(frozen=True, kw_only=True)
class Stopped[A: Done, P: Problem]:
    """
    A defect stopped the operation. `expect()` raises `cause`.

    The operation can have written a part of the input. To complete the run, call an operation that accepts items
    that exist, with the same input. Exception: [`set_legal_settings`][dsp_vre.vre_project.set_legal_settings]
    completes the legal settings of a project that the run created.

    Attributes:
        context: The operation as a whole, for example the project that it writes to.
        report: One entry for each step. The interrupted step is [`OutcomeUnknown`][dsp_vre.vre_results.OutcomeUnknown],
            and each step after it is
            [`NotAttempted`][dsp_vre.vre_results.NotAttempted]. The report is empty if the operation had no steps yet.
            Then it wrote nothing.
        cause: The defect.
    """

    context: Context
    report: Report[A, P | OutcomeUnknown]
    cause: DefectError

    def to_string(self) -> str:
        return f"{self.context.to_string()}: the run stopped before its end. {self.cause}"

    def to_error(self) -> DefectError:
        return self.cause
