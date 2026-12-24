"""The operations that set the permission settings and read the allowed operations."""

from __future__ import annotations

from typing import TYPE_CHECKING
from typing import Any
from typing import assert_type
from unittest.mock import Mock
from unittest.mock import call

import pytest

from dsp_vre._permissions import operations as operations_module
from dsp_vre._permissions.models.user_rights import UserRights
from dsp_vre._permissions.models.visibility_on_server import VisibilityOnServer
from dsp_vre._permissions.primitives import permission_settings as settings_primitives
from dsp_vre._permissions.primitives import rights as rights_primitives
from dsp_vre._project.models.handle import ProjectHandle
from dsp_vre.vre_permissions import Operation
from dsp_vre.vre_permissions import Visibility
from dsp_vre.vre_permissions import allowed_operations
from dsp_vre.vre_permissions import permission_settings
from dsp_vre.vre_permissions import restricted_percent
from dsp_vre.vre_permissions import set_permission_settings
from dsp_vre.vre_permissions import watermark
from dsp_vre.vre_results import ConnectionLostError
from dsp_vre.vre_results import Entry
from dsp_vre.vre_results import Failure
from dsp_vre.vre_results import InvalidInput
from dsp_vre.vre_results import InvalidRestrictedView
from dsp_vre.vre_results import MissingRight
from dsp_vre.vre_results import MissingValue
from dsp_vre.vre_results import NotAttempted
from dsp_vre.vre_results import NotFound
from dsp_vre.vre_results import OutcomeUnknown
from dsp_vre.vre_results import PermissionSetting
from dsp_vre.vre_results import PermissionSettingsContext
from dsp_vre.vre_results import ProblemDetails
from dsp_vre.vre_results import ProjectContext
from dsp_vre.vre_results import Rejected
from dsp_vre.vre_results import Report
from dsp_vre.vre_results import RequiredRole
from dsp_vre.vre_results import Stopped
from dsp_vre.vre_results import Success
from dsp_vre.vre_results import Written
from dsp_vre.vre_session import Session

if TYPE_CHECKING:
    from typing import Never

    from dsp_vre.vre_permissions import ProjectPermissionSettings
    from dsp_vre.vre_results import Progress
    from dsp_vre.vre_results import Result

SHORTCODE = "0854"
SESSION = Session(server="http://localhost:3333", authentication=Mock())
PROJECT = ProjectContext(shortcode=SHORTCODE)
HANDLE = ProjectHandle(server=SESSION.server, shortcode=SHORTCODE, iri="project-iri")
ON_SERVER = VisibilityOnServer(project=HANDLE, member_permission_iri="member", admin_permission_iri="admin")
WITHOUT_ADMIN = VisibilityOnServer(project=HANDLE, member_permission_iri="member")
DEFECT = ConnectionLostError("down")
NO_PROJECT = Failure(NotFound(context=PROJECT))

SETTINGS = PermissionSettingsContext(shortcode=SHORTCODE)
VISIBILITY = PermissionSettingsContext(shortcode=SHORTCODE, setting=PermissionSetting.VISIBILITY)
ADMIN_VISIBILITY = PermissionSettingsContext(shortcode=SHORTCODE, setting=PermissionSetting.ADMIN_VISIBILITY)
RESTRICTED_VIEW = PermissionSettingsContext(shortcode=SHORTCODE, setting=PermissionSetting.RESTRICTED_VIEW)
PRIVATE = permission_settings(visibility=Visibility.PRIVATE, restricted_view=watermark())


@pytest.fixture
def primitives(monkeypatch: pytest.MonkeyPatch) -> Mock:
    """The project exists with an admin visibility, and each write succeeds. `mock_calls` has the calls in order."""
    mock = Mock()
    mock.read_project.return_value = Success(HANDLE)
    mock.read_visibility.return_value = Success(ON_SERVER)
    mock.set_project_visibility.return_value = _written(VISIBILITY)
    mock.remove_admin_visibility.return_value = _written(ADMIN_VISIBILITY)
    mock.set_restricted_view.return_value = _written(RESTRICTED_VIEW)
    mock.read_user_rights.return_value = UserRights(is_system_admin=False, admin_of=frozenset())
    monkeypatch.setattr(operations_module, "read_project", mock.read_project)
    monkeypatch.setattr(rights_primitives, "read_user_rights", mock.read_user_rights)
    for name in ("read_visibility", "set_project_visibility", "remove_admin_visibility", "set_restricted_view"):
        monkeypatch.setattr(settings_primitives, name, getattr(mock, name))
    return mock


def _written(context: PermissionSettingsContext) -> Success[Written]:
    return Success(Written(context=context))


