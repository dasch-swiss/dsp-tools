"""The checks of the input of an operation before the first write."""

from __future__ import annotations

from dsp_vre._complete_input import check_complete_input
from dsp_vre._create.unsupported import unsupported_problems
from dsp_vre._models.complete_input import ExistingItems
from dsp_vre._models.complete_input import ProjectInput
from dsp_vre._models.contexts import ProjectContext
from dsp_vre._models.problem_types import InputProblem
from dsp_vre._models.problems import ProblemDetails


def input_problems(project_input: ProjectInput, existing: ExistingItems) -> tuple[ProblemDetails[InputProblem], ...]:
    """The problems of each item, the problems across the items, and the unsupported features."""
    return (
        _item_problems(project_input)
        + check_complete_input(project_input, existing=existing)
        + unsupported_problems(project_input)
    )


def _item_problems(project_input: ProjectInput) -> tuple[ProblemDetails[InputProblem], ...]:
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
