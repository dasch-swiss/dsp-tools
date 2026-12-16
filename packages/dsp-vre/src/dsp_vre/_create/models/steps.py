"""The state and the result of the write steps of an operation."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from dsp_vre._create.models.project_iris import ProjectIris
from dsp_vre._create.models.server_project_info import ProjectIriLookup
from dsp_vre._data_model.models.classes import ResourceClass
from dsp_vre._data_model.models.properties import IsPartOfProperty
from dsp_vre._data_model.models.properties import Property
from dsp_vre._data_model.models.properties import SeqnumProperty
from dsp_vre._models.complete_input import ExistingItems
from dsp_vre._models.complete_input import ProjectInput
from dsp_vre._models.problem_types import ProblemType
from dsp_vre._models.problem_types import RejectedByServer
from dsp_vre._models.problems import ProblemDetails
from dsp_vre._models.results import CreatedItem
from dsp_vre._models.results import ItemDone
from dsp_vre._models.results import ProgressEvent
from dsp_vre._models.results import ProgressStep
from dsp_vre._models.results import SkippedItem
from dsp_vre._models.results import StepFinished
from dsp_vre._models.results import StepStarted
from dsp_vre._models.results import UpdatedItem
from dsp_vre._models.session import Session


@dataclass(frozen=True, kw_only=True)
class StepResult[P: ProblemType]:
    """The outcome of one step of the writes. `P` is the union of the problem kinds of `failed`."""

    created: tuple[CreatedItem, ...] = ()
    updated: tuple[UpdatedItem, ...] = ()
    skipped: tuple[SkippedItem, ...] = ()
    failed: tuple[ProblemDetails[P], ...] = ()


@dataclass(kw_only=True)
class StepTracker:
    """Counts the done items of one step. A step without items sends no events."""

    send: Callable[[ProgressEvent], None]
    step: ProgressStep
    total: int
    done: int = 0

    def start(self) -> None:
        if self.total > 0:
            self.send(StepStarted(step=self.step, total=self.total))

    def item_done(self) -> None:
        self.done += 1
        self.send(ItemDone(step=self.step, done=self.done, total=self.total))
        if self.done == self.total:
            self.send(StepFinished(step=self.step))


# the properties of the input and the custom properties of `part_of`
type WrittenProperty = Property | IsPartOfProperty | SeqnumProperty


@dataclass(frozen=True, kw_only=True)
class WriteContext:
    """What each step of one operation needs. `existing` are the items of the project before the operation."""

    session: Session
    project_iri: str
    project_input: ProjectInput
    existing: ExistingItems
    send: Callable[[ProgressEvent], None]

    @property
    def iris(self) -> ProjectIris:
        return ProjectIris(server=self.session.server, shortcode=self.project_input.shortcode)

    def exists(self, item: ResourceClass | WrittenProperty) -> bool:
        existing = self.existing
        return item.name in existing.plain_classes | existing.classes_with_file | existing.properties

    def tracker(self, step: ProgressStep, total: int) -> StepTracker:
        tracker = StepTracker(send=self.send, step=step, total=total)
        tracker.start()
        return tracker


@dataclass(frozen=True, kw_only=True)
class DataModelOutcome:
    """
    The data models after their step. `writable` are the data models that exist on the server now:
    the ones that existed and the ones that the operation created. The items of a rejected data model are not written.
    """

    result: StepResult[RejectedByServer]
    onto_lookup: ProjectIriLookup
    writable: frozenset[str]

    def accepts(self, item: ResourceClass | WrittenProperty) -> bool:
        return item.name.data_model in self.writable
