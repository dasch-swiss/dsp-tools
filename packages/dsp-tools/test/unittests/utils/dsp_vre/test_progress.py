from collections.abc import Iterator
from unittest.mock import Mock
from unittest.mock import call
from unittest.mock import patch

import pytest

from dsp_tools.utils.dsp_vre.progress import _STEP_TEXTS
from dsp_tools.utils.dsp_vre.progress import progress_display
from dsp_vre.models.results import Failure
from dsp_vre.models.results import ItemDone
from dsp_vre.models.results import PartialSuccess
from dsp_vre.models.results import ProgressEvent
from dsp_vre.models.results import ProgressStep
from dsp_vre.models.results import Result
from dsp_vre.models.results import StepFinished
from dsp_vre.models.results import StepStarted
from dsp_vre.models.results import Success

MODULE = "dsp_tools.utils.dsp_vre.progress"


@pytest.fixture
def tqdm_mock() -> Iterator[Mock]:
    with patch(f"{MODULE}.tqdm") as mock:
        yield mock


@pytest.fixture
def spinner_mock() -> Iterator[Mock]:
    with patch(f"{MODULE}.get_default_spinner") as mock:
        yield mock


def _run(events: list[ProgressEvent], result: Result) -> None:
    with progress_display() as (on_progress, show_result):
        for event in events:
            on_progress(event)
        show_result(result)


def _run_interrupted(events: list[ProgressEvent]) -> None:
    with progress_display() as (on_progress, _):
        for event in events:
            on_progress(event)
        raise KeyboardInterrupt


def _one_item_step(step: ProgressStep) -> list[ProgressEvent]:
    return [StepStarted(step=step, total=1), ItemDone(step=step, done=1, total=1), StepFinished(step=step)]


def test_every_step_has_a_text() -> None:
    assert set(_STEP_TEXTS) == set(ProgressStep)


def test_step_with_many_items_shows_bar(tqdm_mock: Mock, spinner_mock: Mock) -> None:
    step = ProgressStep.CLASSES
    total = 3
    events: list[ProgressEvent] = [
        StepStarted(step=step, total=total),
        *(ItemDone(step=step, done=done, total=total) for done in range(1, total + 1)),
        StepFinished(step=step),
    ]
    _run(events, Success())
    tqdm_mock.assert_called_once_with(total=total, desc="Creating classes", dynamic_ncols=True)
    bar = tqdm_mock.return_value
    assert bar.n == total
    assert bar.refresh.call_count == total
    bar.close.assert_called_once()
    spinner_mock.assert_not_called()


def test_step_with_one_item_and_success_shows_ok(tqdm_mock: Mock, spinner_mock: Mock) -> None:
    _run(_one_item_step(ProgressStep.PROJECT), Success())
    spinner_mock.assert_called_once_with("Creating project")
    spinner = spinner_mock.return_value
    spinner.start.assert_called_once()
    spinner.ok.assert_called_once_with("✔")
    spinner.fail.assert_not_called()
    tqdm_mock.assert_not_called()


def test_step_with_one_item_and_failure_shows_fail(spinner_mock: Mock) -> None:
    events: list[ProgressEvent] = [StepStarted(step=ProgressStep.PROJECT, total=1)]
    _run(events, Failure(problems=()))
    spinner = spinner_mock.return_value
    spinner.fail.assert_called_once_with("✘")
    spinner.ok.assert_not_called()


def test_step_with_one_item_and_partial_success_shows_fail(spinner_mock: Mock) -> None:
    _run(_one_item_step(ProgressStep.PERMISSIONS), PartialSuccess(failed=()))
    spinner = spinner_mock.return_value
    spinner.fail.assert_called_once_with("✘")
    spinner.ok.assert_not_called()


def test_next_step_ends_spinner_with_ok(tqdm_mock: Mock, spinner_mock: Mock) -> None:
    manager = Mock()
    manager.attach_mock(spinner_mock.return_value.ok, "spinner_ok")
    manager.attach_mock(tqdm_mock, "tqdm")
    step = ProgressStep.GROUPS
    events = [*_one_item_step(ProgressStep.PROJECT), StepStarted(step=step, total=2)]
    _run(events, Success())
    assert manager.mock_calls[:2] == [
        call.spinner_ok("✔"),
        call.tqdm(total=2, desc="Creating groups", dynamic_ncols=True),
    ]
    spinner_mock.return_value.fail.assert_not_called()


def test_interrupt_closes_open_bar(tqdm_mock: Mock) -> None:
    events: list[ProgressEvent] = [StepStarted(step=ProgressStep.CLASSES, total=3)]
    with pytest.raises(KeyboardInterrupt):
        _run_interrupted(events)
    tqdm_mock.return_value.close.assert_called_once()


def test_interrupt_stops_open_spinner(spinner_mock: Mock) -> None:
    events: list[ProgressEvent] = [StepStarted(step=ProgressStep.PROJECT, total=1)]
    with pytest.raises(KeyboardInterrupt):
        _run_interrupted(events)
    spinner = spinner_mock.return_value
    spinner.stop.assert_called_once()
    spinner.ok.assert_not_called()


def test_no_events_shows_nothing(tqdm_mock: Mock, spinner_mock: Mock) -> None:
    _run([], Success())
    tqdm_mock.assert_not_called()
    spinner_mock.assert_not_called()


def test_missing_show_result_stops_spinner_without_symbol(spinner_mock: Mock) -> None:
    with progress_display() as (on_progress, _):
        on_progress(StepStarted(step=ProgressStep.PROJECT, total=1))
    spinner = spinner_mock.return_value
    spinner.stop.assert_called_once()
    spinner.ok.assert_not_called()
    spinner.fail.assert_not_called()
