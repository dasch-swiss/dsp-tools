"""The operations that write users, custom groups and memberships."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING
from typing import Any
from typing import assert_type
from unittest.mock import Mock
from unittest.mock import call

import pytest

from dsp_vre._permissions import operations as operations_module
from dsp_vre._permissions.models.group_membership import GroupMembership
from dsp_vre._permissions.models.handles import GroupHandles
from dsp_vre._permissions.models.handles import UserHandle
from dsp_vre._permissions.primitives import groups as group_primitives
from dsp_vre._permissions.primitives import memberships as membership_primitives
from dsp_vre._permissions.primitives import users as user_primitives
from dsp_vre._project.models.handle import ProjectHandle
from dsp_vre.vre_permissions import ProjectRole
from dsp_vre.vre_permissions import add_or_skip_memberships
from dsp_vre.vre_permissions import create_or_ensure_users
from dsp_vre.vre_permissions import create_or_skip_groups
from dsp_vre.vre_permissions import create_or_skip_users
from dsp_vre.vre_permissions import create_users
from dsp_vre.vre_permissions import group
from dsp_vre.vre_permissions import membership
from dsp_vre.vre_permissions import user
from dsp_vre.vre_permissions import user_account
from dsp_vre.vre_results import AlreadyExists
from dsp_vre.vre_results import ConnectionLostError
from dsp_vre.vre_results import Created
from dsp_vre.vre_results import DuplicateName
from dsp_vre.vre_results import Entry
from dsp_vre.vre_results import Existing
from dsp_vre.vre_results import Failure
from dsp_vre.vre_results import GroupContext
from dsp_vre.vre_results import GroupMembershipContext
from dsp_vre.vre_results import InvalidFormat
from dsp_vre.vre_results import InvalidInput
from dsp_vre.vre_results import MembershipContext
from dsp_vre.vre_results import MissingRight
from dsp_vre.vre_results import NotAttempted
from dsp_vre.vre_results import NotFound
from dsp_vre.vre_results import NotSupportedYet
from dsp_vre.vre_results import OutcomeUnknown
from dsp_vre.vre_results import ProblemDetails
from dsp_vre.vre_results import ProjectAdminContext
from dsp_vre.vre_results import ProjectContext
from dsp_vre.vre_results import Rejected
from dsp_vre.vre_results import Report
from dsp_vre.vre_results import ServerContext
from dsp_vre.vre_results import Stopped
from dsp_vre.vre_results import Success
from dsp_vre.vre_results import UserMismatch
from dsp_vre.vre_results import Written
from dsp_vre.vre_session import Session
from dsp_vre.vre_texts import description

if TYPE_CHECKING:
    from collections.abc import Callable

    from dsp_vre.vre_permissions import User
    from dsp_vre.vre_permissions import UserAccount
    from dsp_vre.vre_results import Context
    from dsp_vre.vre_results import Progress
    from dsp_vre.vre_results import Result

SHORTCODE = "0854"
SESSION = Session(server="http://localhost:3333", authentication=Mock())
SERVER = ServerContext(server=SESSION.server)
PROJECT = ProjectContext(shortcode=SHORTCODE)
HANDLE = ProjectHandle(server=SESSION.server, shortcode=SHORTCODE, iri="project-iri")
GROUPS = GroupHandles(server=SESSION.server, shortcode=SHORTCODE, iris={"editors": "editors-iri"})
DEFECT = ConnectionLostError("down")
NO_PROJECT = Failure(NotFound(context=PROJECT))


def _user(name: str) -> User:
    return user(username=name, email=f"{name}@example.com", given_name="G", family_name="F", password="secret")


def _account(name: str) -> UserAccount:
    return user_account(username=name, email=f"{name}@example.com")


def _user_handle(name: str) -> UserHandle:
    return UserHandle(server=SESSION.server, account=_account(name), iri=f"{name}-iri")


JDOE, ALICE = _user("jdoe"), _user("alice")
JDOE_CONTEXT, ALICE_CONTEXT = JDOE.as_context(), ALICE.as_context()
JDOE_EXISTS = Failure(AlreadyExists(context=JDOE_CONTEXT, iri="found-iri"))
ALICE_CREATED = Success(Created(context=ALICE_CONTEXT, iri="alice-iri"))
MISMATCH = Failure(
    UserMismatch(context=JDOE_CONTEXT, email="jdoe@example.com", username_exists=True, email_exists=False)
)


def _report(*entries: tuple[Context, Context, Result[Any, Any]]) -> Report[Any, Any]:
    return Report(tuple(Entry(step=step, item=item, outcome=outcome) for step, item, outcome in entries))


def _users_report(jdoe: Result[Any, Any], alice: Result[Any, Any] = ALICE_CREATED) -> Report[Any, Any]:
    return _report((JDOE_CONTEXT, JDOE_CONTEXT, jdoe), (ALICE_CONTEXT, ALICE_CONTEXT, alice))


@pytest.fixture
def primitives(monkeypatch: pytest.MonkeyPatch) -> Mock:
    """The project exists with the group `editors`, and each write succeeds. `mock_calls` has the calls in order."""
    mock = Mock()
    mock.read_project.return_value = Success(HANDLE)
    mock.read_groups.return_value = Success(GROUPS)
    mock.read_user.side_effect = lambda _, account: Success(_user_handle(account.username))
    mock.create_user.side_effect = lambda _, x: Success(Created(context=x.as_context(), iri=f"{x.username}-iri"))
    mock.create_group.side_effect = lambda _s, _c, x, **_: Success(Created(context=x.as_context(), iri=f"{x.name}-iri"))
    mock.add_project_member.side_effect = lambda _s, _c, x, **_: Success(Written(context=_member(x.username)))
    mock.add_project_admin.side_effect = lambda _s, _c, x, **_: Success(Written(context=_admin(x.username)))
    mock.add_group_member.side_effect = lambda _s, _c, x, **_: Success(
        Written(context=_in_group(x.group, x.user.username))
    )
    monkeypatch.setattr(operations_module, "read_project", mock.read_project)
    for module, names in (
        (user_primitives, ("create_user", "read_user")),
        (group_primitives, ("create_group", "read_groups")),
        (membership_primitives, ("add_project_member", "add_project_admin", "add_group_member")),
    ):
        for name in names:
            monkeypatch.setattr(module, name, getattr(mock, name))
    return mock


@pytest.mark.parametrize("operation", [create_users, create_or_skip_users, create_or_ensure_users])
class TestEachVariantOfTheUsers:
    def test_new_users(self, primitives: Mock, operation: Callable[..., object]) -> None:
        jdoe = Success(Created(context=JDOE_CONTEXT, iri="jdoe-iri"))
        assert operation(SESSION, [JDOE, ALICE]) == Success(_users_report(jdoe))
        assert primitives.mock_calls == [call.create_user(SESSION, JDOE), call.create_user(SESSION, ALICE)]

    def test_all_problems_of_the_input_at_once(self, primitives: Mock, operation: Callable[..., object]) -> None:
        invalid = replace(ALICE, email="alice")
        problems = (
            ProblemDetails(detail=InvalidFormat(field="email", value="alice"), context=ALICE_CONTEXT),
            ProblemDetails(detail=DuplicateName(name="jdoe"), context=JDOE_CONTEXT),
        )
        expected = Failure(InvalidInput(context=SERVER, problems=problems))
        assert operation(SESSION, [JDOE, invalid, JDOE]) == expected
        assert primitives.mock_calls == []

    def test_two_users_with_one_email(self, primitives: Mock, operation: Callable[..., object]) -> None:
        same_email = replace(ALICE, email=JDOE.email)
        problems = tuple(
            ProblemDetails(detail=DuplicateName(name=JDOE.email), context=x) for x in (JDOE_CONTEXT, ALICE_CONTEXT)
        )
        expected = Failure(InvalidInput(context=SERVER, problems=problems))
        assert operation(SESSION, [JDOE, _user("bob"), same_email]) == expected
        assert primitives.mock_calls == []

    @pytest.mark.parametrize(
        "problem", [MissingRight(context=JDOE_CONTEXT), Rejected(context=JDOE_CONTEXT, reason="no")]
    )
    def test_a_failure_does_not_block_the_other_users(
        self, primitives: Mock, operation: Callable[..., object], problem: MissingRight | Rejected
    ) -> None:
        primitives.create_user.side_effect = [Failure(problem), ALICE_CREATED]
        assert operation(SESSION, [JDOE, ALICE]) == Success(_users_report(Failure(problem)))

    def test_a_defect_stops_the_run(self, primitives: Mock, operation: Callable[..., object]) -> None:
        primitives.create_user.side_effect = DEFECT
        report = _users_report(
            Failure(OutcomeUnknown(context=JDOE_CONTEXT)),
            Failure(NotAttempted(context=ALICE_CONTEXT, blocked_by=None)),
        )
        expected = Failure(Stopped(context=SERVER, report=report, cause=DEFECT))
        assert operation(SESSION, [JDOE, ALICE]) == expected

    @pytest.mark.usefixtures("primitives")
    def test_the_progress(self, operation: Callable[..., Result[Report[Any, Any], Any]]) -> None:
        events: list[Progress[Any, Any]] = []
        report = operation(SESSION, [JDOE, ALICE], on_progress=events.append).expect()
        assert tuple(x.entry for x in events) == report.entries
        assert [(x.done, x.total) for x in events] == [(1, 2), (2, 2)]


@pytest.fixture
def jdoe_exists(primitives: Mock) -> Mock:
    primitives.create_user.side_effect = [JDOE_EXISTS, ALICE_CREATED]
    return primitives


class TestAUserThatExists:
    def test_create_users(self, jdoe_exists: Mock) -> None:
        assert create_users(SESSION, [JDOE, ALICE]) == Success(_users_report(JDOE_EXISTS))
        jdoe_exists.read_user.assert_not_called()

    def test_create_or_skip_users_compares_nothing(self, jdoe_exists: Mock) -> None:
        existing = Success(Existing(context=JDOE_CONTEXT, iri="found-iri"))
        assert create_or_skip_users(SESSION, [JDOE, ALICE]) == Success(_users_report(existing))
        jdoe_exists.read_user.assert_not_called()

    def test_create_or_ensure_users_finds_the_same_user(self, jdoe_exists: Mock) -> None:
        existing = Success(Existing(context=JDOE_CONTEXT, iri="jdoe-iri"))
        assert create_or_ensure_users(SESSION, [JDOE, ALICE]) == Success(_users_report(existing))
        jdoe_exists.read_user.assert_called_once_with(SESSION, _account("jdoe"))

    @pytest.mark.parametrize("problem", [MISMATCH, Failure(NotFound(context=JDOE_CONTEXT))])
    def test_create_or_ensure_users_finds_another_person(
        self, jdoe_exists: Mock, problem: Failure[UserMismatch | NotFound]
    ) -> None:
        jdoe_exists.read_user.side_effect = [problem]
        assert create_or_ensure_users(SESSION, [JDOE, ALICE]) == Success(_users_report(problem))


EDITORS = group(name="editors", description=description(en="Editors"))
READERS = group(name="readers", description=description(en="Readers"))
EDITORS_CONTEXT, READERS_CONTEXT = GroupContext(group="editors"), GroupContext(group="readers")


class TestCreateOrSkipGroups:
    def test_independent_groups(self, primitives: Mock) -> None:
        rejected = Failure(Rejected(context=READERS_CONTEXT, reason="no"))
        primitives.create_group.side_effect = [
            rejected,
            Failure(AlreadyExists(context=EDITORS_CONTEXT, iri="editors-iri")),
        ]
        existing = Success(Existing(context=EDITORS_CONTEXT, iri="editors-iri"))
        assert create_or_skip_groups(SESSION, SHORTCODE, [READERS, EDITORS]) == Success(
            _report(
                (READERS_CONTEXT, READERS_CONTEXT, rejected),
                (EDITORS_CONTEXT, EDITORS_CONTEXT, existing),
            )
        )
        assert primitives.mock_calls == [
            call.read_project(SESSION, SHORTCODE),
            call.create_group(SESSION, SHORTCODE, READERS, project=HANDLE),
            call.create_group(SESSION, SHORTCODE, EDITORS, project=HANDLE),
        ]

    def test_invalid_input(self, primitives: Mock) -> None:
        colon = GroupContext(group="a:b")
        problems = (
            ProblemDetails(detail=InvalidFormat(field="name", value="a:b"), context=colon),
            ProblemDetails(detail=DuplicateName(name="editors"), context=EDITORS_CONTEXT),
        )
        result = create_or_skip_groups(SESSION, SHORTCODE, [EDITORS, replace(EDITORS, name="a:b"), EDITORS])
        assert result == Failure(InvalidInput(context=PROJECT, problems=problems))
        assert primitives.mock_calls == []

    def test_the_project_does_not_exist(self, primitives: Mock) -> None:
        primitives.read_project.return_value = NO_PROJECT
        assert create_or_skip_groups(SESSION, SHORTCODE, [EDITORS]) == NO_PROJECT
        primitives.create_group.assert_not_called()

    def test_defects(self, primitives: Mock) -> None:
        primitives.create_group.side_effect = DEFECT
        unknown = Failure(OutcomeUnknown(context=EDITORS_CONTEXT))
        report = _report((EDITORS_CONTEXT, EDITORS_CONTEXT, unknown))
        result = create_or_skip_groups(SESSION, SHORTCODE, [EDITORS])
        assert result == Failure(Stopped(context=PROJECT, report=report, cause=DEFECT))
        primitives.read_project.side_effect = DEFECT
        result = create_or_skip_groups(SESSION, SHORTCODE, [EDITORS])
        assert result == Failure(Stopped(context=PROJECT, report=Report(()), cause=DEFECT))

    @pytest.mark.usefixtures("primitives")
    def test_the_progress(self) -> None:
        events: list[Progress[Any, Any]] = []
        create_or_skip_groups(SESSION, SHORTCODE, [EDITORS, READERS], on_progress=events.append).expect()
        assert [(x.done, x.total) for x in events] == [(1, 2), (2, 2)]


def _member(name: str) -> MembershipContext:
    return MembershipContext(shortcode=SHORTCODE, username=name)


def _admin(name: str) -> ProjectAdminContext:
    return ProjectAdminContext(shortcode=SHORTCODE, username=name)


def _in_group(group_name: str, name: str) -> GroupMembershipContext:
    return GroupMembershipContext(shortcode=SHORTCODE, group=group_name, username=name)


JDOE_MEMBERSHIP = membership(user=_account("jdoe"), role=ProjectRole.ADMIN, groups=["editors", "readers"])
ALICE_MEMBERSHIP = membership(user=_account("alice"), role=ProjectRole.WRITE)
JDOE_STEPS: list[Context] = [
    _member("jdoe"),
    _admin("jdoe"),
    _in_group("editors", "jdoe"),
    _in_group("readers", "jdoe"),
]


def _written(context: Context) -> Success[Written]:
    return Success(Written(context=context))


ALICE_ENTRY = (_member("alice"), _member("alice"), _written(_member("alice")))


def _jdoe_entries(outcomes: list[Result[Any, Any]]) -> list[tuple[Context, Context, Result[Any, Any]]]:
    return [(step, _member("jdoe"), outcome) for step, outcome in zip(JDOE_STEPS, outcomes, strict=True)]


def _blocked() -> list[Result[Any, Any]]:
    return [Failure(NotAttempted(context=x, blocked_by=_member("jdoe"))) for x in JDOE_STEPS[1:]]


class TestAddOrSkipMemberships:
    def test_each_part_has_an_entry(self, primitives: Mock) -> None:
        result = add_or_skip_memberships(SESSION, SHORTCODE, [JDOE_MEMBERSHIP, ALICE_MEMBERSHIP])
        assert result == Success(_report(*_jdoe_entries([_written(x) for x in JDOE_STEPS]), ALICE_ENTRY))
        jdoe, alice = _account("jdoe"), _account("alice")
        handles = {"project": HANDLE, "user": _user_handle("jdoe")}
        in_group = {"groups": GROUPS, "user": _user_handle("jdoe")}
        assert primitives.mock_calls == [
            call.read_project(SESSION, SHORTCODE),
            call.read_groups(SESSION, SHORTCODE, project=HANDLE),
            call.read_user(SESSION, jdoe),
            call.add_project_member(SESSION, SHORTCODE, jdoe, **handles),
            call.add_project_admin(SESSION, SHORTCODE, jdoe, **handles),
            call.add_group_member(SESSION, SHORTCODE, GroupMembership(group="editors", user=jdoe), **in_group),
            call.add_group_member(SESSION, SHORTCODE, GroupMembership(group="readers", user=jdoe), **in_group),
            call.read_user(SESSION, alice),
            call.add_project_member(SESSION, SHORTCODE, alice, project=HANDLE, user=_user_handle("alice")),
        ]

    def test_without_groups_it_does_not_read_them(self, primitives: Mock) -> None:
        add_or_skip_memberships(SESSION, SHORTCODE, [ALICE_MEMBERSHIP]).expect()
        primitives.read_groups.assert_not_called()

    def test_a_member_gets_the_missing_parts(self, primitives: Mock) -> None:
        primitives.add_project_member.side_effect = [Failure(AlreadyExists(context=_member("jdoe")))]
        primitives.add_project_admin.side_effect = [Failure(AlreadyExists(context=_admin("jdoe")))]
        primitives.add_group_member.side_effect = [
            Failure(AlreadyExists(context=_in_group("editors", "jdoe"))),
            _written(_in_group("readers", "jdoe")),
        ]
        existing: list[Result[Any, Any]] = [Success(Existing(context=x)) for x in JDOE_STEPS[:3]]
        expected = _report(*_jdoe_entries([*existing, _written(JDOE_STEPS[3])]))
        assert add_or_skip_memberships(SESSION, SHORTCODE, [JDOE_MEMBERSHIP]) == Success(expected)

    @pytest.mark.parametrize("problem", [MISMATCH, Failure(NotFound(context=JDOE_CONTEXT))])
    def test_a_user_that_is_another_person_or_missing_gets_nothing(
        self, primitives: Mock, problem: Failure[UserMismatch | NotFound]
    ) -> None:
        primitives.read_user.side_effect = [problem, Success(_user_handle("alice"))]
        result = add_or_skip_memberships(SESSION, SHORTCODE, [JDOE_MEMBERSHIP, ALICE_MEMBERSHIP])
        assert result == Success(_report(*_jdoe_entries([problem, *_blocked()]), ALICE_ENTRY))
        assert [x.args[2] for x in primitives.add_project_member.mock_calls] == [_account("alice")]
        primitives.add_project_admin.assert_not_called()
        primitives.add_group_member.assert_not_called()

    def test_a_refused_member_blocks_the_role_and_the_groups(self, primitives: Mock) -> None:
        refused = Failure(MissingRight(context=_member("jdoe")))
        primitives.add_project_member.side_effect = [refused]
        result = add_or_skip_memberships(SESSION, SHORTCODE, [JDOE_MEMBERSHIP])
        assert result == Success(_report(*_jdoe_entries([refused, *_blocked()])))

    def test_a_refused_role_and_a_missing_group_block_nothing(self, primitives: Mock) -> None:
        refused = Failure(MissingRight(context=_admin("jdoe")))
        no_group = Failure(NotFound(context=EDITORS_CONTEXT))
        in_readers = _written(_in_group("readers", "jdoe"))
        primitives.add_project_admin.side_effect = [refused]
        primitives.add_group_member.side_effect = [no_group, in_readers]
        result = add_or_skip_memberships(SESSION, SHORTCODE, [JDOE_MEMBERSHIP])
        outcomes: list[Result[Any, Any]] = [_written(_member("jdoe")), refused, no_group, in_readers]
        assert result == Success(_report(*_jdoe_entries(outcomes)))

    def test_all_problems_of_the_input_at_once(self, primitives: Mock) -> None:
        reader = membership(user=user_account(username="bob", email="bob"), role=ProjectRole.READ)
        problems = (
            ProblemDetails(detail=InvalidFormat(field="email", value="bob"), context=_member("bob")),
            ProblemDetails(detail=DuplicateName(name="jdoe"), context=_member("jdoe")),
            ProblemDetails(detail=NotSupportedYet(feature="the role READ"), context=_member("bob")),
        )
        result = add_or_skip_memberships(SESSION, SHORTCODE, [JDOE_MEMBERSHIP, reader, JDOE_MEMBERSHIP])
        assert result == Failure(InvalidInput(context=PROJECT, problems=problems))
        assert primitives.mock_calls == []

    def test_the_project_does_not_exist(self, primitives: Mock) -> None:
        primitives.read_project.return_value = NO_PROJECT
        assert add_or_skip_memberships(SESSION, SHORTCODE, [JDOE_MEMBERSHIP]) == NO_PROJECT
        assert primitives.mock_calls == [call.read_project(SESSION, SHORTCODE)]

    @pytest.mark.parametrize("read", ["read_project", "read_groups"])
    def test_a_defect_of_a_read_stops_before_the_writes(self, primitives: Mock, read: str) -> None:
        getattr(primitives, read).side_effect = DEFECT
        result = add_or_skip_memberships(SESSION, SHORTCODE, [JDOE_MEMBERSHIP])
        assert result == Failure(Stopped(context=PROJECT, report=Report(()), cause=DEFECT))
        primitives.add_project_member.assert_not_called()

    def test_a_defect_of_a_write_stops_the_run(self, primitives: Mock) -> None:
        primitives.add_project_admin.side_effect = DEFECT
        outcomes: list[Result[Any, Any]] = [
            _written(_member("jdoe")),
            Failure(OutcomeUnknown(context=_admin("jdoe"))),
            *(Failure(NotAttempted(context=x, blocked_by=None)) for x in JDOE_STEPS[2:]),
        ]
        expected = Stopped(context=PROJECT, report=_report(*_jdoe_entries(outcomes)), cause=DEFECT)
        assert add_or_skip_memberships(SESSION, SHORTCODE, [JDOE_MEMBERSHIP]) == Failure(expected)

    @pytest.mark.usefixtures("primitives")
    def test_the_progress(self) -> None:
        events: list[Progress[Any, Any]] = []
        add_or_skip_memberships(SESSION, SHORTCODE, [JDOE_MEMBERSHIP], on_progress=events.append).expect()
        assert [(x.done, x.total) for x in events] == [(1, 4), (2, 4), (3, 4), (4, 4)]


@pytest.mark.parametrize("operation", [create_or_skip_groups, add_or_skip_memberships])
def test_no_items_give_an_empty_report(primitives: Mock, operation: Callable[..., object]) -> None:  # noqa: ARG001
    assert operation(SESSION, SHORTCODE, []) == Success(Report(()))
    assert create_users(SESSION, []) == Success(Report(()))


def test_the_type_of_each_report_holds_only_what_the_operation_gives(primitives: Mock) -> None:  # noqa: ARG001
    """mypy checks `assert_type`."""
    assert_type(create_users(SESSION, []).expect(), Report[Created, AlreadyExists | MissingRight | Rejected])
    assert_type(create_or_skip_users(SESSION, []).expect(), Report[Created | Existing, MissingRight | Rejected])
    assert_type(
        create_or_ensure_users(SESSION, []).expect(),
        Report[Created | Existing, NotFound | UserMismatch | MissingRight | Rejected],
    )
    assert_type(
        create_or_skip_groups(SESSION, SHORTCODE, []).expect(),
        Report[Created | Existing, NotFound | MissingRight | Rejected],
    )
    assert_type(
        add_or_skip_memberships(SESSION, SHORTCODE, []).expect(),
        Report[Written | Existing, NotFound | UserMismatch | MissingRight | Rejected],
    )
