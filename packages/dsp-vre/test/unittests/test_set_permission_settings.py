from unittest.mock import Mock

import pytest

from dsp_vre._create import existing
from dsp_vre._create.models.parsed_project import DefaultPermissions
from dsp_vre.clients.exceptions import DspApiRequestError
from dsp_vre.clients.exceptions import ProjectNotFoundError
from dsp_vre.models.contexts import PermissionSettingsContext
from dsp_vre.models.contexts import ProjectContext
from dsp_vre.models.problem_types import NotFound
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.results import CreatedItem
from dsp_vre.models.results import Failure
from dsp_vre.models.results import PartialSuccess
from dsp_vre.models.results import ProgressEvent
from dsp_vre.models.results import ProgressStep
from dsp_vre.models.results import StepFinished
from dsp_vre.models.results import StepStarted
from dsp_vre.models.results import Success
from dsp_vre.models.session import Session
from dsp_vre.permissions import operations
from dsp_vre.permissions import project_permissions
from dsp_vre.permissions import restricted_view
from dsp_vre.permissions.models.visibility import Visibility

PROJECT_IRI = "http://rdfh.ch/projects/0854"
SESSION = Session(server="http://localhost:3333", authentication=Mock())
CREATED = CreatedItem(context=PermissionSettingsContext(shortcode="0854"), iri=PROJECT_IRI)


@pytest.fixture
def project_client(monkeypatch: pytest.MonkeyPatch) -> Mock:
    mock = Mock(get_project_iri=Mock(return_value=PROJECT_IRI))
    monkeypatch.setattr(operations, "ProjectClientLive", Mock(return_value=mock))
    monkeypatch.setattr(existing, "ProjectClientLive", Mock(return_value=mock))
    monkeypatch.setattr(operations, "PermissionsClientLive", Mock())
    return mock


@pytest.fixture
def replace(monkeypatch: pytest.MonkeyPatch) -> Mock:
    mock = Mock(return_value=True)
    monkeypatch.setattr(operations, "replace_group_doaps", mock)
    return mock


@pytest.fixture
def read(monkeypatch: pytest.MonkeyPatch) -> Mock:
    mock = Mock(return_value=["member"])
    monkeypatch.setattr(operations, "read_group_doaps", mock)
    return mock


@pytest.mark.usefixtures("project_client", "read")
def test_a_private_project_gets_the_private_doap(replace: Mock) -> None:
    settings = project_permissions.settings(visibility=Visibility.PRIVATE)
    assert operations.set_permission_settings(SESSION, shortcode="0854", settings=settings) == Success(
        created=(CREATED,)
    )
    assert replace.call_args.args[1:] == (["member"], DefaultPermissions.PRIVATE)


@pytest.mark.usefixtures("replace", "read")
def test_without_restricted_view_the_server_keeps_its_own(project_client: Mock) -> None:
    operations.set_permission_settings(SESSION, shortcode="0854", settings=project_permissions.settings())
    project_client.set_restricted_view.assert_not_called()


@pytest.mark.usefixtures("replace", "read")
def test_the_restricted_view_is_set(project_client: Mock) -> None:
    settings = project_permissions.settings(restricted_view=restricted_view.watermark())
    operations.set_permission_settings(SESSION, shortcode="0854", settings=settings)
    project_client.set_restricted_view.assert_called_once_with("0854", {"watermark": True})


@pytest.mark.usefixtures("replace", "read")
def test_a_project_that_does_not_exist_is_a_failure(project_client: Mock) -> None:
    project_client.get_project_iri.side_effect = ProjectNotFoundError("no")
    result = operations.set_permission_settings(SESSION, shortcode="0854", settings=project_permissions.settings())
    assert result == Failure(problems=(ProblemDetails(detail=NotFound(), context=ProjectContext(shortcode="0854")),))


@pytest.mark.usefixtures("project_client", "read")
def test_invalid_settings_write_nothing(replace: Mock) -> None:
    settings = project_permissions.settings(restricted_view=restricted_view.percent(percent=100))
    result = operations.set_permission_settings(SESSION, shortcode="0854", settings=settings)
    assert isinstance(result, Failure)
    replace.assert_not_called()


@pytest.mark.usefixtures("project_client", "read")
def test_a_refused_doap_is_a_partial_success(replace: Mock) -> None:
    replace.return_value = False
    result = operations.set_permission_settings(SESSION, shortcode="0854", settings=project_permissions.settings())
    assert isinstance(result, PartialSuccess)
    assert result.created == ()


@pytest.mark.usefixtures("project_client")
def test_a_refused_read_of_the_doaps_writes_nothing_and_is_a_failure(read: Mock, replace: Mock) -> None:
    read.return_value = None
    result = operations.set_permission_settings(SESSION, shortcode="0854", settings=project_permissions.settings())
    assert isinstance(result, Failure)
    replace.assert_not_called()


@pytest.mark.usefixtures("replace", "read")
def test_a_server_error_of_the_restricted_view_is_a_partial_success(project_client: Mock) -> None:
    project_client.set_restricted_view.side_effect = DspApiRequestError("down")
    settings = project_permissions.settings(restricted_view=restricted_view.watermark())
    result = operations.set_permission_settings(SESSION, shortcode="0854", settings=settings)
    assert isinstance(result, PartialSuccess)
    assert result.created == ()


@pytest.mark.usefixtures("project_client", "replace", "read")
def test_set_permission_settings_sends_the_progress_of_its_step() -> None:
    events: list[ProgressEvent] = []
    operations.set_permission_settings(
        SESSION, shortcode="0854", settings=project_permissions.settings(), on_progress=events.append
    )
    assert events[0] == StepStarted(step=ProgressStep.PERMISSIONS, total=1)
    assert events[-1] == StepFinished(step=ProgressStep.PERMISSIONS)
