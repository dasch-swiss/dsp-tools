"""Runtime type checks for `__post_init__`. A wrong Python type is a bug of the caller, thus it raises."""


def check_type(value: object, expected: type | tuple[type, ...], field: str) -> None:
    """
    Raises:
        TypeError: if `value` is not of the expected type
    """
    if not isinstance(value, expected):
        types = expected if isinstance(expected, tuple) else (expected,)
        names = " or ".join(t.__name__ for t in types)
        raise TypeError(f"{field} must be {names}, not {type(value).__name__}: {value!r}")


def check_tuple_of(value: object, item_type: type, field: str) -> None:
    """
    Raises:
        TypeError: if `value` is not a tuple, or an item is not of `item_type`
    """
    check_type(value, tuple, field)
    for i, item in enumerate(value):  # type: ignore[attr-defined]
        check_type(item, item_type, f"{field}[{i}]")
