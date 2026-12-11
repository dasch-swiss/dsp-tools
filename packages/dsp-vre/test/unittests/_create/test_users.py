from unittest.mock import Mock

from dsp_vre._create.models.server_project_info import ServerUser
from dsp_vre._create.to_result import StepResult
from dsp_vre._create.users import MembershipTargets
from dsp_vre._create.users import read_server_users
from dsp_vre._create.users import write_memberships
from dsp_vre._create.users import write_users
from dsp_vre.models.contexts import MembershipContext
from dsp_vre.models.contexts import UserContext
from dsp_vre.models.problem_types import RejectedByServer
from dsp_vre.models.problem_types import UnresolvedReference
from dsp_vre.models.problem_types import UserMismatch
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.results import CreatedItem
from dsp_vre.models.results import SkippedItem
from dsp_vre.models.texts import Language
from dsp_vre.permissions.memberships import membership
from dsp_vre.permissions.models.users import ProjectRole
from dsp_vre.permissions.users import user
from dsp_vre.permissions.users import user_account

JDOE_IRI = "http://rdfh.ch/users/jdoe"
PROJECT_IRI = "http://rdfh.ch/projects/0854"
EDITORS_IRI = "http://rdfh.ch/groups/0854/editors"
JDOE_MEMBERSHIP = MembershipContext(shortcode="0854", username="jdoe")
TARGETS = MembershipTargets(
    project_iri=PROJECT_IRI,
    shortcode="0854",
    users={"jdoe": ServerUser(iri=JDOE_IRI, username="jdoe", email="jdoe@example.com")},
    group_iris={"editors": EDITORS_IRI},
    member_usernames=frozenset(),
)
JDOE = user(
    username="jdoe", email="jdoe@example.com", given_name="J", family_name="Doe", password="pw", language=Language.DE
)


def _client(new_iri: str | None = JDOE_IRI) -> Mock:
    return Mock(post_new_user=Mock(return_value=new_iri))


def test_read_server_users() -> None:
    client = Mock(get_all_users=Mock(return_value=[{"id": JDOE_IRI, "username": "jdoe", "email": "j@example.com"}]))
    assert read_server_users(client) == (ServerUser(iri=JDOE_IRI, username="jdoe", email="j@example.com"),)


class TestWriteUsers:
    def test_a_new_user_is_created(self) -> None:
        client = _client()
        done = Mock()
        result = write_users([JDOE], client, on_server=(), on_done=done)
        assert result == StepResult(created=(CreatedItem(context=UserContext(username="jdoe"), iri=JDOE_IRI),))
        client.post_new_user.assert_called_once_with(
            {
                "username": "jdoe",
                "email": "jdoe@example.com",
                "givenName": "J",
                "familyName": "Doe",
                "password": "pw",
                "lang": "de",
                "status": True,
                "systemAdmin": False,
            }
        )
        done.assert_called_once()

    def test_a_user_with_the_username_on_the_server_is_skipped(self) -> None:
        on_server = (ServerUser(iri="http://rdfh.ch/users/other", username="jdoe", email="other@example.com"),)
        client = _client()
        result = write_users([JDOE], client, on_server=on_server, on_done=Mock())
        assert result == StepResult(skipped=(SkippedItem(context=UserContext(username="jdoe")),))
        client.post_new_user.assert_not_called()

    def test_a_user_with_the_email_on_the_server_is_skipped(self) -> None:
        on_server = (ServerUser(iri="http://rdfh.ch/users/other", username="other", email="jdoe@example.com"),)
        client = _client()
        result = write_users([JDOE], client, on_server=on_server, on_done=Mock())
        assert result == StepResult(skipped=(SkippedItem(context=UserContext(username="jdoe")),))
        client.post_new_user.assert_not_called()

    def test_a_refused_user_fails(self) -> None:
        result = write_users([JDOE], _client(new_iri=None), on_server=(), on_done=Mock())
        assert result == StepResult(
            failed=(
                ProblemDetails(
                    detail=RejectedByServer(reason="The user could not be created."),
                    context=UserContext(username="jdoe"),
                ),
            )
        )


def _membership_client(*, member: bool = True, admin: bool = True, groups: bool = True) -> Mock:
    return Mock(
        add_user_as_project_member=Mock(return_value=member),
        add_user_as_project_admin=Mock(return_value=admin),
        add_user_to_custom_groups=Mock(return_value=groups),
    )


