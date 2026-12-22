"""The kinds of problems, their exceptions and the defects."""

from __future__ import annotations

import inspect

import pytest

from dsp_vre._core.models import errors
from dsp_vre._core.models import problems
from dsp_vre._core.models.errors import DefectError
from dsp_vre._core.models.errors import ExpectationFailedError
from dsp_vre._core.models.errors import InternalError
from dsp_vre._core.models.problems import AlreadyExists
from dsp_vre._core.models.problems import BadCredentials
from dsp_vre._core.models.problems import Conflict
from dsp_vre._core.models.problems import InvalidInput
from dsp_vre._core.models.problems import MissingRight
from dsp_vre._core.models.problems import NotAttempted
from dsp_vre._core.models.problems import NotFound
from dsp_vre._core.models.problems import OutcomeUnknown
from dsp_vre._core.models.problems import Rejected
from dsp_vre._core.models.problems import RequiredRole
from dsp_vre._core.models.problems import Stopped
from dsp_vre._core.models.problems import UserMismatch
from dsp_vre._core.models.problems import VisibilityMismatch
from dsp_vre._core.models.report import Report
from dsp_vre._core.models.results import Created
from dsp_vre._core.models.results import Done
from dsp_vre._core.models.results import Existing
from dsp_vre._core.models.results import Failure
from dsp_vre._core.models.results import Problem
from dsp_vre._core.models.results import Written
from dsp_vre._models.contexts import GroupContext
from dsp_vre._models.problem_types import EmptyValue
from dsp_vre._models.problems import ProblemDetails
from dsp_vre.clients.exceptions import DspVreBaseError
from dsp_vre.clients.exceptions import DspVreInternalError
from dsp_vre.clients.exceptions import DspVreUserError

ITEM = GroupContext(group="editors")
NAME = ITEM.to_string()
INPUT_PROBLEM = ProblemDetails(detail=EmptyValue(field="name"), context=ITEM)

# one problem of each kind, with its text
PROBLEMS: list[tuple[Problem, str]] = [
    (AlreadyExists(context=ITEM, iri="iri"), f"{NAME}: exists on the server."),
    (BadCredentials(context=ITEM), f"{NAME}: the server did not accept the email and the password."),
    (Conflict(context=ITEM), f"{NAME}: not written, because another client changed the data model."),
    (
        InvalidInput(context=ITEM, problems=(INPUT_PROBLEM, INPUT_PROBLEM)),
        f"{NAME}: the input is not valid.\n- {INPUT_PROBLEM.to_string()}\n- {INPUT_PROBLEM.to_string()}",
    ),
    (MissingRight(context=ITEM), f"{NAME}: the user has no right for this operation."),
    (
        MissingRight(context=ITEM, needs=RequiredRole.SYSTEM_ADMIN),
        f"{NAME}: the user has no right for this operation. The operation needs a system admin.",
    ),
    (
        NotAttempted(context=ITEM, blocked_by=GroupContext(group="readers")),
        f"{NAME}: not written, because it needs {GroupContext(group='readers').to_string()}.",
    ),
    (
        NotAttempted(context=ITEM, blocked_by=None),
        f"{NAME}: not written, because the run stopped before this step.",
    ),
    (NotFound(context=ITEM), f"{NAME}: does not exist on the server."),
    (VisibilityMismatch(context=ITEM), f"{NAME}: the server has another visibility than the input."),
    (OutcomeUnknown(context=ITEM), f"{NAME}: it is not known if the server did the write."),
    (Rejected(context=ITEM, reason="Too long."), f"{NAME}: the server rejected the item. Too long."),
    (
        UserMismatch(context=ITEM, email="a@b.ch", username_exists=True, email_exists=False),
        f"{NAME}: the user on the server with this username does not have the email 'a@b.ch'.",
    ),
    (
        UserMismatch(context=ITEM, email="a@b.ch", username_exists=False, email_exists=True),
        f"{NAME}: the user on the server with the email 'a@b.ch' has another username.",
    ),
    (
        UserMismatch(context=ITEM, email="a@b.ch", username_exists=True, email_exists=True),
        f"{NAME}: the username and the email 'a@b.ch' belong to two different users on the server.",
    ),
]


def _kinds() -> dict[str, type]:
    """Each kind of problem except `Stopped`, which gives its defect and no exception of its own."""
    classes = inspect.getmembers(problems, inspect.isclass)
    return {
        name: x
        for name, x in classes
        if x.__module__ == problems.__name__ and hasattr(x, "to_error") and x is not Stopped
    }


def test_each_kind_is_final() -> None:
    assert [x for x in (*_kinds().values(), Stopped) if not getattr(x, "__final__", False)] == []


def test_each_kind_has_one_exception_and_each_exception_has_one_kind() -> None:
    exceptions = {x.__name__: x for x in ExpectationFailedError.__subclasses__()}
    assert sorted(exceptions) == sorted(f"{name}Error" for name in _kinds())
    assert {name: x.__annotations__ for name, x in exceptions.items()} == {
        f"{name}Error": {"problem": name} for name in _kinds()
    }


def test_the_examples_cover_each_kind() -> None:
    assert {type(x) for x, _ in PROBLEMS} == set(_kinds().values())


@pytest.mark.parametrize("method", ["expect", "expect_report"])
@pytest.mark.parametrize(("problem", "text"), PROBLEMS, ids=lambda x: type(x).__name__)
def test_a_failure_raises_the_exception_of_its_kind(problem: Problem, text: str, method: str) -> None:
    with pytest.raises(ExpectationFailedError) as error:
        getattr(Failure(problem), method)()
    assert type(error.value).__name__ == f"{type(problem).__name__}Error"
    assert error.value.problem is problem
    assert str(error.value) == problem.to_string() == text


@pytest.mark.parametrize(
    ("value", "text"),
    [
        (Created(context=ITEM, iri="iri"), f"{NAME}: created."),
        (Written(context=ITEM), f"{NAME}: written."),
        (Existing(context=ITEM, iri="iri"), f"{NAME}: exists on the server, not changed."),
        (Existing(context=ITEM), f"{NAME}: exists on the server, not changed."),
    ],
)
def test_the_text_of_a_success(value: Done, text: str) -> None:
    assert value.to_string() == text


def test_a_stopped_run_raises_its_defect() -> None:
    defect = errors.ConnectionLostError("No answer.")
    stopped: Stopped[Done, Rejected] = Stopped(context=ITEM, report=Report(()), cause=defect)
    with pytest.raises(errors.ConnectionLostError) as error:
        Failure(stopped).expect()
    assert error.value is defect
    assert stopped.to_string() == f"{NAME}: the run stopped before its end. No answer."


def test_the_two_branches_of_the_exceptions() -> None:
    assert ExpectationFailedError.__bases__ == (DspVreUserError,)
    assert DefectError.__bases__ == (DspVreBaseError,)
    assert not issubclass(DefectError, DspVreUserError | DspVreInternalError)
    assert set(DefectError.__subclasses__()) == {
        errors.ConnectionLostError,
        errors.NotLoggedInError,
        errors.ServerError,
        InternalError,
    }
    assert set(InternalError.__subclasses__()) == {
        errors.UnexpectedStatusError,
        errors.MalformedAnswerError,
        errors.UnsupportedDataError,
    }


def test_the_problem_of_an_exception_has_the_type_of_the_kind() -> None:
    with pytest.raises(errors.AlreadyExistsError) as error:
        Failure(AlreadyExists(context=ITEM, iri="iri")).expect()
    problem: AlreadyExists = error.value.problem  # mypy checks the type
    assert problem.iri == "iri"
