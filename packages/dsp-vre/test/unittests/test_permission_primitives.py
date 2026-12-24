"""The primitives of the users, the custom groups and the memberships."""

from __future__ import annotations

import logging
from dataclasses import replace
from typing import TYPE_CHECKING
from typing import Any
from urllib.parse import quote

import pytest

from dsp_vre._core.models.errors import MalformedAnswerError
from dsp_vre._core.models.errors import ServerError
from dsp_vre._core.models.errors import UnexpectedStatusError
from dsp_vre._core.models.login import Login
from dsp_vre._permissions.models.group_membership import GroupMembership
from dsp_vre._permissions.models.handles import GroupHandles
from dsp_vre._permissions.models.handles import UserHandle
from dsp_vre._permissions.primitives import groups
from dsp_vre._permissions.primitives import memberships
from dsp_vre._permissions.primitives import users
from dsp_vre._project.models.handle import ProjectHandle
from dsp_vre.vre_permissions import group
from dsp_vre.vre_permissions import user
from dsp_vre.vre_permissions import user_account
from dsp_vre.vre_results import AlreadyExists
from dsp_vre.vre_results import Created
from dsp_vre.vre_results import Failure
from dsp_vre.vre_results import GroupContext
from dsp_vre.vre_results import GroupMembershipContext
from dsp_vre.vre_results import MembershipContext
from dsp_vre.vre_results import MissingRight
from dsp_vre.vre_results import NotFound
from dsp_vre.vre_results import ProjectAdminContext
from dsp_vre.vre_results import ProjectContext
from dsp_vre.vre_results import Rejected
from dsp_vre.vre_results import RequiredRole
from dsp_vre.vre_results import Success
from dsp_vre.vre_results import UserContext
from dsp_vre.vre_results import UserMismatch
from dsp_vre.vre_results import Written
from dsp_vre.vre_session import Session
from dsp_vre.vre_texts import Language
from dsp_vre.vre_texts import description

if TYPE_CHECKING:
    from collections.abc import Callable

    from requests_mock import Mocker

    from dsp_vre.vre_results import Context

SERVER = "http://localhost:3333"
SESSION = Session(server=SERVER, authentication=Login(server=SERVER, email="e", password="p", token="t"))
SHORTCODE = "0854"
PROJECT_IRI = "http://rdfh.ch/projects/0854"
GROUP_IRI = "http://rdfh.ch/groups/0854/editors"
JDOE_IRI = "http://rdfh.ch/users/jdoe"
OTHER_IRI = "http://rdfh.ch/users/other"

USERS_URL = f"{SERVER}/admin/users"
BY_USERNAME = f"{USERS_URL}/username/jdoe"
BY_EMAIL = f"{USERS_URL}/email/jdoe%40example.com"
GROUPS_URL = f"{SERVER}/admin/groups"
PROJECT_URL = f"{SERVER}/admin/projects/shortcode/0854"

JDOE = user(
    username="jdoe",
    email="jdoe@example.com",
    given_name="Jane",
    family_name="Doe",
    password="a-secret-password",
    language=Language.DE,
)
ACCOUNT = user_account(username="jdoe", email="jdoe@example.com")
EDITORS = group(name="editors", description=description(en="Editors"))
USER = UserContext(username="jdoe")
GROUP = GroupContext(group="editors")

PROJECT_HANDLE = ProjectHandle(server=SERVER, shortcode=SHORTCODE, iri=PROJECT_IRI)
USER_HANDLE = UserHandle(server=SERVER, account=ACCOUNT, iri=JDOE_IRI)
GROUP_HANDLES = GroupHandles(server=SERVER, shortcode=SHORTCODE, iris={"editors": GROUP_IRI})


def _user_json(iri: str = JDOE_IRI, username: str = "jdoe", email: str = "jdoe@example.com") -> dict[str, Any]:
    return {"user": {"id": iri, "username": username, "email": email}}


def _groups_json(*names: str, project: str = PROJECT_IRI) -> dict[str, Any]:
    return {"groups": [{"id": GROUP_IRI, "name": x, "project": {"id": project}} for x in names]}


