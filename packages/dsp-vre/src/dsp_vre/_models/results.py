"""The results of the operations."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from enum import auto
from typing import TYPE_CHECKING
from typing import Any

from dsp_vre._models import _serialisation

if TYPE_CHECKING:
    from dsp_vre._models.contexts import Context
    from dsp_vre._models.problems import ProblemDetails


@dataclass(frozen=True, kw_only=True)
class CreatedItem:
    """An item that the run wrote to the server. `iri` is the IRI of the item on the server."""

    context: Context
    iri: str

    def to_dict(self) -> dict[str, Any]:
        return {"context": self.context.to_dict(), "iri": self.iri}

    def to_string(self) -> str:
        return f"{self.context.to_string()}: {self.iri}"


@dataclass(frozen=True, kw_only=True)
class UpdatedItem:
    """An item on the server that the run added parts to. `iri` is the IRI of the item on the server."""

    context: Context
    iri: str

    def to_dict(self) -> dict[str, Any]:
        return {"context": self.context.to_dict(), "iri": self.iri}

    def to_string(self) -> str:
        return f"{self.context.to_string()}: {self.iri}"


@dataclass(frozen=True, kw_only=True)
class SkippedItem:
    """An item of the input that exists on the server. The run does not change it."""

    context: Context

    def to_dict(self) -> dict[str, Any]:
        return {"context": self.context.to_dict()}

    def to_string(self) -> str:
        return self.context.to_string()


class ProgressStep(Enum):
    """
    The steps of the operations, in the order of a set-up of a project.
    """

    PROJECT = auto()
    LEGAL_SETTINGS = auto()
    CONTROLLED_VOCABULARIES = auto()
    GROUPS = auto()
    USERS = auto()
    MEMBERSHIPS = auto()
    DATA_MODELS = auto()
    CLASSES = auto()
    PROPERTIES = auto()
    CARDINALITIES = auto()
    PERMISSIONS = auto()


@dataclass(frozen=True, kw_only=True)
class StepStarted:
    """Sent before the first item of a step."""

    step: ProgressStep
    total: int


@dataclass(frozen=True, kw_only=True)
class ItemDone:
    """Sent after each item of a step."""

    step: ProgressStep
    done: int
    total: int


@dataclass(frozen=True, kw_only=True)
class StepFinished:
    """Sent after the last item of a step. A caller can ignore it and use `done == total` of `ItemDone`."""

    step: ProgressStep


type ProgressEvent = StepStarted | ItemDone | StepFinished


@dataclass(frozen=True, kw_only=True)
class Success:
    """All items are written or exist on the server."""

    created: tuple[CreatedItem, ...] = ()
    updated: tuple[UpdatedItem, ...] = ()
    skipped: tuple[SkippedItem, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.result_to_dict(self)

    def to_string(self) -> str:
        return _serialisation.sections_to_string(
            {"Created:": self.created, "Updated:": self.updated, "Skipped:": self.skipped}
        )


@dataclass(frozen=True, kw_only=True)
class PartialSuccess:
    """The run wrote some items. Others failed."""

    created: tuple[CreatedItem, ...] = ()
    updated: tuple[UpdatedItem, ...] = ()
    skipped: tuple[SkippedItem, ...] = ()
    failed: tuple[ProblemDetails, ...]

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.result_to_dict(self)

    def to_string(self) -> str:
        return _serialisation.sections_to_string(
            {"Created:": self.created, "Updated:": self.updated, "Skipped:": self.skipped, "Failed:": self.failed}
        )


@dataclass(frozen=True, kw_only=True)
class Failure:
    """Nothing was written. Invalid input, bad credentials or a rejection by the server."""

    problems: tuple[ProblemDetails, ...]

    def to_dict(self) -> dict[str, Any]:
        return _serialisation.result_to_dict(self)

    def to_string(self) -> str:
        return _serialisation.sections_to_string({"Failed:": self.problems})


type Result = Success | PartialSuccess | Failure
