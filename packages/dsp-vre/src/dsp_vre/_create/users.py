"""Write the users and the project memberships."""

from __future__ import annotations

from collections.abc import Callable
from collections.abc import Mapping
from collections.abc import Sequence
from dataclasses import dataclass
from dataclasses import field
from typing import Any

from dsp_vre._create._rdf import KNORA_ADMIN_PREFIX
from dsp_vre._create.models.server_project_info import ServerUser
from dsp_vre._create.to_result import StepResult
from dsp_vre._create.to_result import rejection
from dsp_vre._user_match import is_user_mismatch
from dsp_vre.clients.group_user_clients import GroupClient
from dsp_vre.clients.group_user_clients import UserClient
from dsp_vre.models.contexts import MembershipContext
from dsp_vre.models.problem_types import UnresolvedReference
from dsp_vre.models.problem_types import UserMismatch
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.results import CreatedItem
from dsp_vre.models.results import SkippedItem
from dsp_vre.models.results import UpdatedItem
from dsp_vre.permissions.models.users import ProjectMembership
from dsp_vre.permissions.models.users import ProjectRole
from dsp_vre.permissions.models.users import User
from dsp_vre.permissions.models.users import UserAccount


@dataclass(frozen=True, kw_only=True)
class MembershipTargets:
    """
    The project, the users and the groups on the server that the memberships refer to, by their names.
    `member_groups` are the IRIs of the groups of each member in the project, the group `ProjectAdmin` included.
    """

    project_iri: str
    shortcode: str
    users: Mapping[str, ServerUser]
    group_iris: Mapping[str, str]
    member_usernames: frozenset[str]
    member_groups: Mapping[str, frozenset[str]] = field(default_factory=dict)


@dataclass(frozen=True, kw_only=True)
class _MembershipParts:
    """The parts of a membership to add to the server."""

    member: bool
    admin: bool
    group_iris: tuple[str, ...]

    def is_empty(self) -> bool:
        return not (self.member or self.admin or self.group_iris)


_PROJECT_ADMIN_IRI = f"{KNORA_ADMIN_PREFIX}ProjectAdmin"


def member_usernames(all_users: list[dict[str, Any]], project_iri: str) -> frozenset[str]:
    return frozenset(
        user["username"] for user in all_users if project_iri in {project["id"] for project in user.get("projects", [])}
    )


def read_membership_targets(
    user_client: UserClient, group_client: GroupClient, project_iri: str, shortcode: str
) -> MembershipTargets:
    all_users = user_client.get_all_users()
    groups = group_client.get_all_groups()
    return MembershipTargets(
        project_iri=project_iri,
        shortcode=shortcode,
        users={x["username"]: ServerUser(iri=x["id"], username=x["username"], email=x["email"]) for x in all_users},
        group_iris={x["name"]: x["id"] for x in groups if x["project"]["id"] == project_iri},
        member_usernames=member_usernames(all_users, project_iri),
        member_groups={x["username"]: _groups_in_project(x, project_iri) for x in all_users},
    )


def _groups_in_project(server_user: dict[str, Any], project_iri: str) -> frozenset[str]:
    groups_per_project = server_user.get("permissions", {}).get("groupsPerProject", {})
    return frozenset(groups_per_project.get(project_iri, []))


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
    A member of the project gets the missing admin role and groups. A membership with no missing part is skipped.
    No role or group is removed.
    """
    created: list[CreatedItem] = []
    updated: list[UpdatedItem] = []
    skipped: list[SkippedItem] = []
    failed: list[ProblemDetails] = []
    for item in memberships:
        context = MembershipContext(shortcode=targets.shortcode, username=item.user.username)
        if mismatch := _user_mismatch(item, targets, context):
            failed.append(mismatch)
        elif unresolved := _unresolved(item, targets, context):
            failed.extend(unresolved)
        elif (parts := _missing_parts(item, targets)).is_empty():
            skipped.append(SkippedItem(context=context))
        elif refusals := _add_parts(parts, targets.users[item.user.username].iri, client, targets, context):
            failed.extend(refusals)
        elif parts.member:
            created.append(CreatedItem(context=context, iri=targets.users[item.user.username].iri))
        else:
            updated.append(UpdatedItem(context=context, iri=targets.users[item.user.username].iri))
        on_done()
    return StepResult(created=tuple(created), updated=tuple(updated), skipped=tuple(skipped), failed=tuple(failed))


def _missing_parts(item: ProjectMembership, targets: MembershipTargets) -> _MembershipParts:
    is_member = item.user.username in targets.member_usernames
    current = targets.member_groups.get(item.user.username, frozenset()) if is_member else frozenset()
    return _MembershipParts(
        member=not is_member,
        admin=item.role == ProjectRole.ADMIN and _PROJECT_ADMIN_IRI not in current,
        group_iris=tuple(iri for iri in (targets.group_iris[x] for x in item.groups) if iri not in current),
    )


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


def _add_parts(
    parts: _MembershipParts, user_iri: str, client: UserClient, targets: MembershipTargets, context: MembershipContext
) -> list[ProblemDetails]:
    """One problem for each request that the server refuses."""
    reasons = []
    if parts.member and not client.add_user_as_project_member(user_iri, targets.project_iri):
        reasons.append("The project membership could not be added.")
    if parts.admin and not client.add_user_as_project_admin(user_iri, targets.project_iri):
        reasons.append("The project admin membership could not be added.")
    if parts.group_iris and not client.add_user_to_custom_groups(user_iri, list(parts.group_iris)):
        reasons.append("The custom groups could not be added.")
    return [rejection(x, context) for x in reasons]
