"""One step in the plan of an operation, and the known values that the steps of a run share."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from dataclasses import field
from typing import TYPE_CHECKING
from typing import Protocol

if TYPE_CHECKING:
    from dsp_vre._core.models.results import Done
    from dsp_vre._core.models.results import Problem
    from dsp_vre._core.models.results import Result
    from dsp_vre._models.contexts import Context


class Ordered(Protocol):
    """What the order of a plan depends on."""

    @property
    def context(self) -> Context: ...

    @property
    def needs(self) -> tuple[Context, ...]: ...


@dataclass
class KnownValues:
    """
    The values that a step keeps for later steps of the same run, for example the version of a data model.
    A value is found by its class and by the item that it belongs to. The value itself is immutable.
    A step must also work without a known value, because the step that keeps it can fail.
    """

    _values: dict[tuple[type, Context], object] = field(default_factory=dict)

    def keep(self, of: Context, value: object) -> None:
        """Keep the known value of an item. It replaces a known value of the same class."""
        self._values[type(value), of] = value

    def drop(self, of: Context, kind: type) -> None:
        """Forget a known value that is no longer valid."""
        self._values.pop((kind, of), None)

    def get[T](self, of: Context, kind: type[T]) -> T | None:
        """The known value of this class that an earlier step kept for the item."""
        value = self._values.get((kind, of))
        return value if isinstance(value, kind) else None


@dataclass(frozen=True, kw_only=True)
class Step[A: Done, P: Problem]:
    """
    One write in the plan of an operation.

    `context` is what the step writes, and no other step of the plan has the same one.
    `item` is the item of the input that the step belongs to.
    `run` does at most one write, with one primitive. It can also read. It sends no write if a read found the item.
    `needs` names the steps that must succeed before. A context that no step has is no condition:
    the primitive finds out if the item is on the server.
    """

    context: Context
    item: Context
    run: Callable[[KnownValues], Result[A, P]]
    needs: tuple[Context, ...] = ()
