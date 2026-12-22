"""
The operations write users, custom groups, memberships and the permission settings of a project.
[`add_data_model`][dsp_vre.vre_data_model.add_data_model] writes the default permissions of its new private
classes and properties, and of their files.
"""

from __future__ import annotations

from collections import Counter
from typing import TYPE_CHECKING

from dsp_vre._constants import PROJECT_ADMIN
from dsp_vre._constants import SYSTEM_ADMIN
from dsp_vre._constants import SYSTEM_PROJECT
from dsp_vre._create import writes
from dsp_vre._create.existing import read_groups
from dsp_vre._create.existing import read_project_iri
from dsp_vre._create.models.parsed_project import DefaultPermissions
from dsp_vre._create.models.steps import StepResult
from dsp_vre._create.models.steps import StepTracker
from dsp_vre._create.models.steps import WriteContext
from dsp_vre._create.progress import ignore_event
from dsp_vre._create.server.default_permissions import read_group_doaps
from dsp_vre._create.server.default_permissions import replace_group_doaps
from dsp_vre._create.to_parsed import restricted_view_payload
from dsp_vre._create.to_result import rejection
from dsp_vre._create.to_result import to_result
from dsp_vre._create.unsupported import unsupported_problems
from dsp_vre._create.users import read_membership_targets
from dsp_vre._create.users import read_server_users
from dsp_vre._create.users import write_memberships
from dsp_vre._create.users import write_users
from dsp_vre._create.validation import input_problems
from dsp_vre._models.complete_input import ProjectInput
from dsp_vre._models.contexts import MembershipContext
from dsp_vre._models.contexts import PermissionSettingsContext
from dsp_vre._models.contexts import ProjectContext
from dsp_vre._models.problem_types import DuplicateName
from dsp_vre._models.problems import ProblemDetails
from dsp_vre._models.results import CreatedItem
from dsp_vre._models.results import PartialSuccess
from dsp_vre._models.results import ProgressStep
from dsp_vre._models.results import SummaryFailure
from dsp_vre._models.results import SummarySuccess
from dsp_vre._permissions.models.project_permission_settings import ProjectPermissionSettings
from dsp_vre._permissions.models.rights import Operation
from dsp_vre._permissions.models.users import Group
from dsp_vre._permissions.models.users import ProjectMembership
from dsp_vre._permissions.models.users import User
from dsp_vre._permissions.models.visibility import Visibility
from dsp_vre._sequences import to_tuple
from dsp_vre._server_errors import SERVER_ERRORS
from dsp_vre._server_errors import server_problem
from dsp_vre.clients.exceptions import ProjectNotFoundError
from dsp_vre.clients.group_user_clients_live import GroupClientLive
from dsp_vre.clients.group_user_clients_live import UserClientLive
from dsp_vre.clients.permissions_client_live import PermissionsClientLive
from dsp_vre.clients.project_client_live import ProjectClientLive

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Sequence

    from dsp_vre._models.results import ProgressEvent
    from dsp_vre._models.results import SummaryResult
    from dsp_vre._models.session import Session


def add_user(
    session: Session, *, users: User | Sequence[User], on_progress: Callable[[ProgressEvent], None] | None = None
) -> SummaryResult:
    """
    Create one or more users on the server, without a project. Needs a system admin.
    A user exists if a user on the server has its username or its email.
    A user also exists if an earlier user of the call is created with its username or its email.

    Args:
        session: The session from [`connect`][dsp_vre.vre_session.connect].
        users: The users to create.
        on_progress: A function that gets each progress event. `None` sends no events.

    Returns:
        The result of the run.
    """
    items = (users,) if isinstance(users, User) else to_tuple(users, "users")
    if problems := tuple(problem for item in items for problem in item.validate()):
        return SummaryFailure(problems=problems)
    client = UserClientLive(session.server, session.authentication)
    try:
        on_server = read_server_users(client)
    except SERVER_ERRORS as error:
        return SummaryFailure(problems=(server_problem(error, session.server),))
    tracker = StepTracker(send=on_progress or ignore_event, step=ProgressStep.USERS, total=len(items))
    tracker.start()
    try:
        step = write_users(items, client, on_server=on_server, on_done=tracker.item_done)
    except SERVER_ERRORS as error:
        return PartialSuccess(failed=(server_problem(error, session.server),))
    return to_result([step])


