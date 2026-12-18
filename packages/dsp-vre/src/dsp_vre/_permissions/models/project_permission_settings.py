"""The permission settings of a project: its visibility and the restricted view of its images."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from dsp_vre._models._type_check import raise_type_errors
from dsp_vre._models._type_check import type_error
from dsp_vre._models.contexts import PermissionSettingsContext
from dsp_vre._models.problem_types import InvalidRestrictedView
from dsp_vre._models.problem_types import PermissionSettingsProblem
from dsp_vre._models.problems import ProblemDetails
from dsp_vre._permissions.models.visibility import Visibility

if TYPE_CHECKING:
    from dsp_vre._models.contexts import Context
    from dsp_vre._models.contexts import ProjectContext

MIN_PERCENT = 1
MAX_PERCENT = 99


@dataclass(frozen=True, kw_only=True)
class RestrictedPercent:
    """A limited view shows the image at this percentage of its size, from 1 to 99."""

    percent: int

    def __post_init__(self) -> None:
        errors = [
            type_error(self.percent, int, "percent"),
        ]
        raise_type_errors(self, errors)

    def validate(self, parent: Context | None = None) -> tuple[ProblemDetails[PermissionSettingsProblem], ...]:
        """`parent` is the context of the owner. The problems get it unchanged."""
        if MIN_PERCENT <= self.percent <= MAX_PERCENT:
            return ()
        return (ProblemDetails(detail=InvalidRestrictedView(value=self.percent), context=parent),)


@dataclass(frozen=True, kw_only=True)
class RestrictedSquare:
    """A limited view shows the image in a square of this many pixels at most."""

    max_pixels: int

    def __post_init__(self) -> None:
        errors = [
            type_error(self.max_pixels, int, "max_pixels"),
        ]
        raise_type_errors(self, errors)

    def validate(self, parent: Context | None = None) -> tuple[ProblemDetails[PermissionSettingsProblem], ...]:
        """`parent` is the context of the owner. The problems get it unchanged."""
        if self.max_pixels > 0:
            return ()
        return (ProblemDetails(detail=InvalidRestrictedView(value=self.max_pixels), context=parent),)


@dataclass(frozen=True, kw_only=True)
class Watermark:
    """A limited view shows the image with a watermark."""

    def validate(self, parent: Context | None = None) -> tuple[ProblemDetails[PermissionSettingsProblem], ...]:  # noqa: ARG002  # same signature as the other restricted views
        """A watermark has no values, thus it has no problems."""
        return ()


type RestrictedView = RestrictedPercent | RestrictedSquare | Watermark


@dataclass(frozen=True, kw_only=True)
class ProjectPermissionSettings:
    """The project-wide permissions. A project admin sets them. `restricted_view=None` keeps the server default."""

    visibility: Visibility = Visibility.PUBLIC
    restricted_view: RestrictedView | None = None

    def __post_init__(self) -> None:
        errors = [
            type_error(self.visibility, Visibility, "visibility"),
            type_error(
                self.restricted_view, RestrictedPercent | RestrictedSquare | Watermark | None, "restricted_view"
            ),
        ]
        raise_type_errors(self, errors)

    def validate(self, parent: ProjectContext | None = None) -> tuple[ProblemDetails[PermissionSettingsProblem], ...]:
        """The context of the problems has the shortcode of `parent`. Without `parent`, it is `None`."""
        context = None if parent is None else PermissionSettingsContext(shortcode=parent.shortcode)
        return () if self.restricted_view is None else self.restricted_view.validate(context)
