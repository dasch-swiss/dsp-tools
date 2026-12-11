"""Write the users and the project memberships."""

from __future__ import annotations

from collections.abc import Callable
from collections.abc import Mapping
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from dsp_vre._create.models.server_project_info import ServerUser
from dsp_vre._create.to_result import StepResult
from dsp_vre._create.to_result import rejection
from dsp_vre._user_match import is_user_mismatch
from dsp_vre.clients.group_user_clients import UserClient
from dsp_vre.models.contexts import MembershipContext
from dsp_vre.models.problem_types import UnresolvedReference
from dsp_vre.models.problem_types import UserMismatch
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.results import CreatedItem
from dsp_vre.models.results import SkippedItem
from dsp_vre.permissions.models.users import ProjectMembership
from dsp_vre.permissions.models.users import ProjectRole
from dsp_vre.permissions.models.users import User
from dsp_vre.permissions.models.users import UserAccount


@dataclass(frozen=True, kw_only=True)
class MembershipTargets:
    """The project, the users and the groups on the server that the memberships refer to, by their names."""

    project_iri: str
    shortcode: str
    users: Mapping[str, ServerUser]
    group_iris: Mapping[str, str]
    member_usernames: frozenset[str]


def read_server_users(client: UserClient) -> tuple[ServerUser, ...]:
    return tuple(ServerUser(iri=x["id"], username=x["username"], email=x["email"]) for x in client.get_all_users())


def write_users(
    users: Sequence[User], client: UserClient, *, on_server: Sequence[ServerUser], on_done: Callable[[], None]
) -> StepResult:
    """A user whose username or email is on the server exists: it is skipped."""
    usernames = {x.username for x in on_server}
    emails = {x.email for x in on_server}
    created: list[CreatedItem] = []
    skipped: list[SkippedItem] = []
    failed = []
    for user in users:
        if user.username in usernames or user.email in emails:
            skipped.append(SkippedItem(context=user.as_context()))
        elif iri := client.post_new_user(_user_dict(user)):
            created.append(CreatedItem(context=user.as_context(), iri=iri))
            usernames.add(user.username)
            emails.add(user.email)
        else:
            failed.append(rejection("The user could not be created.", user.as_context()))
        on_done()
    return StepResult(created=tuple(created), skipped=tuple(skipped), failed=tuple(failed))


def _user_dict(user: User) -> dict[str, Any]:
    return {
        "username": user.username,
        "email": user.email,
        "givenName": user.given_name,
        "familyName": user.family_name,
        "password": user.password,
        "lang": user.language.name.lower(),
        "status": True,
        "systemAdmin": False,
    }


def write_memberships(
    memberships: Sequence[ProjectMembership],
    client: UserClient,
    targets: MembershipTargets,
    on_done: Callable[[], None],
) -> StepResult:
    """
    The user and the groups of a membership must be on the server.
    The user on the server must have both the username and the email of the membership.
    A membership of a user that is a member of the project is skipped.
    """
    created: list[CreatedItem] = []
    skipped: list[SkippedItem] = []
    failed: list[ProblemDetails] = []
    for item in memberships:
        context = MembershipContext(shortcode=targets.shortcode, username=item.user.username)
        if item.user.username in targets.member_usernames:
            skipped.append(SkippedItem(context=context))
        elif mismatch := _user_mismatch(item, targets, context):
            failed.append(mismatch)
        elif unresolved := _unresolved(item, targets, context):
            failed.extend(unresolved)
        elif refusals := _add_membership(item, client, targets, context):
            failed.extend(refusals)
        else:
            created.append(CreatedItem(context=context, iri=targets.users[item.user.username].iri))
        on_done()
    return StepResult(created=tuple(created), skipped=tuple(skipped), failed=tuple(failed))


def _user_mismatch(
    item: ProjectMembership, targets: MembershipTargets, context: MembershipContext
) -> ProblemDetails | None:
    """A server user has the username or the email of the membership, but not both."""
    accounts = (UserAccount(username=x.username, email=x.email) for x in targets.users.values())
    if is_user_mismatch(item, accounts):
        return ProblemDetails(detail=UserMismatch(username=item.user.username, email=item.user.email), context=context)
    return None


def _unresolved(
    item: ProjectMembership, targets: MembershipTargets, context: MembershipContext
) -> list[ProblemDetails]:
    names = [item.user.username] if item.user.username not in targets.users else []
    names += [x for x in item.groups if x not in targets.group_iris]
    return [ProblemDetails(detail=UnresolvedReference(target=x), context=context) for x in names]


def _add_membership(
    item: ProjectMembership, client: UserClient, targets: MembershipTargets, context: MembershipContext
) -> list[ProblemDetails]:
    """One problem for each request that the server refuses."""
    user_iri = targets.users[item.user.username].iri
    reasons = []
    if not client.add_user_as_project_member(user_iri, targets.project_iri):
        reasons.append("The project membership could not be added.")
    if item.role == ProjectRole.ADMIN and not client.add_user_as_project_admin(user_iri, targets.project_iri):
        reasons.append("The project admin membership could not be added.")
    groups = [targets.group_iris[x] for x in item.groups]
    if groups and not client.add_user_to_custom_groups(user_iri, groups):
        reasons.append("The custom groups could not be added.")
    return [rejection(x, context) for x in reasons]