def add_group(
    session: Session,
    *,
    shortcode: str,
    groups: Group | Sequence[Group],
    on_progress: Callable[[ProgressEvent], None] | None = None,
) -> SummaryResult:
    """
    Create one or more custom groups in the project. The project must exist.
    A group exists if a group of the project has its name.

    Args:
        session: The session from [`connect`][dsp_vre.vre_session.connect].
        shortcode: The shortcode of the project.
        groups: The custom groups to create.
        on_progress: A function that gets each progress event. `None` sends no events.

    Returns:
        The result of the run.
    """
    items = (groups,) if isinstance(groups, Group) else to_tuple(groups, "groups")
    project_input = ProjectInput(shortcode=shortcode, groups=items)
    iri = read_project_iri(session, shortcode)
    if isinstance(iri, SummaryFailure):
        return iri
    try:
        existing = read_groups(session, iri)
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
        step, _ = writes.groups(ctx)
    except SERVER_ERRORS as error:
        step = StepResult(failed=(server_problem(error, session.server),))
    return to_result([step])


def add_membership(
    session: Session,
    *,
    shortcode: str,
    memberships: ProjectMembership | Sequence[ProjectMembership],
    on_progress: Callable[[ProgressEvent], None] | None = None,
) -> SummaryResult:
    """
    Make one or more users members of the project, with their role and groups. Needs a system admin.
    The project must exist. A user on the server must have both the username and the email.
    A user or a group that is not on the server is a problem of its membership. The other memberships are written.
    Two memberships of one user in one call give a [`SummaryFailure`][dsp_vre.vre_results.SummaryFailure].
    A member of the project gets the missing admin role and groups: the result lists it in `updated`.
    No role or group is removed. A membership with no missing part exists.

    Args:
        session: The session from [`connect`][dsp_vre.vre_session.connect].
        shortcode: The shortcode of the project.
        memberships: The memberships to write.
        on_progress: A function that gets each progress event. `None` sends no events.

    Returns:
        The result of the run.
    """
    items = (memberships,) if isinstance(memberships, ProjectMembership) else to_tuple(memberships, "memberships")
    if problems := _input_problems(shortcode, items):
        return SummaryFailure(problems=problems)
    if isinstance(project_iri := read_project_iri(session, shortcode), SummaryFailure):
        return project_iri
    user_client = UserClientLive(session.server, session.authentication)
    try:
        group_client = GroupClientLive(session.server, session.authentication)
        targets = read_membership_targets(user_client, group_client, project_iri, shortcode)
    except SERVER_ERRORS as error:
        return SummaryFailure(problems=(server_problem(error, session.server),))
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
    duplicates = _duplicate_users(shortcode, items)
    return own + duplicates + unsupported_problems(ProjectInput(shortcode=shortcode, memberships=items))


def _duplicate_users(shortcode: str, items: tuple[ProjectMembership, ...]) -> tuple[ProblemDetails, ...]:
    """
    The users with more than one membership.
    The writes compare each membership with the server before the first write.
    """
    counts = Counter(item.user.username for item in items)
    return tuple(
        ProblemDetails(detail=DuplicateName(name=name), context=MembershipContext(shortcode=shortcode, username=name))
        for name, count in counts.items()
        if count > 1
    )


