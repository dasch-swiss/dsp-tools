from dsp_vre._create.progress import StepTracker
from dsp_vre.models.results import ItemDone
from dsp_vre.models.results import ProgressEvent
from dsp_vre.models.results import ProgressStep
from dsp_vre.models.results import StepFinished
from dsp_vre.models.results import StepStarted


def test_a_step_sends_its_events_in_order() -> None:
    events: list[ProgressEvent] = []
    tracker = StepTracker(send=events.append, step=ProgressStep.GROUPS, total=2)
    tracker.start()
    tracker.item_done()
    tracker.item_done()
    assert events == [
        StepStarted(step=ProgressStep.GROUPS, total=2),
        ItemDone(step=ProgressStep.GROUPS, done=1, total=2),
        ItemDone(step=ProgressStep.GROUPS, done=2, total=2),
        StepFinished(step=ProgressStep.GROUPS),
    ]


def test_a_step_without_items_sends_nothing() -> None:
    events: list[ProgressEvent] = []
    StepTracker(send=events.append, step=ProgressStep.GROUPS, total=0).start()
    assert events == []


def test_the_next_step_starts_when_the_step_finishes() -> None:
    events: list[ProgressEvent] = []
    memberships = StepTracker(send=events.append, step=ProgressStep.MEMBERSHIPS, total=1)
    users = StepTracker(send=events.append, step=ProgressStep.USERS, total=1, then=memberships)
    users.start()
    users.item_done()
    assert events[-1] == StepStarted(step=ProgressStep.MEMBERSHIPS, total=1)


def test_the_next_step_starts_at_once_if_the_step_has_no_items() -> None:
    events: list[ProgressEvent] = []
    memberships = StepTracker(send=events.append, step=ProgressStep.MEMBERSHIPS, total=1)
    StepTracker(send=events.append, step=ProgressStep.USERS, total=0, then=memberships).start()
    assert events == [StepStarted(step=ProgressStep.MEMBERSHIPS, total=1)]
