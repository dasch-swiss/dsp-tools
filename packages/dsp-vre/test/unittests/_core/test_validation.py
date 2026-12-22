from dsp_vre._core.models.problems import InvalidInput
from dsp_vre._core.models.results import Failure
from dsp_vre._core.validation import invalid_input
from dsp_vre._models.contexts import GroupContext
from dsp_vre._models.contexts import ProjectContext
from dsp_vre._models.problem_types import EmptyValue
from dsp_vre._models.problems import ProblemDetails

PROJECT = ProjectContext(shortcode="0854")
DETAIL = EmptyValue(field="name")


def test_input_without_problems() -> None:
    assert invalid_input(PROJECT, ()) is None


def test_all_problems_are_in_one_failure_and_each_has_a_context() -> None:
    of_group = ProblemDetails(detail=DETAIL, context=GroupContext(group="editors"))
    assert invalid_input(PROJECT, [ProblemDetails(detail=DETAIL), of_group]) == Failure(
        InvalidInput(context=PROJECT, problems=(ProblemDetails(detail=DETAIL, context=PROJECT), of_group))
    )
