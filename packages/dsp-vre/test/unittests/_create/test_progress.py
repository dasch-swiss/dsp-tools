from dsp_vre._create.models.steps import StepTracker
from dsp_vre._models.results import ItemDone
from dsp_vre._models.results import ProgressEvent
from dsp_vre._models.results import ProgressStep
from dsp_vre._models.results import StepFinished
from dsp_vre._models.results import StepStarted


def test_a_step_sends_its_events_in_order() -> None:
    events: list[ProgressEvent] = []
    tracker = StepTracker(send=events.append, step=ProgressStep.CLASSES, total=2)
    tracker.start()
    tracker.item_done()
    tracker.item_done()
    assert events == [
        StepStarted(step=ProgressStep.CLASSES, total=2),
        ItemDone(step=ProgressStep.CLASSES, done=1, total=2),
        ItemDone(step=ProgressStep.CLASSES, done=2, total=2),
        StepFinished(step=ProgressStep.CLASSES),
    ]


def test_a_step_without_items_sends_nothing() -> None:
    events: list[ProgressEvent] = []
    StepTracker(send=events.append, step=ProgressStep.CLASSES, total=0).start()
    assert events == []
