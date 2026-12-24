"""
The operations write users, custom groups, memberships and the permission settings of a project.
[`add_data_model`][dsp_vre.vre_data_model.add_data_model] writes the default permissions of its new private
classes and properties, and of their files.
"""

from __future__ import annotations

from collections import Counter
from functools import partial
from typing import TYPE_CHECKING

from dsp_vre._complete_input import duplicate_names
from dsp_vre._constants import PROJECT_ADMIN
from dsp_vre._constants import SYSTEM_ADMIN
from dsp_vre._constants import SYSTEM_PROJECT
from dsp_vre._core.models.results import Existing
from dsp_vre._core.models.results import Failure
from dsp_vre._core.models.results import Success
from dsp_vre._core.models.step import Step
from dsp_vre._core.run import read_or_stop
from dsp_vre._core.run import run_steps
from dsp_vre._core.run import skip_existing
from dsp_vre._core.run import treat_existing
from dsp_vre._core.validation import invalid_input
from dsp_vre._create.existing import read_project_iri
from dsp_vre._create.models.parsed_project import DefaultPermissions
from dsp_vre._create.models.steps import StepTracker
from dsp_vre._create.progress import ignore_event
from dsp_vre._create.server.default_permissions import read_group_doaps
from dsp_vre._create.server.default_permissions import replace_group_doaps
from dsp_vre._create.to_parsed import restricted_view_payload
from dsp_vre._create.to_result import rejection
from dsp_vre._models.contexts import GroupMembershipContext
from dsp_vre._models.contexts import MembershipContext
from dsp_vre._models.contexts import PermissionSettingsContext
from dsp_vre._models.contexts import ProjectAdminContext
from dsp_vre._models.contexts import ProjectContext
from dsp_vre._models.contexts import ServerContext
from dsp_vre._models.problem_types import DuplicateName
from dsp_vre._models.problem_types import NotSupportedYet
from dsp_vre._models.problems import ProblemDetails
from dsp_vre._models.results import CreatedItem
from dsp_vre._models.results import PartialSuccess
from dsp_vre._models.results import ProgressStep
from dsp_vre._models.results import SummaryFailure
from dsp_vre._models.results import SummarySuccess
from dsp_vre._permissions.models.group_membership import GroupMembership
from dsp_vre._permissions.models.handles import UserHandle
from dsp_vre._permissions.models.rights import Operation
from dsp_vre._permissions.models.users import ProjectRole
from dsp_vre._permissions.models.users import UserAccount
from dsp_vre._permissions.models.visibility import Visibility
from dsp_vre._permissions.primitives import groups as group_primitives
from dsp_vre._permissions.primitives import memberships as membership_primitives
from dsp_vre._permissions.primitives import users as user_primitives
from dsp_vre._project.primitives import read_project
from dsp_vre._sequences import to_tuple
from dsp_vre._server_errors import SERVER_ERRORS
from dsp_vre._server_errors import server_problem
from dsp_vre.clients.exceptions import ProjectNotFoundError
from dsp_vre.clients.group_user_clients_live import UserClientLive
from dsp_vre.clients.permissions_client_live import PermissionsClientLive
from dsp_vre.clients.project_client_live import ProjectClientLive

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Sequence

    from dsp_vre._core.models.problems import AlreadyExists
    from dsp_vre._core.models.problems import InvalidInput
    from dsp_vre._core.models.problems import NotFound
    from dsp_vre._core.models.problems import Stopped
    from dsp_vre._core.models.problems import UserMismatch
    from dsp_vre._core.models.report import Progress
    from dsp_vre._core.models.report import Report
    from dsp_vre._core.models.results import Created
    from dsp_vre._core.models.results import Done
    from dsp_vre._core.models.results import Problem
    from dsp_vre._core.models.results import Result
    from dsp_vre._core.models.results import Written
    from dsp_vre._core.models.step import KnownValues
    from dsp_vre._models.results import ProgressEvent
    from dsp_vre._models.results import SummaryResult
    from dsp_vre._models.session import Session
    from dsp_vre._permissions.models.handles import GroupHandles
    from dsp_vre._permissions.models.problems import GroupProblem
    from dsp_vre._permissions.models.problems import MembershipProblem
    from dsp_vre._permissions.models.problems import UserProblem
    from dsp_vre._permissions.models.project_permission_settings import ProjectPermissionSettings
    from dsp_vre._permissions.models.users import Group
    from dsp_vre._permissions.models.users import ProjectMembership
    from dsp_vre._permissions.models.users import User
    from dsp_vre._project.models.handle import ProjectHandle


