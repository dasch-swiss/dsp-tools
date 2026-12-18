"""Factories for the restricted view: how a file with
[`FileVisibility.LIMITED_VIEW`][dsp_vre._permissions.models.visibility.FileVisibility] is shown."""

from __future__ import annotations

from dsp_vre._permissions.models.project_permission_settings import RestrictedPercent
from dsp_vre._permissions.models.project_permission_settings import RestrictedSquare
from dsp_vre._permissions.models.project_permission_settings import Watermark


def restricted_percent(*, percent: int) -> RestrictedPercent:
    """
    Show the image at this percentage of its size, from 1 to 99.

    Args:
        percent: The percentage of the size of the image.

    Returns:
        The restricted view.
    """
    return RestrictedPercent(percent=percent)


def restricted_square(*, max_pixels: int) -> RestrictedSquare:
    """
    Show the image in a square of this many pixels at most.

    Args:
        max_pixels: The maximum width and height of the file, in pixels. The file keeps its aspect ratio.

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
