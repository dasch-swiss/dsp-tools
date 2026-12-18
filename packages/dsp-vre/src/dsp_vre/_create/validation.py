"""The checks of the input of an operation before the first write, one function for each operation."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._complete_input import controlled_vocabulary_problems
from dsp_vre._complete_input import data_model_problems
from dsp_vre._complete_input import group_problems
from dsp_vre._create.unsupported import unsupported_problems

if TYPE_CHECKING:
    from dsp_vre._models.complete_input import ExistingItems
    from dsp_vre._models.complete_input import ProjectInput
    from dsp_vre._models.problem_types import ControlledVocabularyInputProblem
    from dsp_vre._models.problem_types import DataModelCompleteProblem
    from dsp_vre._models.problem_types import DataModelInputProblem
    from dsp_vre._models.problem_types import DuplicateName
    from dsp_vre._models.problem_types import GroupProblem
    from dsp_vre._models.problem_types import NotSupportedYet
    from dsp_vre._models.problems import ProblemDetails


def data_model_input_problems(
    project_input: ProjectInput, existing: ExistingItems
) -> tuple[ProblemDetails[DataModelInputProblem | DataModelCompleteProblem | NotSupportedYet], ...]:
    """The problems of the data models, classes and properties: of each item, across the items, unsupported."""
    items = (*project_input.data_models, *project_input.classes, *project_input.properties)
    return (
        *(problem for item in items for problem in item.validate()),
        *data_model_problems(project_input, existing=existing),
        *unsupported_problems(project_input),
    )


def controlled_vocabulary_input_problems(
    project_input: ProjectInput, existing: ExistingItems
) -> tuple[ProblemDetails[ControlledVocabularyInputProblem], ...]:
    """The problems of the controlled vocabularies: of each vocabulary and across the vocabularies."""
    return (
        *(problem for item in project_input.controlled_vocabularies for problem in item.validate()),
        *controlled_vocabulary_problems(project_input, existing=existing),
    )


def group_input_problems(project_input: ProjectInput) -> tuple[ProblemDetails[GroupProblem | DuplicateName], ...]:
    """The problems of the groups: of each group and across the groups."""
    return (
        *(problem for item in project_input.groups for problem in item.validate()),
        *group_problems(project_input),
    )
