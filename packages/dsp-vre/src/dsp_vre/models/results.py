"""The results of the operations."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre.models.contexts import Context
    from dsp_vre.models.names import PropertyName
    from dsp_vre.models.problems import ProblemDetails


@dataclass(frozen=True, kw_only=True)
class CreatedItem:
    context: Context
    iri: str


@dataclass(frozen=True, kw_only=True)
class WholeItem:
    """The complete item of a `SkippedItem`, not one part of it."""


@dataclass(frozen=True, kw_only=True)
class SkippedItem:
    """
    An item that exists on the server.

    `part` is `WholeItem()` if the complete item exists.
    For a class, it is the property of a cardinality that exists on the class.
    """

    context: Context
    part: WholeItem | PropertyName


@dataclass(frozen=True, kw_only=True)
class ContinuationState:
    """Opaque state of an interrupted operation. Give it to `resume()`."""


@dataclass(frozen=True, kw_only=True)
class ProgressEvent:
    step: str
    done: int
    total: int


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


@dataclass(frozen=True, kw_only=True)
class Interrupted:
    created: tuple[CreatedItem, ...] = ()
    state: ContinuationState


type Result = Success | PartialSuccess | Failure | Interrupted
