"""Convert the sequences that the factories accept into the tuples of the dataclasses."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence


def to_tuple[T](value: Sequence[T], field: str) -> tuple[T, ...]:
    """A string is also a sequence of characters, thus it raises `TypeError`."""
    if isinstance(value, str):
        raise TypeError(f"{field} expects a sequence of items, got the string {value!r}")
    return tuple(value)
