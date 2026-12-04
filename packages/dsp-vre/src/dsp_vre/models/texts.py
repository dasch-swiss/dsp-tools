"""Multilingual texts, a maximum of one text for each language."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from enum import auto
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre.models.contexts import Context
    from dsp_vre.models.problems import ProblemDetails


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

    def validate(self, parent: Context | None = None) -> tuple[ProblemDetails, ...]:
        """`parent` is the context of the owner. The problems get it unchanged."""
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

    def validate(self, parent: Context | None = None) -> tuple[ProblemDetails, ...]:
        """`parent` is the context of the owner. The problems get it unchanged."""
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

    def validate(self, parent: Context | None = None) -> tuple[ProblemDetails, ...]:
        """`parent` is the context of the owner. The problems get it unchanged."""
        raise NotImplementedError
