from unittest.mock import Mock

import pytest

from dsp_vre.clients.exceptions import DspApiRequestError
from dsp_vre.models.contexts import GroupContext
from dsp_vre.models.contexts import MembershipContext
from dsp_vre.models.contexts import ProjectContext
from dsp_vre.models.contexts import ServerContext
from dsp_vre.models.contexts import UserContext
from dsp_vre.models.problem_types import DuplicateName
from dsp_vre.models.problem_types import EmptyValue
from dsp_vre.models.problem_types import InvalidFormat
from dsp_vre.models.problem_types import MissingLanguage
from dsp_vre.models.problem_types import ServerUnreachable
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.results import CreatedItem
from dsp_vre.models.results import Failure
from dsp_vre.models.results import ItemDone
from dsp_vre.models.results import PartialSuccess
from dsp_vre.models.results import ProgressEvent
from dsp_vre.models.results import ProgressStep
from dsp_vre.models.results import SkippedItem
from dsp_vre.models.results import StepFinished
from dsp_vre.models.results import StepStarted
from dsp_vre.models.results import Success
from dsp_vre.models.session import Session
from dsp_vre.models.texts import Description
from dsp_vre.models.texts import Language
from dsp_vre.permissions import groups
from dsp_vre.permissions import memberships
from dsp_vre.permissions import operations
from dsp_vre.permissions import users
from dsp_vre.permissions.models.users import Group
from dsp_vre.permissions.models.users import ProjectMembership
from dsp_vre.permissions.models.users import ProjectRole
from dsp_vre.permissions.models.users import User
from dsp_vre.permissions.models.users import UserAccount

PARENT = ProjectContext(shortcode="0854")
JDOE_ACCOUNT = UserAccount(username="jdoe", email="jdoe@example.com")
MEMBERSHIP = MembershipContext(shortcode="0854", username="jdoe")
SESSION = Session(server="http://localhost:3333", authentication=Mock())
JDOE_IRI = "http://rdfh.ch/users/jdoe"


def _user() -> User:
    return User(username="jdoe", email="jdoe@example.org", given_name="Jane", family_name="Doe", password="secret")


def test_user_factory() -> None:
    result = users.user(
        username="jdoe",
        email="jdoe@example.org",
        given_name="Jane",
        family_name="Doe",
        password="secret",
        language=Language.DE,
    )
    assert result == User(
        username="jdoe",
        email="jdoe@example.org",
        given_name="Jane",
        family_name="Doe",
        password="secret",
        language=Language.DE,
    )


def test_user_wrong_types_raise() -> None:
    with pytest.raises(TypeError, match=r"(?s)email expects.*language expects"):
        User(username="jdoe", email=1, given_name="Jane", family_name="Doe", password="secret", language="DE")  # type: ignore[arg-type]


def test_user_as_context() -> None:
    assert _user().as_context() == UserContext(username="jdoe")


def test_valid_user_has_no_problems() -> None:
    assert _user().validate() == ()


def test_invalid_user() -> None:
    user = User(username="j", email="jdoe", given_name=" ", family_name="", password="")
    context = UserContext(username="j")
    expected = (
        ProblemDetails(detail=InvalidFormat(field="username", value="j"), context=context),
        ProblemDetails(detail=InvalidFormat(field="email", value="jdoe"), context=context),
        ProblemDetails(detail=EmptyValue(field="given_name"), context=context),
        ProblemDetails(detail=EmptyValue(field="family_name"), context=context),
        ProblemDetails(detail=EmptyValue(field="password"), context=context),
    )
    assert user.validate() == expected


def test_group_factory() -> None:
    expected = Group(name="editors", description=Description(en="Editors"))
    assert groups.group(name="editors", description=Description(en="Editors")) == expected


def test_group_wrong_types_raise() -> None:
    with pytest.raises(TypeError, match=r"(?s)name expects.*description expects"):
        Group(name=1, description="Editors")  # type: ignore[arg-type]


def test_group_as_context() -> None:
    assert Group(name="editors", description=Description(en="Editors")).as_context() == GroupContext(group="editors")


def test_valid_group_has_no_problems() -> None:
    assert Group(name="Senior editors", description=Description(en="Editors")).validate() == ()


def test_invalid_group() -> None:
    context = GroupContext(group="a:b")
    expected = (
        ProblemDetails(detail=InvalidFormat(field="name", value="a:b"), context=context),
        ProblemDetails(detail=MissingLanguage(field="description"), context=context),
    )
    assert Group(name="a:b", description=Description()).validate() == expected


def test_membership_factory_converts_sequences() -> None:
    result = memberships.membership(
        user=users.user_account(username="jdoe", email="jdoe@example.com"),
        role=ProjectRole.ADMIN,
        groups=["editors"],
    )
    assert result == ProjectMembership(user=JDOE_ACCOUNT, role=ProjectRole.ADMIN, groups=("editors",))


