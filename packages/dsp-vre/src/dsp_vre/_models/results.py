"""The results of the operations."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from enum import auto
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre._models.contexts import Context
    from dsp_vre._models.problem_types import ProblemType
    from dsp_vre._models.problems import ProblemDetails


@dataclass(frozen=True, kw_only=True)
class CreatedItem:
    """An item that the run wrote to the server. `iri` is the IRI of the item on the server."""

    context: Context
    iri: str


@dataclass(frozen=True, kw_only=True)
class UpdatedItem:
    """An item on the server that the run added parts to. `iri` is the IRI of the item on the server."""

    context: Context
    iri: str


@dataclass(frozen=True, kw_only=True)
class SkippedItem:
    """An item of the input that exists on the server. The run does not change it."""

    context: Context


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


@dataclass(frozen=True, kw_only=True)
class PartialSuccess[P: ProblemType]:
    """The run wrote some items. Others failed. `P` is the union of the problem kinds of `failed`."""

    created: tuple[CreatedItem, ...] = ()
    updated: tuple[UpdatedItem, ...] = ()
    skipped: tuple[SkippedItem, ...] = ()
    failed: tuple[ProblemDetails[P], ...]


@dataclass(frozen=True, kw_only=True)
class Failure[P: ProblemType]:
    """
    Nothing was written. Invalid input, bad credentials or a rejection by the server.
    `P` is the union of the problem kinds of `problems`.
    """

    problems: tuple[ProblemDetails[P], ...]


type Result[P: ProblemType] = Success | PartialSuccess[P] | Failure[P]
"""
The result of an operation.

`P` is the union of the problem kinds that the operation can return, for example
`create_project()` returns `Result[CreateProjectProblem]`. mypy rejects other problem kinds.
A function for the results of several operations takes `Result[ProblemType]`: the union of all problem kinds.
"""
