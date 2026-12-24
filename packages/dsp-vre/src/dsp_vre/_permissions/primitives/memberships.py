"""
The primitives of a membership: each function adds a user to a project, to its project admins, or to a custom group.

The server names the project, the user and the group only by their IRI, thus a primitive needs them before the write.
It reads each of them that the caller does not pass.
"""

from __future__ import annotations

from http import HTTPStatus
from typing import TYPE_CHECKING
from urllib.parse import quote

from dsp_vre._core.http import call
from dsp_vre._core.models.problems import AlreadyExists
from dsp_vre._core.models.problems import NotFound
from dsp_vre._core.models.problems import RequiredRole
from dsp_vre._core.models.results import Failure
from dsp_vre._core.models.results import Success
from dsp_vre._core.models.results import Written
from dsp_vre._core.refusals import explaining_read
from dsp_vre._core.refusals import project_path
from dsp_vre._core.refusals import refused_in_project
from dsp_vre._models.contexts import GroupContext
from dsp_vre._models.contexts import GroupMembershipContext
from dsp_vre._models.contexts import MembershipContext
from dsp_vre._models.contexts import ProjectAdminContext
from dsp_vre._permissions.primitives.groups import read_groups
from dsp_vre._permissions.primitives.users import read_user
from dsp_vre._project.primitives import project_or_read

if TYPE_CHECKING:
    from dsp_vre._core.models.answer import Answer
    from dsp_vre._core.models.problems import UserMismatch
    from dsp_vre._core.models.results import Result
    from dsp_vre._models.session import Session
    from dsp_vre._permissions.models.group_membership import GroupMembership
    from dsp_vre._permissions.models.handles import GroupHandles
    from dsp_vre._permissions.models.handles import UserHandle
    from dsp_vre._permissions.models.problems import MembershipProblem
    from dsp_vre._permissions.models.users import UserAccount
    from dsp_vre._project.models.handle import ProjectHandle


def add_project_member(
    session: Session,
    shortcode: str,
    account: UserAccount,
    *,
    project: ProjectHandle | None = None,
    user: UserHandle | None = None,
) -> Result[Written, AlreadyExists | MembershipProblem]:
    """
    Make the user a member of the project. Needs a project admin.
    `AlreadyExists` says that the user is a member. The user can have more rights than a member.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    context = MembershipContext(shortcode=shortcode, username=account.username)
    project_found = project_or_read(session, shortcode, project)
    if isinstance(project_found, Failure):
        return project_found
    user_found = _user_or_read(session, account, user)
    if isinstance(user_found, Failure):
        return user_found
    answer = _add(session, user_found.value, "project-memberships", project_found.value.iri)
    if answer.ok:
        return Success(Written(context=context))
    if answer.status == HTTPStatus.BAD_REQUEST and _is_in(session, _members_path(shortcode), user_found.value):
        return Failure(AlreadyExists(context=context))
    return refused_in_project(session, shortcode, answer, context, needs=RequiredRole.PROJECT_ADMIN)


def add_project_admin(
    session: Session,
    shortcode: str,
    account: UserAccount,
    *,
    project: ProjectHandle | None = None,
    user: UserHandle | None = None,
) -> Result[Written, AlreadyExists | MembershipProblem]:
    """
    Make a member of the project a project admin. Needs a project admin.
    If the user is not a member of the project, the problem is `NotFound` with the context of the membership.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    context = ProjectAdminContext(shortcode=shortcode, username=account.username)
    project_found = project_or_read(session, shortcode, project)
    if isinstance(project_found, Failure):
        return project_found
    user_found = _user_or_read(session, account, user)
    if isinstance(user_found, Failure):
        return user_found
    answer = _add(session, user_found.value, "project-admin-memberships", project_found.value.iri)
    if answer.ok:
        return Success(Written(context=context))
    if answer.status == HTTPStatus.BAD_REQUEST:
        if _is_in(session, f"{project_path(shortcode)}/admin-members", user_found.value):
            return Failure(AlreadyExists(context=context))
        if _is_in(session, _members_path(shortcode), user_found.value) is False:
            return Failure(NotFound(context=MembershipContext(shortcode=shortcode, username=account.username)))
    return refused_in_project(session, shortcode, answer, context, needs=RequiredRole.PROJECT_ADMIN)


def add_group_member(
    session: Session,
    shortcode: str,
    membership: GroupMembership,
    *,
    groups: GroupHandles | None = None,
    user: UserHandle | None = None,
) -> Result[Written, AlreadyExists | MembershipProblem]:
    """
    Make the user a member of the custom group. Needs a project admin.
    The server also accepts a user that is not a member of the project, and the primitive does not check it.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    account = membership.user
    context = GroupMembershipContext(shortcode=shortcode, group=membership.group, username=account.username)
    group_iri = _group_iri(session, shortcode, membership.group, groups)
    if isinstance(group_iri, Failure):
        return group_iri
    user_found = _user_or_read(session, account, user)
    if isinstance(user_found, Failure):
        return user_found
    answer = _add(session, user_found.value, "group-memberships", group_iri.value)
    if answer.ok:
        return Success(Written(context=context))
    members_path = f"/admin/groups/{quote(group_iri.value, safe='')}/members"
    if answer.status == HTTPStatus.BAD_REQUEST and _is_in(session, members_path, user_found.value):
        return Failure(AlreadyExists(context=context))
    return refused_in_project(session, shortcode, answer, context, needs=RequiredRole.PROJECT_ADMIN)


def _user_or_read(
    session: Session, account: UserAccount, user: UserHandle | None
) -> Result[UserHandle, NotFound | UserMismatch]:
    if user and (user.server, user.account) == (session.server, account):
        return Success(user)
    return read_user(session, account)


def _group_iri(session: Session, shortcode: str, name: str, groups: GroupHandles | None) -> Result[str, NotFound]:
    if groups is None or (groups.server, groups.shortcode) != (session.server, shortcode):
        found = read_groups(session, shortcode)
        if isinstance(found, Failure):
            return found
        groups = found.value
    iri = groups.iris.get(name)
    return Success(iri) if iri else Failure(NotFound(context=GroupContext(group=name)))


def _add(session: Session, user: UserHandle, route: str, target_iri: str) -> Answer:
    path = f"/admin/users/iri/{quote(user.iri, safe='')}/{route}/{quote(target_iri, safe='')}"
    return call(session, "POST", path)


def _members_path(shortcode: str) -> str:
    return f"{project_path(shortcode)}/members"


def _is_in(session: Session, members_path: str, user: UserHandle) -> bool | None:
    """If the user is in the list of members. `None` if the server does not show the list to the caller."""
    answer = explaining_read(session, members_path)
    return any(x.text("id") == user.iri for x in answer.json().objects("members")) if answer.ok else None
