"""Sends the progress events of one step."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from dsp_vre.models.results import ItemDone
from dsp_vre.models.results import ProgressEvent
from dsp_vre.models.results import ProgressStep
from dsp_vre.models.results import StepFinished
from dsp_vre.models.results import StepStarted


def ignore_event(_: ProgressEvent) -> None:
    """The receiver of the events if the caller gives none."""


@dataclass(kw_only=True)
class StepTracker:
    """
    Counts the done items of one step. A step without items sends no events.
    `then` is the step that starts when this step finishes, for two steps in one call of the server code.
    """

    send: Callable[[ProgressEvent], None]
    step: ProgressStep
    total: int
    then: StepTracker | None = None
    done: int = 0

    def start(self) -> None:
        if self.total > 0:
            self.send(StepStarted(step=self.step, total=self.total))
        elif self.then is not None:
            self.then.start()

    def item_done(self) -> None:
        self.done += 1
        self.send(ItemDone(step=self.step, done=self.done, total=self.total))
        if self.done == self.total:
            self.send(StepFinished(step=self.step))
            if self.then is not None:
                self.then.start()
