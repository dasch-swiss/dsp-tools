"""Multilingual texts, a maximum of one text for each language, and their factories."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from enum import auto
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre.problems import Problem


class Language(Enum):
    EN = auto()
    DE = auto()
    FR = auto()
    IT = auto()
    RM = auto()


@dataclass(frozen=True, kw_only=True)
class Labels:
    en: str | None = None
    de: str | None = None
    fr: str | None = None
    it: str | None = None
    rm: str | None = None

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def validate(self) -> tuple[Problem, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class Comments:
    en: str | None = None
    de: str | None = None
    fr: str | None = None
    it: str | None = None
    rm: str | None = None

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def validate(self) -> tuple[Problem, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class Descriptions:
    en: str | None = None
    de: str | None = None
    fr: str | None = None
    it: str | None = None
    rm: str | None = None

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def validate(self) -> tuple[Problem, ...]:
        raise NotImplementedError


def labels(
    *,
    en: str | None = None,
    de: str | None = None,
    fr: str | None = None,
    it: str | None = None,
    rm: str | None = None,
) -> Labels:
    """Build labels."""
    raise NotImplementedError


def comments(
    *,
    en: str | None = None,
    de: str | None = None,
    fr: str | None = None,
    it: str | None = None,
    rm: str | None = None,
) -> Comments:
    """Build comments."""
    raise NotImplementedError


def descriptions(
    *,
    en: str | None = None,
    de: str | None = None,
    fr: str | None = None,
    it: str | None = None,
    rm: str | None = None,
) -> Descriptions:
    """Build descriptions."""
    raise NotImplementedError