def test_membership_factory_string_for_groups_raises() -> None:
    with pytest.raises(TypeError, match="groups expects"):
        memberships.membership(
            user=users.user_account(username="jdoe", email="jdoe@example.com"),
            role=ProjectRole.ADMIN,
            groups="editors",
        )


def test_membership_wrong_types_raise() -> None:
    with pytest.raises(TypeError, match=r"(?s)user expects.*role expects.*groups expects"):
        ProjectMembership(user="jdoe", role="ADMIN", groups=(1,))  # type: ignore[arg-type]


def test_user_account_factory() -> None:
    assert users.user_account(username="jdoe", email="jdoe@example.com") == JDOE_ACCOUNT


def test_user_account_wrong_types_raise() -> None:
    with pytest.raises(TypeError, match=r"(?s)username expects.*email expects"):
        UserAccount(username=1, email=1)  # type: ignore[arg-type]


def test_valid_membership_has_no_problems() -> None:
    membership = ProjectMembership(user=JDOE_ACCOUNT, role=ProjectRole.READ, groups=("editors",))
    assert membership.validate(PARENT) == ()


def test_invalid_membership() -> None:
    membership = ProjectMembership(user=JDOE_ACCOUNT, role=ProjectRole.WRITE, groups=("", "editors", "editors"))
    expected = (
        ProblemDetails(detail=EmptyValue(field="groups"), context=MEMBERSHIP),
        ProblemDetails(detail=DuplicateName(name="editors"), context=MEMBERSHIP),
    )
    assert membership.validate(PARENT) == expected


def test_membership_with_an_invalid_email() -> None:
    membership = ProjectMembership(user=UserAccount(username="jdoe", email="jdoe"), role=ProjectRole.WRITE)
    assert membership.validate(PARENT) == (
        ProblemDetails(detail=InvalidFormat(field="email", value="jdoe"), context=MEMBERSHIP),
    )


def test_membership_without_parent_has_no_context() -> None:
    membership = ProjectMembership(user=JDOE_ACCOUNT, role=ProjectRole.WRITE, groups=(" ",))
    assert membership.validate() == (ProblemDetails(detail=EmptyValue(field="groups")),)


def test_group_descriptions_are_required() -> None:
    with pytest.raises(TypeError, match="description"):
        Group(name="editors")  # type: ignore[call-arg]


def test_group_descriptions_without_text_are_a_problem() -> None:
    assert Group(name="editors", description=Description()).validate() == (
        ProblemDetails(detail=MissingLanguage(field="description"), context=GroupContext(group="editors")),
    )


class TestAddUser:
    @pytest.fixture
    def client(self, monkeypatch: pytest.MonkeyPatch) -> Mock:
        client = Mock(get_all_users=Mock(return_value=[]), post_new_user=Mock(return_value=JDOE_IRI))
        monkeypatch.setattr(operations, "UserClientLive", Mock(return_value=client))
        return client

    def test_creates_one_user(self, client: Mock) -> None:
        result = operations.add_user(SESSION, users=_user())
        assert result == Success(created=(CreatedItem(context=UserContext(username="jdoe"), iri=JDOE_IRI),))
        client.post_new_user.assert_called_once()

    def test_skips_a_user_that_exists(self, client: Mock) -> None:
        client.get_all_users.return_value = [{"id": JDOE_IRI, "username": "other", "email": "jdoe@example.org"}]
        result = operations.add_user(SESSION, users=[_user()])
        assert result == Success(skipped=(SkippedItem(context=UserContext(username="jdoe")),))
        client.post_new_user.assert_not_called()

    def test_invalid_input_writes_nothing(self, client: Mock) -> None:
        invalid = User(username="j", email="jdoe@example.org", given_name="J", family_name="Doe", password="pw")
        result = operations.add_user(SESSION, users=[invalid])
        assert isinstance(result, Failure)
        client.get_all_users.assert_not_called()
        client.post_new_user.assert_not_called()

    def test_an_error_before_the_write_is_a_failure(self, client: Mock) -> None:
        client.get_all_users.side_effect = DspApiRequestError("lost")
        result = operations.add_user(SESSION, users=_user())
        unreachable = ProblemDetails(detail=ServerUnreachable(), context=ServerContext(server=SESSION.server))
        assert result == Failure(problems=(unreachable,))

    def test_an_error_during_the_write_is_a_partial_success(self, client: Mock) -> None:
        client.post_new_user.side_effect = DspApiRequestError("lost")
        result = operations.add_user(SESSION, users=_user())
        unreachable = ProblemDetails(detail=ServerUnreachable(), context=ServerContext(server=SESSION.server))
        assert result == PartialSuccess(failed=(unreachable,))

    @pytest.mark.usefixtures("client")
    def test_sends_the_progress_of_its_step(self) -> None:
        events: list[ProgressEvent] = []
        operations.add_user(SESSION, users=_user(), on_progress=events.append)
        assert events == [
            StepStarted(step=ProgressStep.USERS, total=1),
            ItemDone(step=ProgressStep.USERS, done=1, total=1),
            StepFinished(step=ProgressStep.USERS),
        ]
