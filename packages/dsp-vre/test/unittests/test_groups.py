from collections.abc import Callable
from unittest.mock import Mock

import pytest

from dsp_vre._create import operation
from dsp_vre._create import writes
from dsp_vre._create.models.parsed_project import ParsedGroup
from dsp_vre._create.models.server_project_info import GroupNameToIriLookup
from dsp_vre._create.models.server_project_info import ProjectOnServer
from dsp_vre.clients.exceptions import DspApiRequestError
from dsp_vre.models.complete_input import ExistingItems
from dsp_vre.models.contexts import GroupContext
from dsp_vre.models.contexts import ProjectContext
from dsp_vre.models.problem_types import NotFound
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
from dsp_vre.permissions.groups import add_group
from dsp_vre.permissions.groups import group

PROJECT_IRI = "http://rdfh.ch/projects/0854"
SESSION = Session(server="http://0.0.0.0:3333", authentication=Mock())
EDITORS = group(name="editors", description=Description(en="Editors"))
READERS = group(name="readers", description=Description(en="Readers"))


def _create_groups(
    groups: list[ParsedGroup], _client: object, _project: str, lookup: GroupNameToIriLookup, on_done: Callable[[], None]
) -> tuple[GroupNameToIriLookup, None]:
    for item in groups:
        lookup.add_iri(item.name, f"http://rdfh.ch/groups/{item.name}")
        on_done()
    return lookup, None


@pytest.fixture
def read_project(monkeypatch: pytest.MonkeyPatch) -> Mock:
    mock = Mock(return_value=ProjectOnServer(project_iri=PROJECT_IRI, existing=ExistingItems()))
    monkeypatch.setattr(operation, "read_project_on_server", mock)
    monkeypatch.setattr(writes, "GroupClientLive", Mock())
    monkeypatch.setattr(writes, "get_existing_group_to_iri_lookup", Mock(return_value=GroupNameToIriLookup({}, "")))
    monkeypatch.setattr(writes, "create_groups", Mock(side_effect=_create_groups))
    return mock


@pytest.mark.usefixtures("read_project")
def test_add_group_creates_one_group() -> None:
    assert add_group(SESSION, shortcode="0854", groups=EDITORS) == Success(
        created=(CreatedItem(context=GroupContext(group="editors"), iri="http://rdfh.ch/groups/editors"),)
    )


def test_add_group_skips_a_group_that_exists(read_project: Mock) -> None:
    existing = ExistingItems(groups=frozenset({"editors"}))
    read_project.return_value = ProjectOnServer(project_iri=PROJECT_IRI, existing=existing)
    result = add_group(SESSION, shortcode="0854", groups=[EDITORS, READERS])
    assert result == Success(
        created=(CreatedItem(context=GroupContext(group="readers"), iri="http://rdfh.ch/groups/readers"),),
        skipped=(SkippedItem(context=GroupContext(group="editors")),),
    )


def test_add_group_to_a_project_that_does_not_exist_is_a_failure(read_project: Mock) -> None:
    read_project.return_value = ProjectOnServer(project_iri=None, existing=ExistingItems())
    assert add_group(SESSION, shortcode="0854", groups=EDITORS) == Failure(
        problems=(ProblemDetails(detail=NotFound(), context=ProjectContext(shortcode="0854")),)
    )


@pytest.mark.usefixtures("read_project")
def test_add_group_with_invalid_input_writes_nothing() -> None:
    result = add_group(SESSION, shortcode="0854", groups=[EDITORS, EDITORS])
    assert isinstance(result, Failure)
    writes.create_groups.assert_not_called()  # type: ignore[attr-defined]


def test_a_server_error_before_the_writes_is_a_failure(read_project: Mock) -> None:
    read_project.side_effect = DspApiRequestError("down")
    assert isinstance(add_group(SESSION, shortcode="0854", groups=EDITORS), Failure)


@pytest.mark.usefixtures("read_project")
def test_a_server_error_during_the_writes_is_a_partial_success(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(writes, "create_groups", Mock(side_effect=DspApiRequestError("down")))
    assert isinstance(add_group(SESSION, shortcode="0854", groups=EDITORS), PartialSuccess)


@pytest.mark.usefixtures("read_project")
def test_add_group_sends_the_progress_of_its_step() -> None:
    events: list[ProgressEvent] = []
    add_group(SESSION, shortcode="0854", groups=EDITORS, on_progress=events.append)
    assert events == [
        StepStarted(step=ProgressStep.GROUPS, total=1),
        ItemDone(step=ProgressStep.GROUPS, done=1, total=1),
        StepFinished(step=ProgressStep.GROUPS),
    ]
