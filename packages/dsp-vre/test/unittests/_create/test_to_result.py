from dsp_vre._create.models.create_problems import CollectedProblems
from dsp_vre._create.models.create_problems import UploadProblem
from dsp_vre._create.models.create_problems import UploadProblemType
from dsp_vre._create.models.steps import StepResult
from dsp_vre._create.to_result import created_items
from dsp_vre._create.to_result import listed
from dsp_vre._create.to_result import rejections
from dsp_vre._create.to_result import to_result
from dsp_vre._models.contexts import GroupContext
from dsp_vre._models.contexts import UserContext
from dsp_vre._models.problem_types import RejectedByServer
from dsp_vre._models.problems import ProblemDetails
from dsp_vre._models.results import CreatedItem
from dsp_vre._models.results import PartialSuccess
from dsp_vre._models.results import SkippedItem
from dsp_vre._models.results import Success
from dsp_vre._models.results import UpdatedItem

EDITORS = GroupContext(group="editors")
JDOE = UserContext(username="jdoe")


def test_no_problems() -> None:
    assert rejections(listed(None), {}) == ()


def test_only_items_with_an_iri_are_created() -> None:
    assert created_items([(EDITORS, "http://rdfh.ch/groups/1"), (JDOE, None)]) == (
        CreatedItem(context=EDITORS, iri="http://rdfh.ch/groups/1"),
    )


def test_a_problem_gets_the_context_of_its_item() -> None:
    problems = CollectedProblems("header", [UploadProblem("editors", UploadProblemType.GROUP_COULD_NOT_BE_CREATED)])
    assert rejections(listed(problems), {"editors": EDITORS}) == (
        ProblemDetails(detail=RejectedByServer(reason="The group could not be created."), context=EDITORS),
    )


def test_a_problem_of_an_unknown_item_names_the_item_in_the_reason() -> None:
    problems = CollectedProblems("header", [UploadProblem("other", "Server says no")])
    assert rejections(listed(problems), {}) == (
        ProblemDetails(detail=RejectedByServer(reason="other: Server says no")),
    )


def test_steps_without_problems_give_success_in_their_order() -> None:
    steps: list[StepResult[RejectedByServer]] = [
        StepResult(created=(CreatedItem(context=EDITORS, iri="http://rdfh.ch/groups/1"),)),
        StepResult(skipped=(SkippedItem(context=JDOE),)),
    ]
    assert to_result(steps) == Success(
        created=(CreatedItem(context=EDITORS, iri="http://rdfh.ch/groups/1"),), skipped=(SkippedItem(context=JDOE),)
    )


def test_a_step_with_a_problem_gives_partial_success() -> None:
    problem = ProblemDetails(detail=RejectedByServer(reason="no"), context=JDOE)
    steps = [StepResult(created=(CreatedItem(context=EDITORS, iri="i"),)), StepResult(failed=(problem,))]
    assert to_result(steps) == PartialSuccess(created=(CreatedItem(context=EDITORS, iri="i"),), failed=(problem,))


def test_the_updated_items_of_the_steps_are_in_the_result() -> None:
    steps: list[StepResult[RejectedByServer]] = [StepResult(updated=(UpdatedItem(context=JDOE, iri="u"),))]
    assert to_result(steps) == Success(updated=(UpdatedItem(context=JDOE, iri="u"),))