def create_users(
    session: Session,
    users: Sequence[User],
    *,
    on_progress: Callable[[Progress[Created, AlreadyExists | UserProblem]], None] | None = None,
) -> Result[Report[Created, AlreadyExists | UserProblem], InvalidInput | Stopped[Created, AlreadyExists | UserProblem]]:
    """
    Create users on the server, without a project. Needs a system admin, or a project admin of any project.
    A user exists if a user on the server has its username or its email. Its entry is then
    [`AlreadyExists`][dsp_vre.vre_results.AlreadyExists].

    The operation tries each user. Two users of the input with one username or one email are
    [`InvalidInput`][dsp_vre.vre_results.InvalidInput].

    Args:
        session: The session from [`connect`][dsp_vre.vre_session.connect].
        users: The users to create. Build each with [`vre_permissions.user`][dsp_vre.vre_permissions.user].
        on_progress: A function that gets one event for each entry of the report. `None` sends no events.

    Returns:
        A report with one entry for each user.
    """
    return _run_users(session, users, partial(user_primitives.create_user, session), on_progress)


def create_or_skip_users(
    session: Session,
    users: Sequence[User],
    *,
    on_progress: Callable[[Progress[Created | Existing, UserProblem]], None] | None = None,
) -> Result[Report[Created | Existing, UserProblem], InvalidInput | Stopped[Created | Existing, UserProblem]]:
    """
    Do the same as [`create_users`][dsp_vre.vre_permissions.create_users], but a user that exists is
    [`Existing`][dsp_vre.vre_results.Existing]. The operation does not change this user, and does not compare it with
    the input. Thus the user on the server can be another person who has the username or the email.
    [`create_or_ensure_users`][dsp_vre.vre_permissions.create_or_ensure_users] finds this case.

    Args:
        session: The session from [`connect`][dsp_vre.vre_session.connect].
        users: The users to create. Build each with [`vre_permissions.user`][dsp_vre.vre_permissions.user].
        on_progress: A function that gets one event for each entry of the report. `None` sends no events.

    Returns:
        A report with one entry for each user.
    """

    def create(user: User) -> Result[Created | Existing, UserProblem]:
        return skip_existing(user_primitives.create_user(session, user))

    return _run_users(session, users, create, on_progress)


def create_or_ensure_users(
    session: Session,
    users: Sequence[User],
    *,
    on_progress: Callable[[Progress[Created | Existing, NotFound | UserMismatch | UserProblem]], None] | None = None,
) -> Result[
    Report[Created | Existing, NotFound | UserMismatch | UserProblem],
    InvalidInput | Stopped[Created | Existing, NotFound | UserMismatch | UserProblem],
]:
    """
    Do the same as [`create_users`][dsp_vre.vre_permissions.create_users], but compare a user that exists with the
    input. If one user on the server has both the username and the email, the entry is
    [`Existing`][dsp_vre.vre_results.Existing]. If not, it is [`UserMismatch`][dsp_vre.vre_results.UserMismatch]:
    another person has the username or the email.

    The operation compares only the username and the email. It does not compare the names, the language and the
    password, and does not change them. Thus the user on the server can have another password, or can be inactive.
    If the user disappears from the server during the comparison, the entry is
    [`NotFound`][dsp_vre.vre_results.NotFound].

    Args:
        session: The session from [`connect`][dsp_vre.vre_session.connect].
        users: The users to create. Build each with [`vre_permissions.user`][dsp_vre.vre_permissions.user].
        on_progress: A function that gets one event for each entry of the report. `None` sends no events.

    Returns:
        A report with one entry for each user.
    """

    def create(user: User) -> Result[Created | Existing, NotFound | UserMismatch | UserProblem]:
        def compare(exists: AlreadyExists) -> Result[Existing, NotFound | UserMismatch]:
            same = user_primitives.read_user(session, UserAccount(username=user.username, email=user.email))
            if isinstance(same, Failure):
                return same
            return Success(Existing(context=exists.context, iri=same.value.iri))

        return treat_existing(user_primitives.create_user(session, user), compare)

    return _run_users(session, users, create, on_progress)


