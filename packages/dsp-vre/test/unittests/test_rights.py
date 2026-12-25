from unittest.mock import Mock

import pytest

from dsp_vre._permissions import operations
from dsp_vre.clients.exceptions import DspApiRequestError
from dsp_vre.clients.exceptions import ProjectNotFoundError
from dsp_vre.vre_permissions import Operation
from dsp_vre.vre_results import Failure
from dsp_vre.vre_session import Session

PROJECT_IRI = "http://rdfh.ch/projects/0854"
ADMIN = "http://www.knora.org/ontology/knora-admin#"
SESSION = Session(server="http://localhost:3333", authentication=Mock(email="jdoe@example.com"))
PROJECT_OPERATIONS = frozenset(Operation) - {Operation.CREATE_PROJECT, Operation.ADD_USER, Operation.ADD_MEMBERSHIP}


@pytest.fixture
def user_client(monkeypatch: pytest.MonkeyPatch) -> Mock:
    mock = Mock(get_user_by_email=Mock(return_value={"permissions": {"groupsPerProject": {}}}))
    monkeypatch.setattr(operations, "UserClientLive", Mock(return_value=mock))
    return mock


@pytest.fixture
def project_client(monkeypatch: pytest.MonkeyPatch) -> Mock:
    mock = Mock(get_project_iri=Mock(return_value=PROJECT_IRI))
    monkeypatch.setattr(operations, "ProjectClientLive", Mock(return_value=mock))
    return mock


def _groups(groups_per_project: dict[str, list[str]]) -> dict[str, object]:
    return {"permissions": {"groupsPerProject": groups_per_project}}


@pytest.mark.usefixtures("project_client")
def test_a_system_admin_can_do_everything(user_client: Mock) -> None:
    user_client.get_user_by_email.return_value = _groups({f"{ADMIN}SystemProject": [f"{ADMIN}SystemAdmin"]})
    assert operations.allowed_operations(SESSION, shortcode="0854") == frozenset(Operation)
    user_client.get_user_by_email.assert_called_once_with("jdoe@example.com")


@pytest.mark.usefixtures("project_client")
def test_the_field_system_admin_makes_a_system_admin_without_the_system_project(user_client: Mock) -> None:
    user_client.get_user_by_email.return_value = {"systemAdmin": True} | _groups({})
    assert operations.allowed_operations(SESSION, shortcode="0854") == frozenset(Operation)


@pytest.mark.usefixtures("project_client")
def test_the_field_system_admin_wins_over_the_system_project(user_client: Mock) -> None:
    groups = _groups({f"{ADMIN}SystemProject": [f"{ADMIN}SystemAdmin"]})
    user_client.get_user_by_email.return_value = {"systemAdmin": False} | groups
    assert operations.allowed_operations(SESSION, shortcode="0854") == frozenset()


@pytest.mark.usefixtures("project_client")
def test_a_project_admin_cannot_create_a_project_or_add_users(user_client: Mock) -> None:
    user_client.get_user_by_email.return_value = _groups(
        {PROJECT_IRI: [f"{ADMIN}ProjectMember", f"{ADMIN}ProjectAdmin"]}
    )
    assert operations.allowed_operations(SESSION, shortcode="0854") == PROJECT_OPERATIONS


@pytest.mark.usefixtures("project_client")
def test_the_admin_of_another_project_can_do_nothing(user_client: Mock) -> None:
    user_client.get_user_by_email.return_value = _groups({"other": [f"{ADMIN}ProjectAdmin"]})
    assert operations.allowed_operations(SESSION, shortcode="0854") == frozenset()


@pytest.mark.usefixtures("user_client")
def test_without_the_project_a_user_can_do_nothing(project_client: Mock) -> None:
    project_client.get_project_iri.side_effect = ProjectNotFoundError("no")
    assert operations.allowed_operations(SESSION, shortcode="0854") == frozenset()


def test_without_the_project_a_system_admin_can_create_it_and_add_users(
    user_client: Mock, project_client: Mock
) -> None:
    user_client.get_user_by_email.return_value = _groups({f"{ADMIN}SystemProject": [f"{ADMIN}SystemAdmin"]})
    project_client.get_project_iri.side_effect = ProjectNotFoundError("no")
    expected = frozenset({Operation.CREATE_PROJECT, Operation.ADD_USER})
    assert operations.allowed_operations(SESSION, shortcode="0854") == expected


@pytest.mark.usefixtures("project_client")
def test_a_server_error_is_a_failure(user_client: Mock) -> None:
    user_client.get_user_by_email.side_effect = DspApiRequestError("down")
    assert isinstance(operations.allowed_operations(SESSION, shortcode="0854"), Failure)


def test_set_up_project_is_no_operation() -> None:
    assert "SET_UP_PROJECT" not in Operation.__members__
