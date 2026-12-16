"""
The problem union of an operation. mypy checks this module: it rejects a problem kind outside the union.
If mypy accepts the kind outside the union, the `type: ignore` is unused, and mypy fails with `warn_unused_ignores`.
"""

from dsp_vre.vre_results import AlreadyExists
from dsp_vre.vre_results import BadCredentials
from dsp_vre.vre_results import CreateProjectProblem
from dsp_vre.vre_results import Failure
from dsp_vre.vre_results import ProblemDetails


def _kind_outside_the_union() -> Failure[CreateProjectProblem]:
    return Failure(problems=(ProblemDetails(detail=BadCredentials()),))  # type: ignore[arg-type]


def test_failure_with_a_kind_of_the_union() -> None:
    problem = ProblemDetails(detail=AlreadyExists())
    failure: Failure[CreateProjectProblem] = Failure(problems=(problem,))
    assert failure.problems == (problem,)


def test_union_is_not_checked_at_runtime() -> None:
    assert len(_kind_outside_the_union().problems) == 1
