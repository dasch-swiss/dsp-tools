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
from dsp_vre._create.validation import input_problems
from dsp_vre._models.complete_input import ProjectInput
from dsp_vre._models.results import SummaryFailure
from dsp_vre._sequences import to_tuple
from dsp_vre._server_errors import SERVER_ERRORS
from dsp_vre._server_errors import server_problem

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Sequence

    from dsp_vre._models.results import ProgressEvent
    from dsp_vre._models.results import SummaryResult
    from dsp_vre._models.session import Session


def add_controlled_vocabulary(
    session: Session,
    *,
    shortcode: str,
    controlled_vocabularies: ControlledVocabulary | Sequence[ControlledVocabulary],
    on_progress: Callable[[ProgressEvent], None] | None = None,
) -> SummaryResult:
    """
    Add one or more controlled vocabularies to the project. The project must exist.

    A controlled vocabulary exists if a controlled vocabulary of the project has its name.
    The operation does not compare or add the nodes of an existing controlled vocabulary.
    If a node name is already in the project, the result is a [`SummaryFailure`][dsp_vre.vre_results.SummaryFailure].

    If a node fails, its controlled vocabulary is on the server without that node.
    The same call again skips the controlled vocabulary and does not add the missing node.

    Args:
        session: The session from [`connect`][dsp_vre.vre_session.connect].
        shortcode: The shortcode of the project.
        controlled_vocabularies: The controlled vocabularies to add. Build them with `controlled_vocabulary`.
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
    if isinstance(iri, SummaryFailure):
        return iri
    try:
        existing = read_controlled_vocabularies(session, shortcode)
    except SERVER_ERRORS as error:
        return SummaryFailure(problems=(server_problem(error, session.server),))
    if problems := input_problems(project_input, existing):
        return SummaryFailure(problems=problems)
    ctx = WriteContext(
        session=session,
        project_iri=iri,
        project_input=project_input,
        existing=existing,
        send=on_progress or ignore_event,
    )
    try:
        step, _ = writes.controlled_vocabularies(ctx)
    except SERVER_ERRORS as error:
        step = StepResult(failed=(server_problem(error, session.server),))
    return to_result([step])
