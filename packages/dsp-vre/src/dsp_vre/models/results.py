"""The results of the operations."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre.models.problems import ObjectInfo
    from dsp_vre.models.problems import Problem


@dataclass(frozen=True, kw_only=True)
class CreatedItem:
    object_info: ObjectInfo
    iri: str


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
    skipped: tuple[ObjectInfo, ...] = ()


@dataclass(frozen=True, kw_only=True)
class PartialSuccess:
    created: tuple[CreatedItem, ...] = ()
    skipped: tuple[ObjectInfo, ...] = ()
    failed: tuple[Problem, ...]


@dataclass(frozen=True, kw_only=True)
class Failure:
    """Nothing was written. Invalid input, bad credentials or a rejection by the server."""

    problems: tuple[Problem, ...]


@dataclass(frozen=True, kw_only=True)
class Interrupted:
    created: tuple[CreatedItem, ...] = ()
    state: ContinuationState


type Result = Success | PartialSuccess | Failure | Interrupted