def create_or_skip_groups(
    session: Session,
    shortcode: str,
    groups: Sequence[Group],
    *,
    on_progress: Callable[[Progress[Created | Existing, GroupProblem]], None] | None = None,
) -> Result[
    Report[Created | Existing, GroupProblem], InvalidInput | NotFound | Stopped[Created | Existing, GroupProblem]
]:
    """
    Create custom groups in the project. The project must exist. Needs a project admin or a system admin.
    A group exists if a group of the project has its name. Its entry is then
    [`Existing`][dsp_vre.vre_results.Existing]. The operation does not change its description, and does not compare it
    with the input. The group on the server can be inactive.

    The operation tries each group. The name of a group is unique on the server. A name that a group of another project
    has is [`Rejected`][dsp_vre.vre_results.Rejected].

    Args:
        session: The session from [`connect`][dsp_vre.vre_session.connect].
        shortcode: The shortcode of the project. If no project has the shortcode, the problem is
            [`NotFound`][dsp_vre.vre_results.NotFound].
        groups: The custom groups to create. Build each with [`vre_permissions.group`][dsp_vre.vre_permissions.group].
        on_progress: A function that gets one event for each entry of the report. `None` sends no events.

    Returns:
        A report with one entry for each group.
    """
    items = to_tuple(groups, "groups")
    context = ProjectContext(shortcode=shortcode)
    own_problems = [problem for x in items for problem in x.validate()]
    if invalid := invalid_input(context, [*own_problems, *duplicate_names([(x.name, x.as_context()) for x in items])]):
        return invalid
    project = read_or_stop(context, lambda: read_project(session, shortcode))
    if isinstance(project, Failure):
        return project

    def create(group: Group) -> Result[Created | Existing, GroupProblem]:
        return skip_existing(group_primitives.create_group(session, shortcode, group, project=project.value))

    steps = [_step_of_item(x, create) for x in items]
    return run_steps(context, steps, on_progress=on_progress)


def add_or_skip_memberships(
    session: Session,
    shortcode: str,
    memberships: Sequence[ProjectMembership],
    *,
    on_progress: Callable[[Progress[Written | Existing, MembershipProblem]], None] | None = None,
) -> Result[
    Report[Written | Existing, MembershipProblem],
    InvalidInput | NotFound | Stopped[Written | Existing, MembershipProblem],
]:
    """
    Make users members of the project, with their role and custom groups. The project must exist.
    Needs a project admin or a system admin.

    These are the writes, each with one entry in the report:

    - Add the user to the project. The context is a [`MembershipContext`][dsp_vre.vre_results.MembershipContext].
    - If the role is `ADMIN`, make the member a project admin. The context is a
      [`ProjectAdminContext`][dsp_vre.vre_results.ProjectAdminContext].
    - Add the member to each custom group. The context is a
      [`GroupMembershipContext`][dsp_vre.vre_results.GroupMembershipContext].

    A part of the membership that exists is [`Existing`][dsp_vre.vre_results.Existing], and the operation writes the
    missing parts. It removes no role and no group: a project admin stays a project admin if the input has the role
    `WRITE`.

    The operation checks that one user on the server has both the username and the email.
    If not, the entry of the user is [`UserMismatch`][dsp_vre.vre_results.UserMismatch], and the other person does not
    become a member. If the user is not a member, the role and the groups are
    [`NotAttempted`][dsp_vre.vre_results.NotAttempted].
    A group that the project does not have fails only its own entry.

    Args:
        session: The session from [`connect`][dsp_vre.vre_session.connect].
        shortcode: The shortcode of the project. If no project has the shortcode, the problem is
            [`NotFound`][dsp_vre.vre_results.NotFound].
        memberships: The memberships to write, one for each user. Build each with
            [`vre_permissions.membership`][dsp_vre.vre_permissions.membership].
        on_progress: A function that gets one event for each entry of the report. `None` sends no events.

    Returns:
        A report with one entry for each write. The `item` of each entry is the
        [`MembershipContext`][dsp_vre.vre_results.MembershipContext] of the user.
    """
    items = to_tuple(memberships, "memberships")
    context = ProjectContext(shortcode=shortcode)
    if invalid := invalid_input(context, _membership_problems(items, context)):
        return invalid

    def read() -> Result[tuple[ProjectHandle, GroupHandles | None], NotFound]:
        project = read_project(session, shortcode)
        if isinstance(project, Failure):
            return project
        if not any(x.groups for x in items):
            return Success((project.value, None))
        groups = group_primitives.read_groups(session, shortcode, project=project.value)
        return groups if isinstance(groups, Failure) else Success((project.value, groups.value))

    on_server = read_or_stop(context, read)
    if isinstance(on_server, Failure):
        return on_server
    project, groups = on_server.value
    steps = [step for x in items for step in _membership_steps(session, x, project, groups)]
    return run_steps(context, steps, on_progress=on_progress)