class TestCreateUser:
    def test_one_request(self, requests_mock: Mocker) -> None:
        requests_mock.post(USERS_URL, json=_user_json())
        assert users.create_user(SESSION, JDOE) == Success(Created(context=USER, iri=JDOE_IRI))
        assert [x.json() for x in requests_mock.request_history] == [
            {
                "username": "jdoe",
                "email": "jdoe@example.com",
                "givenName": "Jane",
                "familyName": "Doe",
                "password": "a-secret-password",
                "lang": "de",
                "status": True,
                "systemAdmin": False,
            }
        ]

    @pytest.mark.parametrize("status", [400, 403])
    def test_the_username_exists(self, requests_mock: Mocker, status: int) -> None:
        requests_mock.post(USERS_URL, status_code=status)
        requests_mock.get(BY_USERNAME, json=_user_json(OTHER_IRI, email="other@example.com"))
        requests_mock.get(BY_EMAIL, json=_user_json(JDOE_IRI))
        assert users.create_user(SESSION, JDOE) == Failure(AlreadyExists(context=USER, iri=OTHER_IRI))

    def test_the_email_exists(self, requests_mock: Mocker) -> None:
        requests_mock.post(USERS_URL, status_code=400)
        requests_mock.get(BY_USERNAME, status_code=404)
        requests_mock.get(BY_EMAIL, json=_user_json(OTHER_IRI, username="other"))
        assert users.create_user(SESSION, JDOE) == Failure(AlreadyExists(context=USER, iri=OTHER_IRI))

    def test_the_caller_has_no_right(self, requests_mock: Mocker) -> None:
        requests_mock.post(USERS_URL, status_code=403)
        requests_mock.get(BY_USERNAME, status_code=404)
        requests_mock.get(BY_EMAIL, status_code=404)
        expected = MissingRight(context=USER, needs=RequiredRole.PROJECT_ADMIN)
        assert users.create_user(SESSION, JDOE) == Failure(expected)

    def test_the_server_rejects_the_user(self, requests_mock: Mocker) -> None:
        requests_mock.post(USERS_URL, status_code=400, json={"message": "No."})
        requests_mock.get(BY_USERNAME, status_code=404)
        requests_mock.get(BY_EMAIL, status_code=404)
        assert users.create_user(SESSION, JDOE) == Failure(Rejected(context=USER, reason="No."))

    def test_an_answer_without_the_iri_is_a_defect(self, requests_mock: Mocker) -> None:
        requests_mock.post(USERS_URL, json={"user": {}})
        with pytest.raises(MalformedAnswerError, match=r"user\.id"):
            users.create_user(SESSION, JDOE)

    @pytest.mark.parametrize("status", [200, 400, 500])
    def test_the_password_is_not_in_the_log(
        self, requests_mock: Mocker, caplog: pytest.LogCaptureFixture, status: int
    ) -> None:
        requests_mock.post(USERS_URL, status_code=status, json=_user_json())
        requests_mock.get(BY_USERNAME, json=_user_json())
        with caplog.at_level(logging.DEBUG):
            if status == 500:
                with pytest.raises(ServerError):
                    users.create_user(SESSION, JDOE)
            else:
                users.create_user(SESSION, JDOE)
        assert "givenName" in caplog.text
        assert JDOE.password not in caplog.text


class TestReadUser:
    def test_a_system_admin_needs_one_read(self, requests_mock: Mocker) -> None:
        requests_mock.get(BY_USERNAME, json=_user_json())
        assert users.read_user(SESSION, ACCOUNT) == Success(USER_HANDLE)
        assert len(requests_mock.request_history) == 1

    def test_the_server_hides_the_username_and_the_email(self, requests_mock: Mocker) -> None:
        requests_mock.get(BY_USERNAME, json=_user_json(username="", email=""))
        requests_mock.get(BY_EMAIL, json=_user_json(username="", email=""))
        assert users.read_user(SESSION, ACCOUNT) == Success(USER_HANDLE)

    @pytest.mark.parametrize("status", [400, 404])
    def test_no_user_has_the_username_or_the_email(self, requests_mock: Mocker, status: int) -> None:
        requests_mock.get(BY_USERNAME, status_code=status)
        requests_mock.get(BY_EMAIL, status_code=status)
        assert users.read_user(SESSION, ACCOUNT) == Failure(NotFound(context=USER))

    @pytest.mark.parametrize(
        ("username_exists", "email_exists"), [(True, True), (True, False), (False, True)], ids=["both", "name", "email"]
    )
    @pytest.mark.parametrize("hidden", [True, False])
    def test_another_person(
        self, requests_mock: Mocker, *, username_exists: bool, email_exists: bool, hidden: bool
    ) -> None:
        by_username = _user_json(OTHER_IRI, email="" if hidden else "other@example.com")
        by_email = _user_json(JDOE_IRI, username="" if hidden else "other", email="" if hidden else ACCOUNT.email)
        requests_mock.get(BY_USERNAME, json=by_username, status_code=200 if username_exists else 404)
        requests_mock.get(BY_EMAIL, json=by_email, status_code=200 if email_exists else 404)
        assert users.read_user(SESSION, ACCOUNT) == Failure(
            UserMismatch(context=USER, email=ACCOUNT.email, username_exists=username_exists, email_exists=email_exists)
        )

    def test_an_unexpected_status_is_a_defect(self, requests_mock: Mocker) -> None:
        requests_mock.get(BY_USERNAME, status_code=403)
        with pytest.raises(UnexpectedStatusError):
            users.read_user(SESSION, ACCOUNT)


