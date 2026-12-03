from collections.abc import Sequence


def to_tuple[T](items: Sequence[T]) -> tuple[T, ...]:
    """
    Convert a sequence into a tuple.

    Raises:
        TypeError: if `items` is one string, because a string is also a sequence of characters.
    """
    if isinstance(items, str):
        raise TypeError(f"Expected a sequence of items, not a single string: {items!r}")
    return tuple(items)
