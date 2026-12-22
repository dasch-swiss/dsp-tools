"""The primitives of the permission settings of a project and of the rights of a user."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING
from typing import Any
from urllib.parse import quote

import pytest

from dsp_vre._core.models.errors import MalformedAnswerError
from dsp_vre._core.models.errors import UnexpectedStatusError
from dsp_vre._core.models.login import Login
from dsp_vre._permissions.models.user_rights import UserRights
from dsp_vre._permissions.models.visibility_on_server import VisibilityOnServer
from dsp_vre._permissions.primitives import permission_settings as primitives
from dsp_vre._permissions.primitives.rights import read_user_rights
from dsp_vre._project.models.handle import ProjectHandle
from dsp_vre.vre_permissions import RestrictedView
from dsp_vre.vre_permissions import Visibility
from dsp_vre.vre_permissions import restricted_percent
from dsp_vre.vre_permissions import restricted_square
from dsp_vre.vre_permissions import watermark
from dsp_vre.vre_results import Failure
from dsp_vre.vre_results import MissingRight
from dsp_vre.vre_results import NotFound
from dsp_vre.vre_results import PermissionSetting
from dsp_vre.vre_results import PermissionSettingsContext
from dsp_vre.vre_results import ProjectContext
from dsp_vre.vre_results import Rejected
from dsp_vre.vre_results import RequiredRole
from dsp_vre.vre_results import Success
from dsp_vre.vre_results import Written
from dsp_vre.vre_session import Session

if TYPE_CHECKING:
    from collections.abc import Callable

    from requests_mock import Mocker

    from dsp_vre.vre_permissions import PermissionSettingsProblem
    from dsp_vre.vre_results import Result

SERVER = "http://localhost:3333"
SESSION = Session(server=SERVER, authentication=Login(server=SERVER, email="a@b.ch", password="p", token="t"))
SHORTCODE = "0854"
ADMIN = "http://www.knora.org/ontology/knora-admin#"
PROJECT_IRI = "http://rdfh.ch/projects/0854"
MEMBER_IRI = "http://rdfh.ch/permissions/0854/member"
ADMIN_IRI = "http://rdfh.ch/permissions/0854/admin"

PERMISSIONS_URL = f"{SERVER}/admin/permissions"
DOAP_URL = f"{PERMISSIONS_URL}/doap"
READ_URL = f"{DOAP_URL}/{quote(PROJECT_IRI, safe='')}"
MEMBER_URL = f"{DOAP_URL}/{quote(MEMBER_IRI, safe='')}"
ADMIN_URL = f"{PERMISSIONS_URL}/{quote(ADMIN_IRI, safe='')}"
PROJECT_URL = f"{SERVER}/admin/projects/shortcode/0854"
RESTRICTED_VIEW_URL = f"{PROJECT_URL}/RestrictedViewSettings"
USER_URL = f"{SERVER}/admin/users/email/a%40b.ch"

PROJECT_HANDLE = ProjectHandle(server=SERVER, shortcode=SHORTCODE, iri=PROJECT_IRI)
ON_SERVER = VisibilityOnServer(project=PROJECT_HANDLE, member_permission_iri=MEMBER_IRI, admin_permission_iri=ADMIN_IRI)
OTHER_KNOWN_VALUES = [
    None,
    replace(ON_SERVER, project=replace(PROJECT_HANDLE, shortcode="0001"), member_permission_iri="x"),
    replace(ON_SERVER, project=replace(PROJECT_HANDLE, server="http://other"), member_permission_iri="x"),
]
SETTINGS = PermissionSettingsContext(shortcode=SHORTCODE)
VISIBILITY = PermissionSettingsContext(shortcode=SHORTCODE, setting=PermissionSetting.VISIBILITY)
ADMIN_VISIBILITY = PermissionSettingsContext(shortcode=SHORTCODE, setting=PermissionSetting.ADMIN_VISIBILITY)
RESTRICTED_VIEW = PermissionSettingsContext(shortcode=SHORTCODE, setting=PermissionSetting.RESTRICTED_VIEW)
NO_PROJECT = Failure(NotFound(context=ProjectContext(shortcode=SHORTCODE)))

PRIVATE_GRANTS = [
    {"additionalInformation": f"{ADMIN}ProjectAdmin", "name": "CR", "permissionCode": None},
    {"additionalInformation": f"{ADMIN}ProjectMember", "name": "D", "permissionCode": None},
]
PUBLIC_GRANTS = [
    *PRIVATE_GRANTS,
    {"additionalInformation": f"{ADMIN}KnownUser", "name": "V", "permissionCode": None},
    {"additionalInformation": f"{ADMIN}UnknownUser", "name": "V", "permissionCode": None},
]
OTHER_PERMISSIONS: list[dict[str, Any]] = [
    {"iri": "class", "forResourceClass": "Book"},
    {"iri": "property", "forGroup": None, "forProperty": "title"},
    {"iri": "custom", "forGroup": "http://rdfh.ch/groups/0854/editors"},
]
MEMBER_PERMISSION = {"iri": MEMBER_IRI, "forGroup": f"{ADMIN}ProjectMember"}
ADMIN_PERMISSION = {"iri": ADMIN_IRI, "forGroup": f"{ADMIN}ProjectAdmin"}


def _mock_read(requests_mock: Mocker, *permissions: dict[str, Any]) -> None:
    requests_mock.get(PROJECT_URL, json={"project": {"id": PROJECT_IRI}})
    requests_mock.get(READ_URL, json={"default_object_access_permissions": [*OTHER_PERMISSIONS, *permissions]})


def _requests(requests_mock: Mocker) -> list[tuple[str, str]]:
    return [(x.method, x.url) for x in requests_mock.request_history]


class TestReadVisibility:
    def test_a_new_project(self, requests_mock: Mocker) -> None:
        _mock_read(requests_mock, MEMBER_PERMISSION, ADMIN_PERMISSION)
        assert primitives.read_visibility(SESSION, SHORTCODE) == Success(ON_SERVER)

    def test_a_project_without_a_visibility(self, requests_mock: Mocker) -> None:
        _mock_read(requests_mock)
        assert primitives.read_visibility(SESSION, SHORTCODE) == Success(VisibilityOnServer(project=PROJECT_HANDLE))

    def test_the_project_does_not_exist(self, requests_mock: Mocker) -> None:
        requests_mock.get(PROJECT_URL, status_code=404)
        assert primitives.read_visibility(SESSION, SHORTCODE) == NO_PROJECT

    def test_the_caller_has_no_right(self, requests_mock: Mocker) -> None:
        requests_mock.get(PROJECT_URL, json={"project": {"id": PROJECT_IRI}})
        requests_mock.get(READ_URL, status_code=403)
        expected = MissingRight(context=SETTINGS, needs=RequiredRole.PROJECT_ADMIN)
        assert primitives.read_visibility(SESSION, SHORTCODE) == Failure(expected)

    def test_defects(self, requests_mock: Mocker) -> None:
        requests_mock.get(PROJECT_URL, json={"project": {"id": PROJECT_IRI}})
        requests_mock.get(READ_URL, status_code=404)
        with pytest.raises(UnexpectedStatusError):
            primitives.read_visibility(SESSION, SHORTCODE)
        requests_mock.get(READ_URL, json={})
        with pytest.raises(MalformedAnswerError):
            primitives.read_visibility(SESSION, SHORTCODE)


class TestSetProjectVisibility:
    @pytest.mark.parametrize(
        ("visibility", "grants"), [(Visibility.PRIVATE, PRIVATE_GRANTS), (Visibility.PUBLIC, PUBLIC_GRANTS)]
    )
    def test_one_request_with_the_known_value(
        self, requests_mock: Mocker, visibility: Visibility, grants: list[dict[str, Any]]
    ) -> None:
        requests_mock.put(MEMBER_URL, json={})
        result = primitives.set_project_visibility(SESSION, SHORTCODE, visibility, on_server=ON_SERVER)
        assert result == Success(Written(context=VISIBILITY))
        assert [x.json() for x in requests_mock.request_history] == [{"hasPermissions": grants}]

    def test_a_project_without_a_visibility_gets_one(self, requests_mock: Mocker) -> None:
        requests_mock.post(DOAP_URL, json={})
        known_value = VisibilityOnServer(project=PROJECT_HANDLE)
        result = primitives.set_project_visibility(SESSION, SHORTCODE, Visibility.PRIVATE, on_server=known_value)
        assert result == Success(Written(context=VISIBILITY))
        assert [x.json() for x in requests_mock.request_history] == [
            {"forGroup": f"{ADMIN}ProjectMember", "forProject": PROJECT_IRI, "hasPermissions": PRIVATE_GRANTS}
        ]

    @pytest.mark.parametrize(
        ("known_value", "method", "url", "needs"),
        [
            (ON_SERVER, "PUT", MEMBER_URL, RequiredRole.SYSTEM_ADMIN),
            (VisibilityOnServer(project=PROJECT_HANDLE), "POST", DOAP_URL, RequiredRole.PROJECT_ADMIN),
        ],
    )
    def test_the_caller_has_no_right(
        self, requests_mock: Mocker, known_value: VisibilityOnServer, method: str, url: str, needs: RequiredRole
    ) -> None:
        requests_mock.request(method, url, status_code=403)
        requests_mock.get(PROJECT_URL, json={"project": {"id": PROJECT_IRI}})
        result = primitives.set_project_visibility(SESSION, SHORTCODE, Visibility.PRIVATE, on_server=known_value)
        assert result == Failure(MissingRight(context=VISIBILITY, needs=needs))


class TestRemoveAdminVisibility:
    def test_one_request_with_the_known_value(self, requests_mock: Mocker) -> None:
        requests_mock.delete(ADMIN_URL, json={})
        result = primitives.remove_admin_visibility(SESSION, SHORTCODE, on_server=ON_SERVER)
        assert result == Success(Written(context=ADMIN_VISIBILITY))
        assert len(requests_mock.request_history) == 1

    def test_a_project_without_an_admin_visibility(self, requests_mock: Mocker) -> None:
        _mock_read(requests_mock, MEMBER_PERMISSION)
        result = primitives.remove_admin_visibility(SESSION, SHORTCODE)
        assert result == Success(Written(context=ADMIN_VISIBILITY))
        assert _requests(requests_mock) == [("GET", PROJECT_URL), ("GET", READ_URL)]


class TestSetRestrictedView:
    @pytest.mark.parametrize(
        ("view", "payload"),
        [
            (restricted_percent(percent=50), {"size": "pct:50"}),
            (restricted_square(max_pixels=512), {"size": "!512,512"}),
            (watermark(), {"watermark": True}),
        ],
    )
    def test_one_request(self, requests_mock: Mocker, view: RestrictedView, payload: dict[str, Any]) -> None:
        requests_mock.post(RESTRICTED_VIEW_URL, json={})
        result = primitives.set_restricted_view(SESSION, SHORTCODE, view)
        assert result == Success(Written(context=RESTRICTED_VIEW))
        assert [x.json() for x in requests_mock.request_history] == [payload]


def _set_private(on_server: VisibilityOnServer | None) -> Result[Written, PermissionSettingsProblem]:
    return primitives.set_project_visibility(SESSION, SHORTCODE, Visibility.PRIVATE, on_server=on_server)


def _remove(on_server: VisibilityOnServer | None) -> Result[Written, PermissionSettingsProblem]:
    return primitives.remove_admin_visibility(SESSION, SHORTCODE, on_server=on_server)


def _restrict(on_server: VisibilityOnServer | None) -> Result[Written, PermissionSettingsProblem]:  # noqa: ARG001  # same signature as the other writes
    return primitives.set_restricted_view(SESSION, SHORTCODE, watermark())


type Write = Callable[[VisibilityOnServer | None], Result[Written, PermissionSettingsProblem]]

VISIBILITY_WRITE = pytest.param(_set_private, "PUT", MEMBER_URL, VISIBILITY, RequiredRole.SYSTEM_ADMIN, id="visibility")
ADMIN_WRITE = pytest.param(_remove, "DELETE", ADMIN_URL, ADMIN_VISIBILITY, RequiredRole.SYSTEM_ADMIN, id="admin")
RESTRICTED_VIEW_WRITE = pytest.param(
    _restrict, "POST", RESTRICTED_VIEW_URL, RESTRICTED_VIEW, RequiredRole.PROJECT_ADMIN, id="restricted-view"
)


@pytest.mark.parametrize(
    ("write", "method", "url", "context", "needs"), [VISIBILITY_WRITE, ADMIN_WRITE, RESTRICTED_VIEW_WRITE]
)
class TestEachWrite:
    def test_the_caller_has_no_right(
        self,
        requests_mock: Mocker,
        write: Write,
        method: str,
        url: str,
        context: PermissionSettingsContext,
        needs: RequiredRole,
    ) -> None:
        requests_mock.request(method, url, status_code=403)
        requests_mock.get(PROJECT_URL, json={"project": {"id": PROJECT_IRI}})
        assert write(ON_SERVER) == Failure(MissingRight(context=context, needs=needs))

    @pytest.mark.parametrize("status", [400, 404])
    def test_the_server_rejects_the_write(
        self,
        requests_mock: Mocker,
        write: Write,
        method: str,
        url: str,
        context: PermissionSettingsContext,
        needs: RequiredRole,  # noqa: ARG002
        status: int,
    ) -> None:
        requests_mock.request(method, url, status_code=status, json={"message": "No."})
        requests_mock.get(PROJECT_URL, json={"project": {"id": PROJECT_IRI}})
        assert write(ON_SERVER) == Failure(Rejected(context=context, reason="No."))

    @pytest.mark.parametrize("status", [400, 403, 404])
    def test_the_project_does_not_exist(
        self,
        requests_mock: Mocker,
        write: Write,
        method: str,
        url: str,
        context: PermissionSettingsContext,  # noqa: ARG002
        needs: RequiredRole,  # noqa: ARG002
        status: int,
    ) -> None:
        requests_mock.request(method, url, status_code=status)
        requests_mock.get(PROJECT_URL, status_code=404)
        assert write(ON_SERVER) == NO_PROJECT

    def test_an_unexpected_status_is_a_defect(
        self,
        requests_mock: Mocker,
        write: Write,
        method: str,
        url: str,
        context: PermissionSettingsContext,  # noqa: ARG002
        needs: RequiredRole,  # noqa: ARG002
    ) -> None:
        requests_mock.request(method, url, status_code=409)
        with pytest.raises(UnexpectedStatusError):
            write(ON_SERVER)


@pytest.mark.parametrize(("write", "method", "url", "context", "needs"), [VISIBILITY_WRITE, ADMIN_WRITE])
class TestWithoutTheKnownValue:
    @pytest.mark.parametrize("known_value", OTHER_KNOWN_VALUES, ids=["no known value", "other project", "other server"])
    def test_it_reads_the_visibility(
        self,
        requests_mock: Mocker,
        write: Write,
        method: str,
        url: str,
        context: PermissionSettingsContext,
        needs: RequiredRole,  # noqa: ARG002
        known_value: VisibilityOnServer | None,
    ) -> None:
        _mock_read(requests_mock, MEMBER_PERMISSION, ADMIN_PERMISSION)
        requests_mock.request(method, url, json={})
        assert write(known_value) == Success(Written(context=context))
        assert _requests(requests_mock) == [("GET", PROJECT_URL), ("GET", READ_URL), (method, url)]

    def test_a_refused_read_is_a_problem_of_the_write(
        self,
        requests_mock: Mocker,
        write: Write,
        method: str,  # noqa: ARG002
        url: str,  # noqa: ARG002
        context: PermissionSettingsContext,
        needs: RequiredRole,
    ) -> None:
        requests_mock.get(PROJECT_URL, json={"project": {"id": PROJECT_IRI}})
        requests_mock.get(READ_URL, status_code=403)
        assert write(None) == Failure(MissingRight(context=context, needs=needs))

    def test_the_read_finds_no_project(
        self,
        requests_mock: Mocker,
        write: Write,
        method: str,  # noqa: ARG002
        url: str,  # noqa: ARG002
        context: PermissionSettingsContext,  # noqa: ARG002
        needs: RequiredRole,  # noqa: ARG002
    ) -> None:
        requests_mock.get(PROJECT_URL, status_code=404)
        assert write(None) == NO_PROJECT


class TestReadUserRights:
    @pytest.mark.parametrize(
        ("groups", "rights"),
        [
            ({}, UserRights(is_system_admin=False, admin_of=frozenset())),
            (
                {f"{ADMIN}SystemProject": [f"{ADMIN}SystemAdmin"]},
                UserRights(is_system_admin=True, admin_of=frozenset()),
            ),
            (
                {
                    PROJECT_IRI: [f"{ADMIN}ProjectMember", f"{ADMIN}ProjectAdmin"],
                    "member-only": [f"{ADMIN}ProjectMember"],
                },
                UserRights(is_system_admin=False, admin_of=frozenset({PROJECT_IRI})),
            ),
        ],
    )
    def test_the_roles(self, requests_mock: Mocker, groups: dict[str, list[str]], rights: UserRights) -> None:
        requests_mock.get(USER_URL, json={"user": {"permissions": {"groupsPerProject": groups}}})
        assert read_user_rights(SESSION) == rights

    def test_defects(self, requests_mock: Mocker) -> None:
        requests_mock.get(USER_URL, status_code=404)
        with pytest.raises(UnexpectedStatusError):
            read_user_rights(SESSION)
        requests_mock.get(USER_URL, json={"user": {}})
        with pytest.raises(MalformedAnswerError):
            read_user_rights(SESSION)
