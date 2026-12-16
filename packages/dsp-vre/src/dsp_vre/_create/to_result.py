"""Builds the `Result` from the outcome of the server code."""

from __future__ import annotations

from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence

from dsp_vre._create.models.create_problems import CollectedProblems
from dsp_vre._create.models.create_problems import CreateProblem
from dsp_vre._create.models.steps import StepResult
from dsp_vre._models.contexts import Context
from dsp_vre._models.problem_types import ProblemType
from dsp_vre._models.problem_types import RejectedByServer
from dsp_vre._models.problems import ProblemDetails
from dsp_vre._models.results import CreatedItem
from dsp_vre._models.results import PartialSuccess
from dsp_vre._models.results import Success


def to_result[P: ProblemType](steps: Sequence[StepResult[P]]) -> Success | PartialSuccess[P]:
    created = tuple(item for step in steps for item in step.created)
    updated = tuple(item for step in steps for item in step.updated)
    skipped = tuple(item for step in steps for item in step.skipped)
    failed = tuple(problem for step in steps for problem in step.failed)
    if failed:
        return PartialSuccess(created=created, updated=updated, skipped=skipped, failed=failed)
    return Success(created=created, updated=updated, skipped=skipped)


def listed(problems: CollectedProblems | None) -> list[CreateProblem]:
    return [] if problems is None else problems.problems


def rejections(
    problems: Iterable[CreateProblem], contexts: Mapping[str, Context]
) -> tuple[ProblemDetails[RejectedByServer], ...]:
    """
    One `ProblemDetails` for each problem. `contexts` maps the item that the server code names to its context.
    A problem of an item that is not in `contexts` names the item in its reason.
    """
    return tuple(_rejection(problem, contexts.get(problem.problematic_object)) for problem in problems)


def rejection(reason: str, context: Context) -> ProblemDetails[RejectedByServer]:
    return ProblemDetails(detail=RejectedByServer(reason=reason), context=context)


def created_items(pairs: Iterable[tuple[Context, str | None]]) -> tuple[CreatedItem, ...]:
    """The items that have an IRI on the server."""
    return tuple(CreatedItem(context=context, iri=iri) for context, iri in pairs if iri)


def _rejection(problem: CreateProblem, context: Context | None) -> ProblemDetails[RejectedByServer]:
    reason = str(problem.problem) if context else f"{problem.problematic_object}: {problem.problem}"
    return ProblemDetails(detail=RejectedByServer(reason=reason), context=context)
