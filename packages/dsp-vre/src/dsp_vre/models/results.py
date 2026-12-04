"""The results of the operations."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from enum import auto
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre.models.contexts import Context
    from dsp_vre.models.names import PropertyName
    from dsp_vre.models.problems import ProblemDetails


@dataclass(frozen=True, kw_only=True)
class WholeItem:
    """The complete item of a `CreatedItem` or a `SkippedItem`, not one part of it."""


@dataclass(frozen=True, kw_only=True)
class CreatedItem:
    """
    An item that the run wrote to the server.

    `part` is `WholeItem()` if the run created the complete item.
    For a class that exists, it is the property of a cardinality that the run added.
    `iri` is the IRI of the item, for a cardinality the IRI of its class.
    """

    context: Context
    part: WholeItem | PropertyName
    iri: str


@dataclass(frozen=True, kw_only=True)
class SkippedItem:
    """
    An item that exists on the server.

    `part` is `WholeItem()` if the complete item exists.
    For a class, it is the property of a cardinality that exists on the class.
    """

    context: Context
    part: WholeItem | PropertyName


class ProgressStep(Enum):
    """
    The steps of `set_up_project()`, in their order.

    `VALIDATION` has one item: the complete input.
    """

    VALIDATION = auto()
    PROJECT = auto()
    SETTINGS = auto()
    CONTROLLED_VOCABULARIES = auto()
    GROUPS = auto()
    USERS = auto()
    MEMBERSHIPS = auto()
    DATA_MODELS = auto()
    PROPERTIES = auto()
    CLASSES = auto()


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
    created: tuple[CreatedItem, ...] = ()
    skipped: tuple[SkippedItem, ...] = ()


@dataclass(frozen=True, kw_only=True)
class PartialSuccess:
    created: tuple[CreatedItem, ...] = ()
    skipped: tuple[SkippedItem, ...] = ()
    failed: tuple[ProblemDetails, ...]


@dataclass(frozen=True, kw_only=True)
class Failure:
    """Nothing was written. Invalid input, bad credentials or a rejection by the server."""

    problems: tuple[ProblemDetails, ...]


type Result = Success | PartialSuccess | Failure