def _report(*outcomes: tuple[PermissionSettingsContext, Result[Any, Any]]) -> Report[Any, Any]:
    return Report(tuple(Entry(step=step, item=SETTINGS, outcome=outcome) for step, outcome in outcomes))


class TestSetPermissionSettings:
    @pytest.mark.parametrize("visibility", list(Visibility))
    def test_each_write_has_an_entry(self, primitives: Mock, visibility: Visibility) -> None:
        settings = permission_settings(visibility=visibility, restricted_view=watermark())
        assert set_permission_settings(SESSION, SHORTCODE, settings) == Success(
            _report(*((x, _written(x)) for x in (VISIBILITY, ADMIN_VISIBILITY, RESTRICTED_VIEW)))
        )
        assert primitives.mock_calls == [
            call.read_visibility(SESSION, SHORTCODE),
            call.set_project_visibility(SESSION, SHORTCODE, visibility, on_server=ON_SERVER),
            call.remove_admin_visibility(SESSION, SHORTCODE, on_server=ON_SERVER),
            call.set_restricted_view(SESSION, SHORTCODE, watermark()),
        ]

    def test_only_the_visibility(self, primitives: Mock) -> None:
        primitives.read_visibility.return_value = Success(WITHOUT_ADMIN)
        result = set_permission_settings(SESSION, SHORTCODE, permission_settings(visibility=Visibility.PUBLIC))
        assert result == Success(_report((VISIBILITY, _written(VISIBILITY))))
        assert primitives.mock_calls == [
            call.read_visibility(SESSION, SHORTCODE),
            call.set_project_visibility(SESSION, SHORTCODE, Visibility.PUBLIC, on_server=WITHOUT_ADMIN),
        ]

    def test_only_the_restricted_view_keeps_the_visibility(self, primitives: Mock) -> None:
        result = set_permission_settings(SESSION, SHORTCODE, permission_settings(restricted_view=watermark()))
        assert result == Success(_report((RESTRICTED_VIEW, _written(RESTRICTED_VIEW))))
        assert primitives.mock_calls == [
            call.read_visibility(SESSION, SHORTCODE),
            call.set_restricted_view(SESSION, SHORTCODE, watermark()),
        ]

    def test_a_project_admin_sets_only_the_restricted_view(self, primitives: Mock) -> None:
        refused = Failure(MissingRight(context=VISIBILITY, needs=RequiredRole.SYSTEM_ADMIN))
        primitives.set_project_visibility.return_value = refused
        assert set_permission_settings(SESSION, SHORTCODE, PRIVATE) == Success(
            _report(
                (VISIBILITY, refused),
                (ADMIN_VISIBILITY, Failure(NotAttempted(context=ADMIN_VISIBILITY, blocked_by=VISIBILITY))),
                (RESTRICTED_VIEW, _written(RESTRICTED_VIEW)),
            )
        )
        primitives.remove_admin_visibility.assert_not_called()

    def test_the_admin_visibility_blocks_nothing(self, primitives: Mock) -> None:
        rejected = Failure(Rejected(context=ADMIN_VISIBILITY, reason="no"))
        primitives.remove_admin_visibility.return_value = rejected
        assert set_permission_settings(SESSION, SHORTCODE, PRIVATE) == Success(
            _report(
                (VISIBILITY, _written(VISIBILITY)),
                (ADMIN_VISIBILITY, rejected),
                (RESTRICTED_VIEW, _written(RESTRICTED_VIEW)),
            )
        )

    @pytest.mark.parametrize(
        ("settings", "needs"),
        [
            (PRIVATE, RequiredRole.SYSTEM_ADMIN),
            (permission_settings(restricted_view=watermark()), RequiredRole.PROJECT_ADMIN),
        ],
    )
    def test_a_user_who_cannot_read_the_visibility_needs_the_right_for_the_input(
        self, primitives: Mock, settings: ProjectPermissionSettings, needs: RequiredRole
    ) -> None:
        refused = MissingRight(context=SETTINGS, needs=RequiredRole.PROJECT_ADMIN)
        primitives.read_visibility.return_value = Failure(refused)
        expected = Failure(MissingRight(context=SETTINGS, needs=needs))
        assert set_permission_settings(SESSION, SHORTCODE, settings) == expected
        assert primitives.mock_calls == [call.read_visibility(SESSION, SHORTCODE)]

    def test_the_project_does_not_exist(self, primitives: Mock) -> None:
        primitives.read_visibility.return_value = NO_PROJECT
        assert set_permission_settings(SESSION, SHORTCODE, PRIVATE) == NO_PROJECT

    def test_invalid_input(self, primitives: Mock) -> None:
        settings = permission_settings(restricted_view=restricted_percent(percent=100))
        problem = ProblemDetails(detail=InvalidRestrictedView(value=100), context=SETTINGS)
        result = set_permission_settings(SESSION, SHORTCODE, settings)
        assert result == Failure(InvalidInput(context=PROJECT, problems=(problem,)))
        assert primitives.mock_calls == []

    def test_no_setting_is_invalid_input(self, primitives: Mock) -> None:
        problem = ProblemDetails(detail=MissingValue(field="visibility or restricted_view"), context=SETTINGS)
        result = set_permission_settings(SESSION, SHORTCODE, permission_settings())
        assert result == Failure(InvalidInput(context=PROJECT, problems=(problem,)))
        assert primitives.mock_calls == []

    def test_a_defect_of_the_read(self, primitives: Mock) -> None:
        primitives.read_visibility.side_effect = DEFECT
        result = set_permission_settings(SESSION, SHORTCODE, PRIVATE)
        assert result == Failure(Stopped(context=PROJECT, report=Report(()), cause=DEFECT))

    def test_a_defect_of_a_write_stops_the_run(self, primitives: Mock) -> None:
        primitives.set_project_visibility.side_effect = DEFECT
        report = _report(
            (VISIBILITY, Failure(OutcomeUnknown(context=VISIBILITY))),
            (ADMIN_VISIBILITY, Failure(NotAttempted(context=ADMIN_VISIBILITY, blocked_by=None))),
            (RESTRICTED_VIEW, Failure(NotAttempted(context=RESTRICTED_VIEW, blocked_by=None))),
        )
        result = set_permission_settings(SESSION, SHORTCODE, PRIVATE)
        assert result == Failure(Stopped(context=PROJECT, report=report, cause=DEFECT))

    @pytest.mark.usefixtures("primitives")
    def test_the_progress(self) -> None:
        events: list[Progress[Any, Any]] = []
        set_permission_settings(SESSION, SHORTCODE, PRIVATE, on_progress=events.append).expect()
        assert [(x.done, x.total) for x in events] == [(1, 3), (2, 3), (3, 3)]


