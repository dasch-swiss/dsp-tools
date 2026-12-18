"""The project-wide permissions: their factory."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._permissions.models.project_permission_settings import ProjectPermissionSettings
from dsp_vre._permissions.models.visibility import Visibility

if TYPE_CHECKING:
    from dsp_vre._permissions.models.project_permission_settings import RestrictedView


def permission_settings(
    *,
    visibility: Visibility = Visibility.PUBLIC,
    restricted_view: RestrictedView | None = None,
) -> ProjectPermissionSettings:
    """
    Build the project-wide permissions.

    Args:
        visibility: Who can see the data of the project.
        restricted_view: How a file with
            [`FileVisibility.LIMITED_VIEW`][dsp_vre._permissions.models.visibility.FileVisibility] is shown. `None`
            keeps the server default.

    Returns:
        The permission settings.
    """
    return ProjectPermissionSettings(visibility=visibility, restricted_view=restricted_view)
