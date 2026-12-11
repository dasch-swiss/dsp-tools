"""Project memberships: their factory and the operation."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._create.progress import StepTracker
from dsp_vre._create.progress import ignore_event
from dsp_vre._create.to_result import to_result
from dsp_vre._create.unsupported import unsupported_problems
from dsp_vre._create.users import read_membership_targets
from dsp_vre._create.users import write_memberships
from dsp_vre._sequences import to_tuple
from dsp_vre._server_errors import SERVER_ERRORS
from dsp_vre._server_errors import server_problem
from dsp_vre.clients.exceptions import ProjectNotFoundError
from dsp_vre.clients.group_user_clients_live import GroupClientLive
from dsp_vre.clients.group_user_clients_live import UserClientLive
from dsp_vre.clients.project_client_live import ProjectClientLive
from dsp_vre.models.complete_input import ProjectInput
from dsp_vre.models.contexts import ProjectContext
from dsp_vre.models.problem_types import NotFound
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.results import Failure
from dsp_vre.models.results import PartialSuccess
from dsp_vre.models.results import ProgressStep
from dsp_vre.permissions.models.users import ProjectMembership
from dsp_vre.permissions.models.users import UserAccount

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Sequence

    from dsp_vre.models.results import ProgressEvent
    from dsp_vre.models.results import Result
    from dsp_vre.models.session import Session
    from dsp_vre.permissions.models.users import ProjectRole


def membership(*, user: UserAccount, role: ProjectRole, groups: Sequence[str] = ()) -> ProjectMembership:
    """Build a project membership."""
    return ProjectMembership(user=user, role=role, groups=to_tuple(groups, "groups"))


def add_membership(
    session: Session,
    *,
    shortcode: str,
    memberships: ProjectMembership | Sequence[ProjectMembership],
    on_progress: Callable[[ProgressEvent], None] | None = None,
) -> Result:
    """
    Make one or more users members of the project, with their role and groups. The project must exist.
    A user on the server must have both the username and the email.
    A user or a group that is not on the server is a problem of its membership. The other memberships are written.
    A member of the project gets the missing admin role and groups: the result reports it as updated.
    No role or group is removed. A membership with no missing part is skipped.
    """
    items = (memberships,) if isinstance(memberships, ProjectMembership) else to_tuple(memberships, "memberships")
    if problems := _input_problems(shortcode, items):
        return Failure(problems=problems)
    user_client = UserClientLive(session.server, session.authentication)
    try:
        project_iri = ProjectClientLive(session.server, session.authentication).get_project_iri(shortcode)
        group_client = GroupClientLive(session.server, session.authentication)
        targets = read_membership_targets(user_client, group_client, project_iri, shortcode)
    except ProjectNotFoundError:
        return Failure(problems=(ProblemDetails(detail=NotFound(), context=ProjectContext(shortcode=shortcode)),))
    except SERVER_ERRORS as error:
        return Failure(problems=(server_problem(error, session.server),))
    tracker = StepTracker(send=on_progress or ignore_event, step=ProgressStep.MEMBERSHIPS, total=len(items))
    tracker.start()
    try:
        step = write_memberships(items, user_client, targets, tracker.item_done)
    except SERVER_ERRORS as error:
        return PartialSuccess(failed=(server_problem(error, session.server),))
    return to_result([step])


def _input_problems(shortcode: str, items: tuple[ProjectMembership, ...]) -> tuple[ProblemDetails, ...]:
    """The problems of each membership. The references to the server are checked for each membership in the writes."""
    context = ProjectContext(shortcode=shortcode)
    own = tuple(problem for item in items for problem in item.validate(context))
    return own + unsupported_problems(ProjectInput(shortcode=shortcode, memberships=items))