def set_permission_settings(
    session: Session,
    *,
    shortcode: str,
    settings: ProjectPermissionSettings,
    on_progress: Callable[[ProgressEvent], None] | None = None,
) -> SummaryResult:
    """
    Set the permission settings of the project. The project must exist.
    The visibility applies to the data that is created after the call. The data on the server keeps its visibility.
    The visibility of each class and property stays.
    If `settings` has no restricted view, the project keeps its restricted view.
    Each call writes the settings again and lists the project in `created`.

    Args:
        session: The session from [`connect`][dsp_vre.vre_session.connect].
        shortcode: The shortcode of the project.
        settings: The permission settings of the project.
        on_progress: A function that gets each progress event. `None` sends no events.

    Returns:
        The result of the run.
    """
    context = PermissionSettingsContext(shortcode=shortcode)
    if problems := settings.validate(ProjectContext(shortcode=shortcode)):
        return SummaryFailure(problems=problems)
    if isinstance(project_iri := read_project_iri(session, shortcode), SummaryFailure):
        return project_iri
    project_client = ProjectClientLive(session.server, session.authentication)
    perm_client = PermissionsClientLive(server=session.server, auth=session.authentication, project_iri=project_iri)
    if isinstance(doap_iris := _read_group_doaps(perm_client, session.server, context), SummaryFailure):
        return doap_iris
    tracker = StepTracker(send=on_progress or ignore_event, step=ProgressStep.PERMISSIONS, total=1)
    tracker.start()
    try:
        if not replace_group_doaps(perm_client, doap_iris, _default_permissions(settings)):
            return PartialSuccess(failed=(rejection("The default permissions could not be replaced.", context),))
        if settings.restricted_view is not None:
            project_client.set_restricted_view(shortcode, restricted_view_payload(settings.restricted_view))
    except SERVER_ERRORS as error:
        return PartialSuccess(failed=(server_problem(error, session.server),))
    tracker.item_done()
    return SummarySuccess(created=(CreatedItem(context=context, iri=project_iri),))


def _read_group_doaps(
    perm_client: PermissionsClientLive, server: str, context: PermissionSettingsContext
) -> list[str] | SummaryFailure:
    try:
        doap_iris = read_group_doaps(perm_client)
    except SERVER_ERRORS as error:
        return SummaryFailure(problems=(server_problem(error, server),))
    if doap_iris is None:
        return SummaryFailure(problems=(rejection("The default permissions could not be read.", context),))
    return doap_iris


def _default_permissions(settings: ProjectPermissionSettings) -> DefaultPermissions:
    return DefaultPermissions.PRIVATE if settings.visibility == Visibility.PRIVATE else DefaultPermissions.PUBLIC


# `add_user` and `add_membership` read all users to find the users that exist.
# The server gives the usernames and emails of other users only to a system admin.
_FOR_A_SYSTEM_ADMIN_ONLY = frozenset({Operation.CREATE_PROJECT, Operation.ADD_USER, Operation.ADD_MEMBERSHIP})
_FOR_A_PROJECT_ADMIN = frozenset(Operation) - _FOR_A_SYSTEM_ADMIN_ONLY


def allowed_operations(session: Session, *, shortcode: str) -> frozenset[Operation] | SummaryFailure:
    """
    Return the operations that the user of the session can do in the project.
    A system admin gets all operations. A project admin gets the operations that need no system admin.
    Other users get none. If the project does not exist, a system admin gets only `CREATE_PROJECT` and `ADD_USER`.

    Args:
        session: The session from [`connect`][dsp_vre.vre_session.connect].
        shortcode: The shortcode of the project.

    Returns:
        The operations, or a [`SummaryFailure`][dsp_vre.vre_results.SummaryFailure] if the server gives an error.
    """
    auth = session.authentication
    try:
        user = UserClientLive(session.server, auth).get_user_by_email(auth.email)
        project_iri = _project_iri(session, shortcode)
    except SERVER_ERRORS as error:
        return SummaryFailure(problems=(server_problem(error, session.server),))
    groups = user.get("permissions", {}).get("groupsPerProject", {})
    if SYSTEM_ADMIN in groups.get(SYSTEM_PROJECT, []):
        return frozenset(Operation) if project_iri else frozenset({Operation.CREATE_PROJECT, Operation.ADD_USER})
    if project_iri and PROJECT_ADMIN in groups.get(project_iri, []):
        return _FOR_A_PROJECT_ADMIN
    return frozenset()


def _project_iri(session: Session, shortcode: str) -> str | None:
    try:
        return ProjectClientLive(session.server, session.authentication).get_project_iri(shortcode)
    except ProjectNotFoundError:
        return None
