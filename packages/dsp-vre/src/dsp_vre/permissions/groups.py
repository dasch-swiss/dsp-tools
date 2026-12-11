"""Custom groups of a project: their factory and the operation."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._create import writes
from dsp_vre._create.existing import project_iri
from dsp_vre._create.existing import read_groups
from dsp_vre._create.progress import ignore_event
from dsp_vre._create.to_result import StepResult
from dsp_vre._create.to_result import to_result
from dsp_vre._create.validation import input_problems
from dsp_vre._sequences import to_tuple
from dsp_vre._server_errors import SERVER_ERRORS
from dsp_vre._server_errors import server_problem
from dsp_vre.models.complete_input import ProjectInput
from dsp_vre.models.results import Failure
from dsp_vre.permissions.models.users import Group

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Sequence

    from dsp_vre.models.results import ProgressEvent
    from dsp_vre.models.results import Result
    from dsp_vre.models.session import Session
    from dsp_vre.models.texts import Description


def group(*, name: str, description: Description) -> Group:
    """Build a custom group."""
    return Group(name=name, description=description)


def add_group(
    session: Session,
    *,
    shortcode: str,
    groups: Group | Sequence[Group],
    on_progress: Callable[[ProgressEvent], None] | None = None,
) -> Result:
    """
    Create one or more custom groups in the project. The project must exist.
    A group whose name is in the project exists: the result reports it as skipped.
    """
    items = (groups,) if isinstance(groups, Group) else to_tuple(groups, "groups")
    project_input = ProjectInput(shortcode=shortcode, groups=items)
    iri = project_iri(session, shortcode)
    if isinstance(iri, Failure):
        return iri
    try:
        existing = read_groups(session, iri)
    except SERVER_ERRORS as error:
        return Failure(problems=(server_problem(error, session.server),))
    if problems := input_problems(project_input, existing):
        return Failure(problems=problems)
    ctx = writes.WriteContext(
        session=session,
        project_iri=iri,
        project_input=project_input,
        existing=existing,
        send=on_progress or ignore_event,
    )
    try:
        step, _ = writes.groups(ctx)
    except SERVER_ERRORS as error:
        step = StepResult(failed=(server_problem(error, session.server),))
    return to_result([step])