class TestGroups:
    def test_one_request_with_the_handle(self, requests_mock: Mocker) -> None:
        requests_mock.post(GROUPS_URL, json={"group": {"id": GROUP_IRI}})
        result = groups.create_group(SESSION, SHORTCODE, EDITORS, project=PROJECT_HANDLE)
        assert result == Success(Created(context=GROUP, iri=GROUP_IRI))
        assert [x.json() for x in requests_mock.request_history] == [
            {
                "name": "editors",
                "descriptions": [{"value": "Editors", "language": "en"}],
                "project": PROJECT_IRI,
                "status": True,
                "selfjoin": False,
            }
        ]

    @pytest.mark.parametrize(
        "handle", [None, replace(PROJECT_HANDLE, shortcode="0001"), replace(PROJECT_HANDLE, server="other")]
    )
    def test_without_a_handle_of_the_project_it_reads_the_project(
        self, requests_mock: Mocker, handle: ProjectHandle | None
    ) -> None:
        requests_mock.get(PROJECT_URL, json={"project": {"id": "read-iri"}})
        requests_mock.post(GROUPS_URL, json={"group": {"id": GROUP_IRI}})
        groups.create_group(SESSION, SHORTCODE, EDITORS, project=handle).expect()
        assert requests_mock.request_history[-1].json()["project"] == "read-iri"

    def test_the_project_does_not_exist(self, requests_mock: Mocker) -> None:
        requests_mock.get(PROJECT_URL, status_code=404)
        expected = Failure(NotFound(context=ProjectContext(shortcode=SHORTCODE)))
        assert groups.create_group(SESSION, SHORTCODE, EDITORS) == expected
        assert groups.read_groups(SESSION, SHORTCODE) == expected

    @pytest.mark.parametrize("status", [400, 403])
    def test_the_group_exists(self, requests_mock: Mocker, status: int) -> None:
        requests_mock.post(GROUPS_URL, status_code=status)
        requests_mock.get(GROUPS_URL, json=_groups_json("readers", "editors"))
        result = groups.create_group(SESSION, SHORTCODE, EDITORS, project=PROJECT_HANDLE)
        assert result == Failure(AlreadyExists(context=GROUP, iri=GROUP_IRI))

    def test_a_group_of_another_project_has_the_name(self, requests_mock: Mocker) -> None:
        requests_mock.post(GROUPS_URL, status_code=400, json={"message": "It exists."})
        requests_mock.get(GROUPS_URL, json=_groups_json("editors", project="other"))
        requests_mock.get(PROJECT_URL, json={"project": {"id": PROJECT_IRI}})
        result = groups.create_group(SESSION, SHORTCODE, EDITORS, project=PROJECT_HANDLE)
        assert result == Failure(Rejected(context=GROUP, reason="It exists."))

    def test_the_caller_has_no_right(self, requests_mock: Mocker) -> None:
        requests_mock.post(GROUPS_URL, status_code=403)
        requests_mock.get(GROUPS_URL, json=_groups_json())
        requests_mock.get(PROJECT_URL, json={"project": {"id": PROJECT_IRI}})
        result = groups.create_group(SESSION, SHORTCODE, EDITORS, project=PROJECT_HANDLE)
        assert result == Failure(MissingRight(context=GROUP, needs=RequiredRole.PROJECT_ADMIN))

    @pytest.mark.parametrize("status", [400, 403])
    def test_the_project_of_the_handle_disappeared(self, requests_mock: Mocker, status: int) -> None:
        requests_mock.post(GROUPS_URL, status_code=status)
        requests_mock.get(GROUPS_URL, json=_groups_json())
        requests_mock.get(PROJECT_URL, status_code=404)
        result = groups.create_group(SESSION, SHORTCODE, EDITORS, project=PROJECT_HANDLE)
        assert result == Failure(NotFound(context=ProjectContext(shortcode=SHORTCODE)))

    def test_read_groups_gives_only_the_groups_of_the_project(self, requests_mock: Mocker) -> None:
        other = _groups_json("readers", project="other")["groups"]
        requests_mock.get(GROUPS_URL, json={"groups": [*other, *_groups_json("editors")["groups"]]})
        assert groups.read_groups(SESSION, SHORTCODE, project=PROJECT_HANDLE) == Success(GROUP_HANDLES)

    def test_an_unexpected_status_of_the_read_is_a_defect(self, requests_mock: Mocker) -> None:
        requests_mock.get(GROUPS_URL, status_code=403)
        with pytest.raises(UnexpectedStatusError):
            groups.read_groups(SESSION, SHORTCODE, project=PROJECT_HANDLE)


