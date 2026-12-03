from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from enum import auto


class Visibility(Enum):
    PUBLIC = auto()
    PRIVATE = auto()


@dataclass(frozen=True, kw_only=True)
class RestrictedPercent:
    """A limited view shows the image at this percentage of its size, from 1 to 99."""

    percent: int


@dataclass(frozen=True, kw_only=True)
class RestrictedSquare:
    """A limited view shows the image in a square of this many pixels at most."""

    max_pixels: int


@dataclass(frozen=True, kw_only=True)
class Watermark:
    """A limited view shows the image with a watermark."""


type RestrictedView = RestrictedPercent | RestrictedSquare | Watermark


@dataclass(frozen=True, kw_only=True)
class ProjectPermissionSettings:
    """
    The project-wide permissions. A project admin sets them.

    `restricted_view=None` keeps the server default.
    """

    visibility: Visibility = Visibility.PUBLIC
    restricted_view: RestrictedView | None = None