class TestAllowedOperations:
    @pytest.mark.parametrize(
        ("is_system_admin", "admin_of", "project", "expected"),
        [
            (True, (), Success(HANDLE), set(Operation)),
            (True, (), NO_PROJECT, {Operation.CREATE_PROJECT, Operation.CREATE_USERS}),
            (
                False,
                ("project-iri",),
                Success(HANDLE),
                {
                    Operation.SET_LEGAL_SETTINGS,
                    Operation.CREATE_USERS,
                    Operation.CREATE_GROUPS,
                    Operation.ADD_MEMBERSHIPS,
                    Operation.CREATE_DATA_MODEL,
                    Operation.CREATE_CONTROLLED_VOCABULARIES,
                },
            ),
            (False, ("other",), Success(HANDLE), {Operation.CREATE_USERS}),
            (False, ("other",), NO_PROJECT, {Operation.CREATE_USERS}),
            (False, (), Success(HANDLE), set()),
            (False, (), NO_PROJECT, set()),
        ],
    )
    def test_the_operations_of_each_role(
        self,
        primitives: Mock,
        is_system_admin: bool,
        admin_of: tuple[str, ...],
        project: Result[ProjectHandle, NotFound],
        expected: set[Operation],
    ) -> None:
        rights = UserRights(is_system_admin=is_system_admin, admin_of=frozenset(admin_of))
        primitives.read_user_rights.return_value = rights
        primitives.read_project.return_value = project
        assert allowed_operations(SESSION, SHORTCODE) == Success(frozenset(expected))

    @pytest.mark.parametrize("read", ["read_user_rights", "read_project"])
    def test_a_defect(self, primitives: Mock, read: str) -> None:
        getattr(primitives, read).side_effect = DEFECT
        result = allowed_operations(SESSION, SHORTCODE)
        assert result == Failure(Stopped(context=PROJECT, report=Report(()), cause=DEFECT))


@pytest.mark.usefixtures("primitives")
def test_the_type_of_each_result_holds_only_what_the_operation_gives() -> None:
    """mypy checks `assert_type`."""
    result = set_permission_settings(SESSION, SHORTCODE, PRIVATE)
    assert_type(result.expect(), Report[Written, NotFound | MissingRight | Rejected])
    if isinstance(result, Failure):
        assert_type(
            result.problem,
            InvalidInput | NotFound | MissingRight | Stopped[Written, NotFound | MissingRight | Rejected],
        )
    allowed = allowed_operations(SESSION, SHORTCODE)
    assert_type(allowed.expect(), frozenset[Operation])
    if isinstance(allowed, Failure):
        assert_type(allowed.problem, Stopped[Never, Never])
