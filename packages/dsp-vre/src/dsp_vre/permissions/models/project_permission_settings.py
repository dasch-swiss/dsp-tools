from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from dsp_vre.permissions.models.visibility import Visibility

if TYPE_CHECKING:
    from dsp_vre.models.contexts import Context
    from dsp_vre.models.contexts import ProjectContext
    from dsp_vre.models.problems import ProblemDetails


@dataclass(frozen=True, kw_only=True)
class RestrictedPercent:
    """A limited view shows the image at this percentage of its size, from 1 to 99."""

    percent: int

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def validate(self, parent: Context | None = None) -> tuple[ProblemDetails, ...]:
        """`parent` is the context of the owner. The problems get it unchanged."""
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class RestrictedSquare:
    """A limited view shows the image in a square of this many pixels at most."""

    max_pixels: int

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def validate(self, parent: Context | None = None) -> tuple[ProblemDetails, ...]:
        """`parent` is the context of the owner. The problems get it unchanged."""
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class Watermark:
    """A limited view shows the image with a watermark."""

    def validate(self, parent: Context | None = None) -> tuple[ProblemDetails, ...]:
        """`parent` is the context of the owner. The problems get it unchanged."""
        raise NotImplementedError


type RestrictedView = RestrictedPercent | RestrictedSquare | Watermark


@dataclass(frozen=True, kw_only=True)
class ProjectPermissionSettings:
    """The project-wide permissions. A project admin sets them. `restricted_view=None` keeps the server default."""

    visibility: Visibility = Visibility.PUBLIC
    restricted_view: RestrictedView | None = None

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def validate(self, parent: ProjectContext | None = None) -> tuple[ProblemDetails, ...]:
        """The context of the problems has the shortcode of `parent`. Without `parent`, it is `None`."""
        raise NotImplementedError
