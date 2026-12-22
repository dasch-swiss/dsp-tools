from unittest.mock import Mock

import pytest

from dsp_vre import vre_permissions
from dsp_vre._create import existing
from dsp_vre._permissions import operations
from dsp_vre.clients.exceptions import DspApiRequestError
from dsp_vre.clients.exceptions import ProjectNotFoundError
from dsp_vre.vre_permissions import ProjectRole
from dsp_vre.vre_permissions import user_account
from dsp_vre.vre_results import CreatedItem
from dsp_vre.vre_results import DuplicateName
from dsp_vre.vre_results import MembershipContext
from dsp_vre.vre_results import NotSupportedYet
from dsp_vre.vre_results import PartialSuccess
from dsp_vre.vre_results import ProblemDetails
from dsp_vre.vre_results import ProgressEvent
from dsp_vre.vre_results import ProgressStep
from dsp_vre.vre_results import ProjectContext
from dsp_vre.vre_results import ProjectNotFound
from dsp_vre.vre_results import StepStarted
from dsp_vre.vre_results import SummaryFailure
from dsp_vre.vre_results import SummarySuccess
from dsp_vre.vre_results import UnresolvedReference
from dsp_vre.vre_session import Session

PROJECT_IRI = "http://rdfh.ch/projects/0854"
JDOE_IRI = "http://rdfh.ch/users/jdoe"
SESSION = Session(server="http://localhost:3333", authentication=Mock())
JDOE = vre_permissions.membership(user=user_account(username="jdoe", email="jdoe@example.com"), role=ProjectRole.WRITE)
JROE = vre_permissions.membership(user=user_account(username="jroe", email="jroe@example.com"), role=ProjectRole.WRITE)


@pytest.fixture
def user_client(monkeypatch: pytest.MonkeyPatch) -> Mock:
    jdoe = {"id": JDOE_IRI, "username": "jdoe", "email": "jdoe@example.com"}
    mock = Mock(get_all_users=Mock(return_value=[jdoe]), add_user_as_project_member=Mock(return_value=True))
    monkeypatch.setattr(operations, "UserClientLive", Mock(return_value=mock))
    monkeypatch.setattr(operations, "GroupClientLive", Mock(return_value=Mock(get_all_groups=Mock(return_value=[]))))
    project_client = Mock(get_project_iri=Mock(return_value=PROJECT_IRI))
    monkeypatch.setattr(existing, "ProjectClientLive", Mock(return_value=project_client))
    return mock


@pytest.mark.usefixtures("user_client")
def test_add_membership_makes_the_user_a_member() -> None:
    assert operations.add_membership(SESSION, shortcode="0854", memberships=JDOE) == SummarySuccess(
        created=(CreatedItem(context=MembershipContext(shortcode="0854", username="jdoe"), iri=JDOE_IRI),)
    )


@pytest.mark.usefixtures("user_client")
def test_a_user_that_is_not_on_the_server_does_not_stop_the_others() -> None:
    result = operations.add_membership(SESSION, shortcode="0854", memberships=[JROE, JDOE])
    jroe_context = MembershipContext(shortcode="0854", username="jroe")
    assert result == PartialSuccess(
        created=(CreatedItem(context=MembershipContext(shortcode="0854", username="jdoe"), iri=JDOE_IRI),),
        failed=(ProblemDetails(detail=UnresolvedReference(target="jroe"), context=jroe_context),),
    )


def test_an_unsupported_role_writes_nothing(user_client: Mock) -> None:
    item = vre_permissions.membership(
        user=user_account(username="jdoe", email="jdoe@example.com"), role=ProjectRole.READ
    )
    result = operations.add_membership(SESSION, shortcode="0854", memberships=item)
    assert result == SummaryFailure(
        problems=(
            ProblemDetails(
                detail=NotSupportedYet(feature="the role READ"),
                context=MembershipContext(shortcode="0854", username="jdoe"),
            ),
        )
    )
    user_client.get_all_users.assert_not_called()


@pytest.mark.usefixtures("user_client")
def test_a_project_that_does_not_exist_is_a_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    project_client = Mock(get_project_iri=Mock(side_effect=ProjectNotFoundError("no")))
    monkeypatch.setattr(existing, "ProjectClientLive", Mock(return_value=project_client))
    result = operations.add_membership(SESSION, shortcode="0854", memberships=JDOE)
    assert result == SummaryFailure(
        problems=(ProblemDetails(detail=ProjectNotFound(), context=ProjectContext(shortcode="0854")),)
    )


def test_a_server_error_before_the_writes_is_a_failure(user_client: Mock) -> None:
    user_client.get_all_users.side_effect = DspApiRequestError("down")
    assert isinstance(operations.add_membership(SESSION, shortcode="0854", memberships=JDOE), SummaryFailure)


def test_a_server_error_during_the_writes_is_a_partial_success(user_client: Mock) -> None:
    user_client.add_user_as_project_member.side_effect = DspApiRequestError("down")
    assert isinstance(operations.add_membership(SESSION, shortcode="0854", memberships=JDOE), PartialSuccess)


@pytest.mark.usefixtures("user_client")
def test_add_membership_sends_the_progress_of_its_step() -> None:
    events: list[ProgressEvent] = []
    operations.add_membership(SESSION, shortcode="0854", memberships=[JDOE, JROE], on_progress=events.append)
    assert events[0] == StepStarted(step=ProgressStep.MEMBERSHIPS, total=2)


@pytest.mark.usefixtures("user_client")
def test_two_memberships_of_one_user_are_a_failure() -> None:
    result = operations.add_membership(SESSION, shortcode="0854", memberships=[JDOE, JDOE])
    context = MembershipContext(shortcode="0854", username="jdoe")
    assert result == SummaryFailure(problems=(ProblemDetails(detail=DuplicateName(name="jdoe"), context=context),))
