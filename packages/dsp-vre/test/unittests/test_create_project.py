from unittest.mock import Mock

import pytest

from dsp_vre._create import writes
from dsp_vre._create.exceptions import UnableToCreateProjectError
from dsp_vre._create.models.server_project_info import ProjectCreated
from dsp_vre._create.models.server_project_info import ProjectExists
from dsp_vre.clients.exceptions import DspApiRequestError
from dsp_vre.vre_project import create_project
from dsp_vre.vre_project import project
from dsp_vre.vre_results import CreatedItem
from dsp_vre.vre_results import ItemDone
from dsp_vre.vre_results import ProblemDetails
from dsp_vre.vre_results import ProgressEvent
from dsp_vre.vre_results import ProgressStep
from dsp_vre.vre_results import ProjectAlreadyExists
from dsp_vre.vre_results import ProjectContext
from dsp_vre.vre_results import RejectedByServer
from dsp_vre.vre_results import StepFinished
from dsp_vre.vre_results import StepStarted
from dsp_vre.vre_results import SummaryFailure
from dsp_vre.vre_results import SummarySuccess
from dsp_vre.vre_session import Session
from dsp_vre.vre_texts import Description

PROJECT_IRI = "http://rdfh.ch/projects/0854"
SESSION = Session(server="http://localhost:3333", authentication=Mock())
CONTEXT = ProjectContext(shortcode="0854")
PROJECT = project(
    shortcode="0854", shortname="daschland", longname="Daschland", description=Description(en="A"), keywords=["art"]
)


@pytest.fixture
def server_create(monkeypatch: pytest.MonkeyPatch) -> Mock:
    mock = Mock(return_value=ProjectCreated(iri=PROJECT_IRI))
    monkeypatch.setattr(writes, "create_project", mock)
    return mock


def test_create_project_returns_the_created_project(server_create: Mock) -> None:
    assert create_project(SESSION, project=PROJECT) == SummarySuccess(
        created=(CreatedItem(context=CONTEXT, iri=PROJECT_IRI),)
    )
    parsed = server_create.call_args.args[0]
    assert (parsed.enabled_licenses, parsed.data_license, parsed.default_data_authorship) == ([], None, [])


def test_a_project_that_exists_is_a_failure(server_create: Mock) -> None:
    server_create.return_value = ProjectExists(iri=PROJECT_IRI)
    assert create_project(SESSION, project=PROJECT) == SummaryFailure(
        problems=(ProblemDetails(detail=ProjectAlreadyExists(), context=CONTEXT),)
    )


def test_a_rejection_of_the_server_is_a_failure(server_create: Mock) -> None:
    server_create.side_effect = UnableToCreateProjectError("no")
    assert create_project(SESSION, project=PROJECT) == SummaryFailure(
        problems=(ProblemDetails(detail=RejectedByServer(reason="no"), context=CONTEXT),)
    )


def test_a_server_error_is_a_failure(server_create: Mock) -> None:
    server_create.side_effect = DspApiRequestError("down")
    assert isinstance(create_project(SESSION, project=PROJECT), SummaryFailure)


def test_an_invalid_project_writes_nothing(server_create: Mock) -> None:
    invalid = project(
        shortcode="XYZ", shortname="daschland", longname="Daschland", description=Description(en="A"), keywords=["art"]
    )
    assert isinstance(create_project(SESSION, project=invalid), SummaryFailure)
    server_create.assert_not_called()


@pytest.mark.usefixtures("server_create")
def test_create_project_sends_the_progress_of_its_step() -> None:
    events: list[ProgressEvent] = []
    create_project(SESSION, project=PROJECT, on_progress=events.append)
    assert events == [
        StepStarted(step=ProgressStep.PROJECT, total=1),
        ItemDone(step=ProgressStep.PROJECT, done=1, total=1),
        StepFinished(step=ProgressStep.PROJECT),
    ]
