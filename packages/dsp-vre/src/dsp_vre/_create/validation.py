"""The checks of the input of an operation before the first write."""

from __future__ import annotations

from dsp_vre._complete_input import check_complete_input
from dsp_vre._create.unsupported import unsupported_problems
from dsp_vre._models.complete_input import ExistingItems
from dsp_vre._models.complete_input import ProjectInput
from dsp_vre._models.problems import ProblemDetails


def input_problems(project_input: ProjectInput, existing: ExistingItems) -> tuple[ProblemDetails, ...]:
    """The problems of each item, the problems across the items, and the unsupported features."""
    return (
        _item_problems(project_input)
        + check_complete_input(project_input, existing=existing)
        + unsupported_problems(project_input)
    )


def _item_problems(project_input: ProjectInput) -> tuple[ProblemDetails, ...]:
    items = (
        *project_input.controlled_vocabularies,
        *project_input.data_models,
        *project_input.classes,
        *project_input.properties,
    )
    return tuple(problem for item in items for problem in item.validate())