MEMBER = MembershipContext(shortcode=SHORTCODE, username="jdoe")
ADMIN = ProjectAdminContext(shortcode=SHORTCODE, username="jdoe")
IN_GROUP = GroupMembershipContext(shortcode=SHORTCODE, group="editors", username="jdoe")
IN_EDITORS = GroupMembership(group="editors", user=ACCOUNT)


def _add_member(project: ProjectHandle | None = PROJECT_HANDLE, handle: UserHandle | None = USER_HANDLE) -> object:
    return memberships.add_project_member(SESSION, SHORTCODE, ACCOUNT, project=project, user=handle)


def _add_admin(project: ProjectHandle | None = PROJECT_HANDLE, handle: UserHandle | None = USER_HANDLE) -> object:
    return memberships.add_project_admin(SESSION, SHORTCODE, ACCOUNT, project=project, user=handle)


def _add_to_group(project: ProjectHandle | None = PROJECT_HANDLE, handle: UserHandle | None = USER_HANDLE) -> object:
    group_handles = GROUP_HANDLES if project == PROJECT_HANDLE else None
    return memberships.add_group_member(SESSION, SHORTCODE, IN_EDITORS, groups=group_handles, user=handle)


def _route(route: str, target: str) -> str:
    return f"{USERS_URL}/iri/{quote(JDOE_IRI, safe='')}/{route}/{quote(target, safe='')}"


ADMIN_URL = _route("project-admin-memberships", PROJECT_IRI)
MEMBERS_URL = f"{PROJECT_URL}/members"
ADMINS_URL = f"{PROJECT_URL}/admin-members"
WRITES = [
    pytest.param(_add_member, _route("project-memberships", PROJECT_IRI), MEMBERS_URL, MEMBER, id="member"),
    pytest.param(_add_admin, ADMIN_URL, ADMINS_URL, ADMIN, id="admin"),
    pytest.param(
        _add_to_group,
        _route("group-memberships", GROUP_IRI),
        f"{GROUPS_URL}/{quote(GROUP_IRI, safe='')}/members",
        IN_GROUP,
        id="group",
    ),
]


def _members(*iris: str) -> dict[str, Any]:
    return {"members": [{"id": x} for x in iris]}


