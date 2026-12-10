"""One run of `set_up_project()` or `add_to_project()`: validate, then write in the order of `ProgressStep`."""

from __future__ import annotations

from collections.abc import Callable
from collections.abc import Iterator

from dsp_vre._create import writes
from dsp_vre._create.existing import read_project_on_server
from dsp_vre._create.models.server_project_info import ProjectOnServer
from dsp_vre._create.progress import StepTracker
from dsp_vre._create.progress import ignore_event
from dsp_vre._create.to_parsed import ProjectIris
from dsp_vre._create.to_result import StepResult
from dsp_vre._create.to_result import to_result
from dsp_vre._create.validation import RunInput
from dsp_vre._create.validation import validation_problems
from dsp_vre._server_errors import SERVER_ERRORS
from dsp_vre._server_errors import server_problem
from dsp_vre.models.results import Failure
from dsp_vre.models.results import ProgressEvent
from dsp_vre.models.results import ProgressStep
from dsp_vre.models.results import Result
from dsp_vre.models.results import Success
from dsp_vre.models.session import Session


def run(
    session: Session, run_input: RunInput, *, dry_run: bool, on_progress: Callable[[ProgressEvent], None] | None
) -> Result:
    send = on_progress or ignore_event
    tracker = StepTracker(send=send, step=ProgressStep.VALIDATION, total=1)
    tracker.start()
    try:
        on_server = read_project_on_server(session, run_input.project_input.shortcode)
    except SERVER_ERRORS as error:
        return Failure(problems=(server_problem(error, session.server),))
    problems = validation_problems(run_input, on_server)
    tracker.item_done()
    if problems:
        return Failure(problems=problems)
    if dry_run:
        return Success()
    return _write(session, run_input, on_server, send)


def _write(
    session: Session, run_input: RunInput, on_server: ProjectOnServer, send: Callable[[ProgressEvent], None]
) -> Result:
    shortcode = run_input.project_input.shortcode
    if run_input.project is None:
        project_iri = str(on_server.project_iri)
        project_step = writes.skipped_legal_settings(run_input.legal_settings, shortcode, send)
    else:
        try:
            created = writes.new_project(run_input.project, run_input.legal_settings, session, send)
        except SERVER_ERRORS as error:
            return Failure(problems=(server_problem(error, session.server),))
        if isinstance(created, Failure):
            return created
        project_iri, project_step = created
    ctx = writes.WriteContext(
        session=session,
        project_iri=project_iri,
        project_input=run_input.project_input,
        existing=on_server.existing,
        member_usernames=on_server.member_usernames,
        iris=ProjectIris(server=session.server, shortcode=shortcode),
        send=send,
    )
    done = [project_step]
    try:
        for step in _project_items(ctx, is_new_project=run_input.project is not None):
            done.append(step)
    except SERVER_ERRORS as error:
        # the result names the complete steps only: add_to_project() with the same input adds the rest
        done.append(StepResult(failed=(server_problem(error, session.server),)))
    return to_result(done)


def _project_items(ctx: writes.WriteContext, *, is_new_project: bool) -> Iterator[StepResult]:
    """Each step, in the order of `ProgressStep`, when it is complete."""
    vocabularies, list_lookup = writes.controlled_vocabularies(ctx)
    yield vocabularies
    groups, group_lookup = writes.groups(ctx)
    yield groups
    yield writes.users(ctx)
    yield writes.memberships(ctx, group_lookup)
    models = writes.data_models(ctx)
    yield models.result
    classes, created_iris = writes.classes(ctx, models)
    yield classes
    yield writes.properties(ctx, models, created_iris, list_lookup)
    yield writes.cardinalities(ctx, models, created_iris)
    if is_new_project:
        yield writes.default_permissions(ctx, models, created_iris)
    else:
        yield writes.overrules(ctx, models, created_iris)
