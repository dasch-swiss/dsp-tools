"""Factories for the restricted view: how a file with `FileVisibility.LIMITED_VIEW` is shown."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre.permissions.models.project_permission_settings import RestrictedPercent
    from dsp_vre.permissions.models.project_permission_settings import RestrictedSquare
    from dsp_vre.permissions.models.project_permission_settings import Watermark


def percent(*, percent: int) -> RestrictedPercent:
    """Show the image at this percentage of its size, from 1 to 99."""
    raise NotImplementedError


def square(*, max_pixels: int) -> RestrictedSquare:
    """Show the image in a square of this many pixels at most."""
    raise NotImplementedError


def watermark() -> Watermark:
    """Show the image with a watermark."""
    raise NotImplementedError
