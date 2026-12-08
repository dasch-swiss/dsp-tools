"""One run of `set_up_project()` or `add_to_project()`: validate, then write in the order of `ProgressStep`."""

from __future__ import annotations

from collections.abc import Callable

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
    on_server = read_project_on_server(session, run_input.project_input.shortcode)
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
        created = writes.new_project(run_input.project, run_input.legal_settings, session, send)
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
    return to_result([project_step, *_project_items(ctx, is_new_project=run_input.project is not None)])


def _project_items(ctx: writes.WriteContext, *, is_new_project: bool) -> list[StepResult]:
    vocabularies, list_lookup = writes.controlled_vocabularies(ctx)
    groups, group_lookup = writes.groups(ctx)
    users = writes.users(ctx)
    memberships = writes.memberships(ctx, group_lookup)
    models = writes.data_models(ctx)
    classes, created_iris = writes.classes(ctx, models)
    properties = writes.properties(ctx, models, created_iris, list_lookup)
    cardinalities = writes.cardinalities(ctx, models, created_iris)
    if is_new_project:
        permissions = writes.default_permissions(ctx, models, created_iris)
    else:
        permissions = writes.overrules(ctx, models, created_iris)
    return [vocabularies, groups, users, memberships, models.result, classes, properties, cardinalities, permissions]
