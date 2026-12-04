from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True)
class Problem:
    """A broken domain rule in an input object. `validate()` returns a tuple of problems, empty if valid."""

    field: str
    message: str