class TestWriteMemberships:
    def test_a_membership_takes_the_user_iri_from_the_server(self) -> None:
        client = _membership_client()
        done = Mock()
        result = write_memberships(
            [membership(user=user_account(username="jdoe", email="jdoe@example.com"), role=ProjectRole.WRITE)],
            client,
            TARGETS,
            on_done=done,
        )
        assert result == StepResult(created=(CreatedItem(context=JDOE_MEMBERSHIP, iri=JDOE_IRI),))
        client.add_user_as_project_member.assert_called_once_with(JDOE_IRI, PROJECT_IRI)
        client.add_user_as_project_admin.assert_not_called()
        client.add_user_to_custom_groups.assert_not_called()
        done.assert_called_once()

    def test_an_admin_with_groups(self) -> None:
        client = _membership_client()
        items = [
            membership(
                user=user_account(username="jdoe", email="jdoe@example.com"), role=ProjectRole.ADMIN, groups=["editors"]
            )
        ]
        result = write_memberships(items, client, TARGETS, on_done=Mock())
        assert result == StepResult(created=(CreatedItem(context=JDOE_MEMBERSHIP, iri=JDOE_IRI),))
        client.add_user_as_project_admin.assert_called_once_with(JDOE_IRI, PROJECT_IRI)
        client.add_user_to_custom_groups.assert_called_once_with(JDOE_IRI, [EDITORS_IRI])

    def test_a_member_of_the_project_is_skipped(self) -> None:
        client = _membership_client()
        targets = MembershipTargets(
            project_iri=PROJECT_IRI,
            shortcode="0854",
            users=TARGETS.users,
            group_iris={},
            member_usernames=frozenset({"jdoe"}),
        )
        result = write_memberships(
            [membership(user=user_account(username="jdoe", email="jdoe@example.com"), role=ProjectRole.WRITE)],
            client,
            targets,
            Mock(),
        )
        assert result == StepResult(skipped=(SkippedItem(context=JDOE_MEMBERSHIP),))
        client.add_user_as_project_member.assert_not_called()

    def test_a_user_that_is_not_on_the_server_does_not_resolve(self) -> None:
        client = _membership_client()
        result = write_memberships(
            [membership(user=user_account(username="jroe", email="jroe@example.com"), role=ProjectRole.WRITE)],
            client,
            TARGETS,
            Mock(),
        )
        context = MembershipContext(shortcode="0854", username="jroe")
        assert result == StepResult(
            failed=(ProblemDetails(detail=UnresolvedReference(target="jroe"), context=context),)
        )
        client.add_user_as_project_member.assert_not_called()

    def test_a_server_user_with_another_email_is_a_mismatch(self) -> None:
        client = _membership_client()
        items = [membership(user=user_account(username="jdoe", email="other@example.com"), role=ProjectRole.WRITE)]
        result = write_memberships(items, client, TARGETS, Mock())
        mismatch = UserMismatch(username="jdoe", email="other@example.com")
        assert result == StepResult(failed=(ProblemDetails(detail=mismatch, context=JDOE_MEMBERSHIP),))
        client.add_user_as_project_member.assert_not_called()

    def test_a_server_user_with_another_username_is_a_mismatch(self) -> None:
        client = _membership_client()
        items = [membership(user=user_account(username="jroe", email="jdoe@example.com"), role=ProjectRole.WRITE)]
        result = write_memberships(items, client, TARGETS, Mock())
        context = MembershipContext(shortcode="0854", username="jroe")
        mismatch = UserMismatch(username="jroe", email="jdoe@example.com")
        assert result == StepResult(failed=(ProblemDetails(detail=mismatch, context=context),))
        client.add_user_as_project_member.assert_not_called()

    def test_a_group_that_is_not_on_the_server_does_not_resolve(self) -> None:
        client = _membership_client()
        items = [
            membership(
                user=user_account(username="jdoe", email="jdoe@example.com"),
                role=ProjectRole.WRITE,
                groups=["reviewers"],
            )
        ]
        result = write_memberships(items, client, TARGETS, Mock())
        assert result == StepResult(
            failed=(ProblemDetails(detail=UnresolvedReference(target="reviewers"), context=JDOE_MEMBERSHIP),)
        )
        client.add_user_as_project_member.assert_not_called()

    def test_each_refusal_is_one_problem(self) -> None:
        client = _membership_client(member=False, admin=False, groups=False)
        items = [
            membership(
                user=user_account(username="jdoe", email="jdoe@example.com"), role=ProjectRole.ADMIN, groups=["editors"]
            )
        ]
        result = write_memberships(items, client, TARGETS, Mock())
        reasons = [
            "The project membership could not be added.",
            "The project admin membership could not be added.",
            "The custom groups could not be added.",
        ]
        assert result == StepResult(
            failed=tuple(ProblemDetails(detail=RejectedByServer(reason=x), context=JDOE_MEMBERSHIP) for x in reasons)
        )
