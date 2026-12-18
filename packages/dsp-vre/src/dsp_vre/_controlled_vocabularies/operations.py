"""The operation writes controlled vocabularies. Write them before the properties that refer to them."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._controlled_vocabularies.models.controlled_vocabulary import ControlledVocabulary
from dsp_vre._create import writes
from dsp_vre._create.existing import read_controlled_vocabularies
from dsp_vre._create.existing import read_project_iri
from dsp_vre._create.models.steps import StepResult
from dsp_vre._create.models.steps import WriteContext
from dsp_vre._create.progress import ignore_event
from dsp_vre._create.to_result import to_result
from dsp_vre._create.validation import controlled_vocabulary_input_problems
from dsp_vre._models.complete_input import ProjectInput
from dsp_vre._models.results import Failure
from dsp_vre._sequences import to_tuple
from dsp_vre._server_errors import SERVER_ERRORS
from dsp_vre._server_errors import server_problem

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Sequence

    from dsp_vre._models.problem_types import AddControlledVocabularyProblem
    from dsp_vre._models.problem_types import ServerProblem
    from dsp_vre._models.results import ProgressEvent
    from dsp_vre._models.results import Result
    from dsp_vre._models.session import Session


def add_controlled_vocabulary(
    session: Session,
    *,
    shortcode: str,
    controlled_vocabularies: ControlledVocabulary | Sequence[ControlledVocabulary],
    on_progress: Callable[[ProgressEvent], None] | None = None,
) -> Result[AddControlledVocabularyProblem]:
    """
    Add one or more controlled vocabularies to the project. The project must exist.
    A vocabulary exists if a vocabulary of the project has its name. Its nodes are not compared.

    Args:
        session: The session from `connect`.
        shortcode: The shortcode of the project.
        controlled_vocabularies: The controlled vocabularies to add.
        on_progress: A function that gets each progress event. `None` sends no events.

    Returns:
        The result of the run.
    """
    items = (
        (controlled_vocabularies,)
        if isinstance(controlled_vocabularies, ControlledVocabulary)
        else to_tuple(controlled_vocabularies, "controlled_vocabularies")
    )
    project_input = ProjectInput(shortcode=shortcode, controlled_vocabularies=items)
    iri = read_project_iri(session, shortcode)
    if isinstance(iri, Failure):
        return iri
    try:
        existing = read_controlled_vocabularies(session, shortcode)
    except SERVER_ERRORS as error:
        return Failure(problems=(server_problem(error, session.server),))
    if problems := controlled_vocabulary_input_problems(project_input, existing):
        return Failure(problems=problems)
    ctx = WriteContext(
        session=session,
        project_iri=iri,
        project_input=project_input,
        existing=existing,
        send=on_progress or ignore_event,
    )
    step: StepResult[ServerProblem]
    try:
        step, _ = writes.controlled_vocabularies(ctx)
    except SERVER_ERRORS as error:
        step = StepResult(failed=(server_problem(error, session.server),))
    return to_result([step])