@pytest.mark.parametrize(("write", "url", "members_url", "context"), WRITES)
class TestMembershipWrites:
    def test_one_request_with_the_handles(
        self,
        requests_mock: Mocker,
        write: Callable[..., object],
        url: str,
        members_url: str,  # noqa: ARG002
        context: Context,
    ) -> None:
        requests_mock.post(url)
        assert write() == Success(Written(context=context))
        assert [(x.method, x.url, x.body) for x in requests_mock.request_history] == [("POST", url, None)]

    @pytest.mark.parametrize(
        "user_handle",
        [
            None,
            replace(USER_HANDLE, server="other"),
            replace(USER_HANDLE, account=user_account(username="jdoe", email="other@example.com")),
        ],
    )
    def test_without_the_handles_it_reads_the_items(
        self,
        requests_mock: Mocker,
        write: Callable[..., object],
        url: str,
        members_url: str,  # noqa: ARG002
        context: Context,
        user_handle: UserHandle | None,
    ) -> None:
        requests_mock.post(url)
        requests_mock.get(PROJECT_URL, json={"project": {"id": PROJECT_IRI}})
        requests_mock.get(GROUPS_URL, json=_groups_json("editors"))
        requests_mock.get(BY_USERNAME, json=_user_json())
        assert write(None, user_handle) == Success(Written(context=context))
        assert BY_USERNAME in [x.url for x in requests_mock.request_history]

    def test_the_project_does_not_exist(
        self,
        requests_mock: Mocker,
        write: Callable[..., object],
        url: str,  # noqa: ARG002
        members_url: str,  # noqa: ARG002
        context: Context,  # noqa: ARG002
    ) -> None:
        requests_mock.get(PROJECT_URL, status_code=404)
        assert write(None) == Failure(NotFound(context=ProjectContext(shortcode=SHORTCODE)))

    def test_another_person_has_the_username(
        self,
        requests_mock: Mocker,
        write: Callable[..., object],
        url: str,
        members_url: str,  # noqa: ARG002
        context: Context,  # noqa: ARG002
    ) -> None:
        requests_mock.post(url)
        requests_mock.get(BY_USERNAME, json=_user_json(email="other@example.com"))
        requests_mock.get(BY_EMAIL, status_code=404)
        expected = UserMismatch(context=USER, email=ACCOUNT.email, username_exists=True, email_exists=False)
        assert write(PROJECT_HANDLE, None) == Failure(expected)
        assert [x.method for x in requests_mock.request_history] == ["GET", "GET"]

    def test_the_membership_exists(
        self, requests_mock: Mocker, write: Callable[..., object], url: str, members_url: str, context: Context
    ) -> None:
        requests_mock.post(url, status_code=400)
        requests_mock.get(members_url, json=_members(OTHER_IRI, JDOE_IRI))
        assert write() == Failure(AlreadyExists(context=context))

    def test_the_caller_has_no_right(
        self,
        requests_mock: Mocker,
        write: Callable[..., object],
        url: str,
        members_url: str,  # noqa: ARG002
        context: Context,
    ) -> None:
        requests_mock.post(url, status_code=403)
        requests_mock.get(PROJECT_URL, json={"project": {"id": PROJECT_IRI}})
        assert write() == Failure(MissingRight(context=context, needs=RequiredRole.PROJECT_ADMIN))

    def test_the_server_rejects_the_write_and_hides_the_members(
        self, requests_mock: Mocker, write: Callable[..., object], url: str, members_url: str, context: Context
    ) -> None:
        requests_mock.post(url, status_code=400, json={"message": "A built-in user."})
        requests_mock.get(members_url, status_code=403)
        requests_mock.get(MEMBERS_URL, status_code=403)
        requests_mock.get(PROJECT_URL, json={"project": {"id": PROJECT_IRI}})
        assert write() == Failure(Rejected(context=context, reason="A built-in user."))

    def test_an_unexpected_status_is_a_defect(
        self,
        requests_mock: Mocker,
        write: Callable[..., object],
        url: str,
        members_url: str,  # noqa: ARG002
        context: Context,  # noqa: ARG002
    ) -> None:
        requests_mock.post(url, status_code=409)
        with pytest.raises(UnexpectedStatusError):
            write()


def test_a_project_admin_must_be_a_member(requests_mock: Mocker) -> None:
    requests_mock.post(ADMIN_URL, status_code=400)
    requests_mock.get(ADMINS_URL, json=_members())
    requests_mock.get(MEMBERS_URL, json=_members(OTHER_IRI))
    assert _add_admin() == Failure(NotFound(context=MEMBER))


@pytest.mark.parametrize("other", [replace(GROUP_HANDLES, shortcode="0001"), replace(GROUP_HANDLES, server="other")])
def test_the_groups_of_another_project_are_read_again(requests_mock: Mocker, other: GroupHandles) -> None:
    requests_mock.get(PROJECT_URL, json={"project": {"id": PROJECT_IRI}})
    requests_mock.get(GROUPS_URL, json=_groups_json("readers"))
    result = memberships.add_group_member(SESSION, SHORTCODE, IN_EDITORS, groups=other, user=USER_HANDLE)
    assert result == Failure(NotFound(context=GROUP))
