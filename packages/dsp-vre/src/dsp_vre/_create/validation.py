"""The checks of a run before the first write."""

from __future__ import annotations

from dataclasses import dataclass

from dsp_vre._create.models.server_project_info import ProjectOnServer
from dsp_vre._create.unsupported import unsupported_problems
from dsp_vre.complete_input import check_complete_input
from dsp_vre.models.complete_input import ExistingItems
from dsp_vre.models.complete_input import ProjectInput
from dsp_vre.models.contexts import ProjectContext
from dsp_vre.models.problem_types import AlreadyExists
from dsp_vre.models.problem_types import NotFound
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.project.models.legal_settings import ProjectLegalSettings
from dsp_vre.project.models.project import Project


@dataclass(frozen=True, kw_only=True)
class RunInput:
    """The input of one run. `project` is the new project of `set_up_project()`, `None` for `add_to_project()`."""

    project: Project | None
    project_input: ProjectInput
    legal_settings: ProjectLegalSettings | None = None


def validation_problems(run: RunInput, on_server: ProjectOnServer) -> tuple[ProblemDetails, ...]:
    return (
        _existence_problems(run, on_server)
        + _settings_problems(run)
        + input_problems(run.project_input, on_server.existing)
    )


def input_problems(project_input: ProjectInput, existing: ExistingItems) -> tuple[ProblemDetails, ...]:
    """The problems of each item, the problems across the items, and the unsupported features."""
    return (
        _item_problems(project_input)
        + check_complete_input(project_input, existing=existing)
        + unsupported_problems(project_input)
    )


def _existence_problems(run: RunInput, on_server: ProjectOnServer) -> tuple[ProblemDetails, ...]:
    context = ProjectContext(shortcode=run.project_input.shortcode)
    if run.project is not None and on_server.project_iri is not None:
        return (ProblemDetails(detail=AlreadyExists(), context=context),)
    if run.project is None and on_server.project_iri is None:
        return (ProblemDetails(detail=NotFound(), context=context),)
    return ()


def _settings_problems(run: RunInput) -> tuple[ProblemDetails, ...]:
    context = ProjectContext(shortcode=run.project_input.shortcode)
    project_problems = () if run.project is None else run.project.validate()
    legal_problems = () if run.legal_settings is None else run.legal_settings.validate(context)
    return project_problems + legal_problems


def _item_problems(project_input: ProjectInput) -> tuple[ProblemDetails, ...]:
    context = ProjectContext(shortcode=project_input.shortcode)
    settings = project_input.permission_settings
    settings_problems = () if settings is None else settings.validate(context)
    items = (
        *project_input.controlled_vocabularies,
        *project_input.data_models,
        *project_input.classes,
        *project_input.properties,
        *project_input.groups,
        *project_input.users,
    )
    return (
        settings_problems
        + tuple(problem for item in items for problem in item.validate())
        + tuple(problem for membership in project_input.memberships for problem in membership.validate(context))
    )
