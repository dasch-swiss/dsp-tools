"""Builds the `Result` from the outcome of the server code."""

from __future__ import annotations

from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence
from dataclasses import dataclass

from dsp_vre._create.models.create_problems import CollectedProblems
from dsp_vre._create.models.create_problems import CreateProblem
from dsp_vre.models.contexts import Context
from dsp_vre.models.problem_types import RejectedByServer
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.results import CreatedItem
from dsp_vre.models.results import PartialSuccess
from dsp_vre.models.results import SkippedItem
from dsp_vre.models.results import Success
from dsp_vre.models.results import UpdatedItem


@dataclass(frozen=True, kw_only=True)
class StepResult:
    """The outcome of one step of the writes."""

    created: tuple[CreatedItem, ...] = ()
    updated: tuple[UpdatedItem, ...] = ()
    skipped: tuple[SkippedItem, ...] = ()
    failed: tuple[ProblemDetails, ...] = ()


def to_result(steps: Sequence[StepResult]) -> Success | PartialSuccess:
    created = tuple(item for step in steps for item in step.created)
    updated = tuple(item for step in steps for item in step.updated)
    skipped = tuple(item for step in steps for item in step.skipped)
    failed = tuple(problem for step in steps for problem in step.failed)
    if failed:
        return PartialSuccess(created=created, updated=updated, skipped=skipped, failed=failed)
    return Success(created=created, updated=updated, skipped=skipped)


def listed(problems: CollectedProblems | None) -> list[CreateProblem]:
    return [] if problems is None else problems.problems


def rejections(problems: Iterable[CreateProblem], contexts: Mapping[str, Context]) -> tuple[ProblemDetails, ...]:
    """
    One `ProblemDetails` for each problem. `contexts` maps the item that the server code names to its context.
    A problem of an item that is not in `contexts` names the item in its reason.
    """
    return tuple(_rejection(problem, contexts.get(problem.problematic_object)) for problem in problems)


def rejection(reason: str, context: Context) -> ProblemDetails:
    return ProblemDetails(detail=RejectedByServer(reason=reason), context=context)


def created_items(pairs: Iterable[tuple[Context, str | None]]) -> tuple[CreatedItem, ...]:
    """The items that have an IRI on the server."""
    return tuple(CreatedItem(context=context, iri=iri) for context, iri in pairs if iri)


def _rejection(problem: CreateProblem, context: Context | None) -> ProblemDetails:
    reason = str(problem.problem) if context else f"{problem.problematic_object}: {problem.problem}"
    return ProblemDetails(detail=RejectedByServer(reason=reason), context=context)