def _run_users[A: Created | Existing, P: Problem](
    session: Session,
    users: Sequence[User],
    create: Callable[[User], Result[A, P]],
    on_progress: Callable[[Progress[A, P]], None] | None,
) -> Result[Report[A, P], InvalidInput | Stopped[A, P]]:
    """One step for each user. `create` decides what a user that exists is."""
    items = to_tuple(users, "users")
    context = ServerContext(server=session.server)
    own_problems = [problem for x in items for problem in x.validate()]
    if invalid := invalid_input(context, [*own_problems, *_duplicate_users(items)]):
        return invalid
    steps = [_step_of_item(x, create) for x in items]
    return run_steps(context, steps, on_progress=on_progress)


def _duplicate_users(users: tuple[User, ...]) -> tuple[ProblemDetails, ...]:
    """The username and the email are unique on the server. Each user with an email of another user has a problem."""
    emails = list(dict.fromkeys((x.email, x.as_context()) for x in users))
    counts = Counter(email for email, _ in emails)
    return (
        *duplicate_names([(x.username, x.as_context()) for x in users]),
        *(ProblemDetails(detail=DuplicateName(name=x), context=user) for x, user in emails if counts[x] > 1),
    )


def _step_of_item[I: User | Group, A: Done, P: Problem](item: I, create: Callable[[I], Result[A, P]]) -> Step[A, P]:
    return Step(context=item.as_context(), item=item.as_context(), run=lambda _: create(item))


def _membership_problems(items: tuple[ProjectMembership, ...], context: ProjectContext) -> list[ProblemDetails]:
    contexts = [MembershipContext(shortcode=context.shortcode, username=x.user.username) for x in items]
    return [
        *(problem for x in items for problem in x.validate(context)),
        *duplicate_names([(x.username, x) for x in contexts]),
        *(
            ProblemDetails(detail=NotSupportedYet(feature="the role READ"), context=member)
            for x, member in zip(items, contexts, strict=True)
            if x.role == ProjectRole.READ
        ),
    ]


def _membership_steps(
    session: Session, membership: ProjectMembership, project: ProjectHandle, groups: GroupHandles | None
) -> list[Step[Written | Existing, MembershipProblem]]:
    """
    The first step checks the identity of the user, thus each other step needs it.
    The server also accepts a member of a group that is not a member of the project. Only `needs` prevents this.
    """
    account, shortcode = membership.user, project.shortcode
    member = MembershipContext(shortcode=shortcode, username=account.username)

    def add_member(known_values: KnownValues) -> Result[Written | Existing, MembershipProblem]:
        user = user_primitives.read_user(session, account)
        if isinstance(user, Failure):
            return user
        known_values.keep(member, user.value)
        added = membership_primitives.add_project_member(session, shortcode, account, project=project, user=user.value)
        return skip_existing(added)

    def add_admin(known_values: KnownValues) -> Result[Written | Existing, MembershipProblem]:
        user = known_values.get(member, UserHandle)
        return skip_existing(
            membership_primitives.add_project_admin(session, shortcode, account, project=project, user=user)
        )

    def add_to_group(name: str, known_values: KnownValues) -> Result[Written | Existing, MembershipProblem]:
        user = known_values.get(member, UserHandle)
        in_group = GroupMembership(group=name, user=account)
        return skip_existing(
            membership_primitives.add_group_member(session, shortcode, in_group, groups=groups, user=user)
        )

    steps: list[Step[Written | Existing, MembershipProblem]] = [Step(context=member, item=member, run=add_member)]
    if membership.role == ProjectRole.ADMIN:
        admin = ProjectAdminContext(shortcode=shortcode, username=account.username)
        steps.append(Step(context=admin, item=member, run=add_admin, needs=(member,)))
    for name in membership.groups:
        context = GroupMembershipContext(shortcode=shortcode, group=name, username=account.username)
        steps.append(Step(context=context, item=member, run=partial(add_to_group, name), needs=(member,)))
    return steps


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
