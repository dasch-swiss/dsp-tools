"""Check the Python types of the fields in `__post_init__`. All wrong fields go into one `TypeError`."""

from __future__ import annotations

from types import UnionType
from typing import get_args


def type_error(value: object, expected: type | UnionType, field: str) -> str | None:
    """The error message if `value` is not of the type `expected`, else `None`."""
    if _is_instance(value, expected):
        return None
    return f"{field} expects {_type_name(expected)}, got {value!r}"


def secret_type_error(value: object, expected: type | UnionType, field: str) -> str | None:
    """The same as `type_error`, but the message has only the type of `value`."""
    if _is_instance(value, expected):
        return None
    return f"{field} expects {_type_name(expected)}, got a value of the type {type(value).__name__}"


def tuple_type_error(value: object, item_type: type | UnionType, field: str) -> str | None:
    """The error message if `value` is not a tuple of `item_type`, else `None`."""
    return _collection_type_error(value, tuple, item_type, field)


def frozenset_type_error(value: object, item_type: type | UnionType, field: str) -> str | None:
    """The error message if `value` is not a frozenset of `item_type`, else `None`."""
    return _collection_type_error(value, frozenset, item_type, field)


type _Collection = type[tuple[object, ...]] | type[frozenset[object]]


def _collection_type_error(
    value: object, collection: _Collection, item_type: type | UnionType, field: str
) -> str | None:
    if isinstance(value, collection) and all(_is_instance(item, item_type) for item in value):
        return None
    return f"{field} expects a {collection.__name__} of {_type_name(item_type)}, got {value!r}"


def raise_type_errors(owner: object, errors: list[str | None]) -> None:
    """Raise one `TypeError` with all messages that are not `None`."""
    messages = [error for error in errors if error is not None]
    if messages:
        raise TypeError(f"{type(owner).__name__} has fields with a wrong type:\n- " + "\n- ".join(messages))


def _is_instance(value: object, expected: type | UnionType) -> bool:
    """`isinstance()`, but a `bool` is not an `int`."""
    if isinstance(value, bool) and bool not in (get_args(expected) or (expected,)):
        return False
    return isinstance(value, expected)


def _type_name(expected: type | UnionType) -> str:
    """`str` for a class, `str | None` for a union."""
    return str(expected) if isinstance(expected, UnionType) else expected.__name__
