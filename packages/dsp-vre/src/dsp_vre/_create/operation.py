"""One operation on a project that exists: read the project, validate the input, then write its steps."""

from __future__ import annotations

from collections.abc import Callable
from collections.abc import Iterable

from dsp_vre._create import writes
from dsp_vre._create.existing import read_project_on_server
from dsp_vre._create.progress import ignore_event
from dsp_vre._create.to_parsed import ProjectIris
from dsp_vre._create.to_result import StepResult
from dsp_vre._create.to_result import to_result
from dsp_vre._create.validation import input_problems
from dsp_vre._server_errors import SERVER_ERRORS
from dsp_vre._server_errors import server_problem
from dsp_vre.models.complete_input import ProjectInput
from dsp_vre.models.contexts import ProjectContext
from dsp_vre.models.problem_types import NotFound
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.results import Failure
from dsp_vre.models.results import ProgressEvent
from dsp_vre.models.results import Result
from dsp_vre.models.results import Success
from dsp_vre.models.session import Session


def write_to_project(
    session: Session,
    project_input: ProjectInput,
    write: Callable[[writes.WriteContext], Iterable[StepResult]],
    on_progress: Callable[[ProgressEvent], None] | None,
    *,
    dry_run: bool = False,
) -> Result:
    """
    The project must exist. An invalid input is a `Failure` and writes nothing.
    `write` yields each step when it is complete.
    A server error before the first write is a `Failure`. During the writes, it stops the run with a
    `PartialSuccess` that names the complete steps.
    """
    shortcode = project_input.shortcode
    try:
        on_server = read_project_on_server(session, shortcode)
    except SERVER_ERRORS as error:
        return Failure(problems=(server_problem(error, session.server),))
    if on_server.project_iri is None:
        return Failure(problems=(ProblemDetails(detail=NotFound(), context=ProjectContext(shortcode=shortcode)),))
    if problems := input_problems(project_input, on_server.existing):
        return Failure(problems=problems)
    if dry_run:
        return Success()
    ctx = writes.WriteContext(
        session=session,
        project_iri=on_server.project_iri,
        project_input=project_input,
        existing=on_server.existing,
        member_usernames=on_server.member_usernames,
        iris=ProjectIris(server=session.server, shortcode=shortcode),
        send=on_progress or ignore_event,
    )
    done: list[StepResult] = []
    try:
        for step in write(ctx):
            done.append(step)
    except SERVER_ERRORS as error:
        done.append(StepResult(failed=(server_problem(error, session.server),)))
    return to_result(done)
