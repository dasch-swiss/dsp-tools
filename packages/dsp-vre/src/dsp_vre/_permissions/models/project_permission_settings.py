"""The permission settings of a project: its visibility and the restricted view of its images."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from dsp_vre._models._type_check import raise_type_errors
from dsp_vre._models._type_check import type_error
from dsp_vre._models.contexts import PermissionSettingsContext
from dsp_vre._models.problem_types import InvalidRestrictedView
from dsp_vre._models.problem_types import MissingValue
from dsp_vre._models.problems import ProblemDetails
from dsp_vre._permissions.models.visibility import Visibility

if TYPE_CHECKING:
    from dsp_vre._models.contexts import Context
    from dsp_vre._models.contexts import ProjectContext

MIN_PERCENT = 1
MAX_PERCENT = 99


@dataclass(frozen=True, kw_only=True)
class RestrictedPercent:
    """
    A limited view shows the image at a percentage of its size.

    Attributes:
        percent: From 1 to 99. Another value is a problem.
    """

    percent: int

    def __post_init__(self) -> None:
        errors = [
            type_error(self.percent, int, "percent"),
        ]
        raise_type_errors(self, errors)

    def validate(self, parent: Context | None = None) -> tuple[ProblemDetails, ...]:
        """
        Check the restriction.

        The problems get `parent` unchanged.

        Args:
            parent: The context of the owner.

        Returns:
            The problems of the restricted view. Empty if the restricted view is valid.
        """
        if MIN_PERCENT <= self.percent <= MAX_PERCENT:
            return ()
        return (ProblemDetails(detail=InvalidRestrictedView(value=self.percent), context=parent),)


@dataclass(frozen=True, kw_only=True)
class RestrictedSquare:
    """
    A limited view shows the image in a square of a maximum size. The image keeps its aspect ratio.

    Attributes:
        max_pixels: The maximum width and height of the image, in pixels. A value less than 1 is a problem.
    """

    max_pixels: int

    def __post_init__(self) -> None:
        errors = [
            type_error(self.max_pixels, int, "max_pixels"),
        ]
        raise_type_errors(self, errors)

    def validate(self, parent: Context | None = None) -> tuple[ProblemDetails, ...]:
        """
        Check the restriction.

        The problems get `parent` unchanged.

        Args:
            parent: The context of the owner.

        Returns:
            The problems of the restricted view. Empty if the restricted view is valid.
        """
        if self.max_pixels > 0:
            return ()
        return (ProblemDetails(detail=InvalidRestrictedView(value=self.max_pixels), context=parent),)


@dataclass(frozen=True, kw_only=True)
class Watermark:
    """A limited view shows the image with a watermark."""

    def validate(self, parent: Context | None = None) -> tuple[ProblemDetails, ...]:  # noqa: ARG002  # same signature as the other restricted views
        """
        Check the watermark.

        A watermark has no values, thus it has no problems.

        Args:
            parent: The context of the owner. Not used.

        Returns:
            The problems of the restricted view. Empty if the restricted view is valid.
        """
        return ()


type RestrictedView = RestrictedPercent | RestrictedSquare | Watermark
"""The restriction of a file with
[`FileVisibility.LIMITED_VIEW`][dsp_vre.vre_permissions.FileVisibility]."""


@dataclass(frozen=True, kw_only=True)
class ProjectPermissionSettings:
    """
    The permission settings of a project. [`set_permission_settings`][dsp_vre.vre_permissions.set_permission_settings]
    writes them.

    Attributes:
        visibility: Who can see the data of the project. `None` keeps the visibility of the project on the server.
        restricted_view: How a file with
            [`FileVisibility.LIMITED_VIEW`][dsp_vre.vre_permissions.FileVisibility] is shown. `None`
            keeps the restricted view of the project on the server.
    """

    visibility: Visibility | None = None
    restricted_view: RestrictedView | None = None

    def __post_init__(self) -> None:
        errors = [
            type_error(self.visibility, Visibility | None, "visibility"),
            type_error(
                self.restricted_view, RestrictedPercent | RestrictedSquare | Watermark | None, "restricted_view"
            ),
        ]
        raise_type_errors(self, errors)

    def validate(self, parent: ProjectContext | None = None) -> tuple[ProblemDetails, ...]:
        """
        Check the permission settings. Settings without a visibility and a restricted view are a problem.

        The context of the problems has the shortcode of `parent`. Without `parent`, it is `None`.

        Args:
            parent: The context of the project.

        Returns:
            The problems of the permission settings. Empty if the permission settings are valid.
        """
        context = None if parent is None else PermissionSettingsContext(shortcode=parent.shortcode)
        if self.restricted_view is not None:
            return self.restricted_view.validate(context)
        if self.visibility is None:
            return (ProblemDetails(detail=MissingValue(field="visibility or restricted_view"), context=context),)
        return ()
