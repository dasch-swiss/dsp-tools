"""Factories for the restricted view: how a file with
[`FileVisibility.LIMITED_VIEW`][dsp_vre.vre_permissions.FileVisibility] is shown."""

from __future__ import annotations

from dsp_vre._permissions.models.project_permission_settings import RestrictedPercent
from dsp_vre._permissions.models.project_permission_settings import RestrictedSquare
from dsp_vre._permissions.models.project_permission_settings import Watermark


def restricted_percent(*, percent: int) -> RestrictedPercent:
    """
    Show the image at a percentage of its size.

    Args:
        percent: From 1 to 99. Another value is a problem.

    Returns:
        The restricted view.
    """
    return RestrictedPercent(percent=percent)


def restricted_square(*, max_pixels: int) -> RestrictedSquare:
    """
    Show the image in a square of a maximum size. The image keeps its aspect ratio.

    Args:
        max_pixels: The maximum width and height of the image, in pixels. A value less than 1 is a problem.

    Returns:
        The restricted view.
    """
    return RestrictedSquare(max_pixels=max_pixels)


def watermark() -> Watermark:
    """
    Show the image with a watermark.

    Returns:
        The restricted view.
    """
    return Watermark()
